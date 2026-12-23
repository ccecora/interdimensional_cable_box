#!/usr/bin/env python3
"""Dev-machine tooling for the cable box. Runs the same on macOS, Windows and Linux.

    python tools/cabletv.py doctor
    python tools/cabletv.py download URL --channel 01_lofi [--title "Name"]
    python tools/cabletv.py validate videos/channels/01_lofi
    python tools/cabletv.py crop videos/channels/01_lofi/NAME.mp4

Setup: see docs/pi-setup.md section 8. Nothing here runs on the Pi.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ROOT / "videos" / "channels"
ORIGINALS = ROOT / "videos" / "originals"
MAX_HEIGHT = 1080  # enough to fill the panel after cropping; more gains nothing
MAX_FPS = 30  # what the Pi has been tested at, and even on a 60 Hz screen
CROP_TAG = "cabletv-crop"  # marks files that are cropped, scaled and turned for the panel
PANEL = (768, 1024)  # the screen as mounted: portrait, width x height
CHANNEL_RE = re.compile(r"^(\d+)_(.+)$")  # same rule as tv.sh

# H.264 (avc1) only: the Pi Zero W can't decode anything else. There is deliberately no
# fallback to other codecs, so an unsuitable video fails here and not on the Pi.
FORMAT = (
    f"bestvideo[height<={MAX_HEIGHT}][vcodec^=avc1]+bestaudio[ext=m4a]"
    f"/best[height<={MAX_HEIGHT}][vcodec^=avc1]"
)


class ToolError(Exception):
    """A problem to show the user without a traceback."""


# --- finding tools ---------------------------------------------------------------------


def find_tool(name):
    """Path of an executable, or None."""
    found = shutil.which(name)
    if found or os.name != "nt":
        return found
    # A terminal opened before a winget install doesn't have the new PATH yet.
    winget = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    for pattern in (f"Links/{name}.exe", f"Packages/*FFmpeg*/**/bin/{name}.exe"):
        for match in sorted(winget.glob(pattern), reverse=True):
            return str(match)
    return None


def need_tool(name):
    path = find_tool(name)
    if not path:
        raise ToolError(f"{name} not found. Run: python tools/cabletv.py doctor")
    return path


def venv_python():
    sub = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    return ROOT.joinpath(".venv", *sub)


def ytdlp_python():
    """A Python that has yt-dlp: the project's virtual environment, else this one."""
    if venv_python().exists():
        return str(venv_python())
    if importlib.util.find_spec("yt_dlp"):
        return sys.executable
    raise ToolError("yt-dlp not found. Run: python tools/cabletv.py doctor")


def run(cmd, **kwargs):
    env = {**os.environ, "PYTHONUTF8": "1"}
    return subprocess.run(cmd, env=env, encoding="utf-8", errors="replace", **kwargs)


def ytdlp_cmd(*args):
    cmd = [ytdlp_python(), "-m", "yt_dlp", "--ignore-config", "--no-playlist"]
    # YouTube needs a JavaScript runtime. yt-dlp uses deno by default; allow Node too.
    if not shutil.which("deno") and shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    return cmd + list(args)


# --- names -----------------------------------------------------------------------------


def check_channel(name):
    if not CHANNEL_RE.match(name) or re.search(r'[<>:"/\\|?*\x00-\x1f]', name):
        raise ToolError(
            f"'{name}' isn't a valid channel folder. Use NN_name, for example 01_lofi."
        )
    number = int(CHANNEL_RE.match(name)[1])
    if CHANNELS.is_dir():
        for folder in CHANNELS.iterdir():
            match = CHANNEL_RE.match(folder.name)
            if folder.is_dir() and match and int(match[1]) == number and folder.name != name:
                raise ToolError(f"Channel {number} already exists as '{folder.name}'.")
    return name


def safe_filename(title):
    """A file name without .mp4 that is valid on Windows, macOS and Linux."""
    name = re.sub(r"\.mp4$", "", title.strip(), flags=re.I)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", name)
    name = re.sub(r"\s+", " ", name)[:120].strip(" .")
    if not name:
        raise ToolError(f"Can't make a file name from '{title}'. Pass --title.")
    if re.match(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name, re.I):
        name = "_" + name
    return name


# --- validate --------------------------------------------------------------------------


def probe(path):
    result = run(
        [need_tool("ffprobe"), "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)],
        capture_output=True,
    )
    if result.returncode:
        raise ToolError(f"unreadable: {result.stderr.strip()}")
    return json.loads(result.stdout)


def frame_rate(video):
    top, _, bottom = video.get("avg_frame_rate", "0/1").partition("/")
    return float(top) / float(bottom or 1) if float(bottom or 1) else 0.0


def decode_errors(path, duration):
    """Decode the first and last seconds, which catches truncated or damaged files."""
    ffmpeg = need_tool("ffmpeg")
    for start in (0, max(0, duration - 5)):
        result = run(
            [ffmpeg, "-v", "error", "-xerror", "-ss", f"{start:.2f}", "-i", str(path),
             "-t", "5", "-f", "null", "-"],
            capture_output=True, stdin=subprocess.DEVNULL,
        )
        if result.returncode or result.stderr.strip():
            detail = (result.stderr.strip().splitlines() or ["decode failed"])[0]
            return f"doesn't decode cleanly near {start:.0f}s: {detail}"
    return None


def inspect(path, expected_duration=None):
    """Return (info, problems, warnings) for one video file."""
    info, problems, warnings = {}, [], []
    try:
        data = probe(path)
    except ToolError as error:
        return info, [str(error)], warnings

    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video:
        return info, ["no video stream"], warnings

    duration = float(data.get("format", {}).get("duration") or 0)
    info = {
        "codec": video.get("codec_name"),
        "width": video.get("width", 0),
        "height": video.get("height", 0),
        "fps": frame_rate(video),
        "audio": audio.get("codec_name") if audio else None,
        "duration": duration,
        "size": Path(path).stat().st_size,
        "ready": CROP_TAG in data.get("format", {}).get("tags", {}).get("comment", ""),
    }
    if info["codec"] != "h264":
        problems.append(f"codec is {info['codec']}, the Pi needs h264")
    if info["height"] > MAX_HEIGHT:
        problems.append(f"height is {info['height']}, the limit is {MAX_HEIGHT}")
    if video.get("pix_fmt") not in ("yuv420p", "yuvj420p"):
        problems.append(f"pixel format is {video.get('pix_fmt')}, the Pi needs yuv420p")
    if duration <= 0:
        problems.append("no duration")
    elif expected_duration and abs(duration - expected_duration) > max(3, expected_duration * 0.01):
        problems.append(f"lasts {duration:.0f}s but the source lasts {expected_duration:.0f}s")
    if not audio:
        warnings.append("no audio track")
    if info["fps"] > 31:
        warnings.append(f"{info['fps']:.0f} fps: crop will reduce it to {MAX_FPS}")
    if info["height"] < 480:
        warnings.append(f"only {info['height']}p, so it may look soft")

    error = decode_errors(path, duration)
    if error:
        problems.append(error)
    return info, problems, warnings


def clock(seconds):
    minutes, secs = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def report(path, expected_duration=None, for_pi=False):
    """Print the checks for one file. Returns (passed, info)."""
    info, problems, warnings = inspect(path, expected_duration)
    if for_pi and info and not info["ready"]:
        problems.append("not cropped for the screen yet; it would play sideways. Run: cabletv.py crop")
    print(f"{'FAIL' if problems else 'OK  '}  {Path(path).name}")
    if info:
        print(f"      {info['codec']} {info['width']}x{info['height']} {info['fps']:.0f} fps, "
              f"audio {info['audio'] or 'none'}, {clock(info['duration'])}, "
              f"{info['size'] / 1e6:.1f} MB")
    for problem in problems:
        print(f"      problem: {problem}")
    for warning in warnings:
        print(f"      warning: {warning}")
    return not problems, info


def cmd_validate(args):
    files = []
    for path in args.paths or [CHANNELS]:
        if path.is_dir():
            files += sorted(path.rglob("*.mp4"))
        elif path.is_file():
            files.append(path)
        else:
            raise ToolError(f"No such file or folder: {path}")
    if not files:
        raise ToolError("No .mp4 files to check.")
    results = [report(path, for_pi=True)[0] for path in files]
    print(f"\n{sum(results)} of {len(results)} passed")
    return 0 if all(results) else 1


# --- download --------------------------------------------------------------------------


def fetch_info(url):
    result = run(
        ytdlp_cmd("--skip-download", "--no-warnings", "--print", "%(.{title,duration,webpage_url})j",
                  "--", url),
        stdout=subprocess.PIPE,
    )
    if result.returncode or not result.stdout.strip():
        raise ToolError(f"Couldn't read {url}. If it plays in a browser, update yt-dlp (see doctor).")
    return json.loads(result.stdout.strip().splitlines()[0])


def download_one(url, channel, title=None, overwrite=False):
    info = fetch_info(url)
    target = CHANNELS / channel / f"{safe_filename(title or info['title'])}.mp4"
    if target.exists() and not overwrite:
        raise ToolError(f"{target.name} already exists in {channel}. Use --overwrite or --title.")
    target.parent.mkdir(parents=True, exist_ok=True)

    print(f"Downloading: {info['title']}\n         to: {target.relative_to(ROOT)}", flush=True)
    template = str(target.with_suffix("")).replace("%", "%%") + ".%(ext)s"
    result = run(ytdlp_cmd(
        "-f", FORMAT, "--merge-output-format", "mp4",
        "--ffmpeg-location", str(Path(need_tool("ffmpeg")).parent),
        "--force-overwrites" if overwrite else "--no-overwrites",
        "-o", template, "--", url,
    ))
    if result.returncode or not target.exists():
        raise ToolError(
            f"Download failed: {url}\nIf the format isn't available, the video has no H.264 "
            f"version at {MAX_HEIGHT}p or below."
        )

    passed, details = report(target, info.get("duration"))
    if details:
        print("\nRow for docs/channels.md:")
        print(f"| `{target.name}` | {info['webpage_url']} | {clock(details['duration'])} | "
              f"{details['width']}x{details['height']} | — | — | no | {datetime.date.today()} |")
        print("Next: crop it. The Pi can't show it properly until then.")
    return passed


def cmd_download(args):
    channel = check_channel(args.channel)
    if args.title and len(args.urls) > 1:
        raise ToolError("--title only works with a single URL.")
    need_tool("ffmpeg"), need_tool("ffprobe")
    failed = 0
    for url in args.urls:
        try:
            failed += not download_one(url, channel, args.title, args.overwrite)
        except ToolError as error:
            print(f"error: {error}", file=sys.stderr)
            failed += 1
    return 1 if failed else 0


# --- crop ------------------------------------------------------------------------------


def crop_box(width, height, panel=PANEL):
    """Largest panel-shaped box inside the frame: (box width, box height, axis it slides on)."""
    if width * panel[1] >= height * panel[0]:
        box = (round(height * panel[0] / panel[1]), height, "x")
    else:
        box = (width, round(width * panel[1] / panel[0]), "y")
    return box[0] // 2 * 2, box[1] // 2 * 2, box[2]  # H.264 needs even sizes


def clamp_offset(offset, room):
    return max(0, min(int(offset), room)) // 2 * 2


def crop_handler(source, page, token, result, done):
    """Serves the picker page and the video to this computer only, behind a random path."""

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self, status, body=b"", kind="text/plain; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == f"/{token}/":
                self.reply(200, page, "text/html; charset=utf-8")
            elif self.path == f"/{token}/video":
                self.send_video()
            else:
                self.reply(404)

        def send_video(self):
            size = source.stat().st_size
            start, end = 0, size - 1
            asked = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
            if asked and (asked[1] or asked[2]):  # browsers need ranges to seek
                if asked[1]:
                    start = int(asked[1])
                    end = min(int(asked[2] or end), end)
                else:
                    start = max(0, size - int(asked[2]))
                if start > end:
                    return self.reply(416)
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            else:
                self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            left = end - start + 1
            try:
                with source.open("rb") as file:
                    file.seek(start)
                    while left and (chunk := file.read(min(left, 256 * 1024))):
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except ConnectionError:  # the browser drops requests while seeking
                self.close_connection = True

        def do_POST(self):
            body = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1000))
            if self.path == f"/{token}/save":
                try:
                    result["offset"] = int(json.loads(body)["offset"])
                except (ValueError, KeyError, TypeError):
                    return self.reply(400)
            elif self.path != f"/{token}/cancel":
                return self.reply(404)
            self.reply(200, b"ok")
            done.set()

    return Handler


def pick_offset(source, width, height, box, start, open_browser=True):
    """Let the user place the crop in the browser. Returns the offset, or None if cancelled."""
    settings = {"name": source.name, "width": width, "height": height,
                "boxWidth": box[0], "boxHeight": box[1], "axis": box[2], "offset": start}
    page = (Path(__file__).parent / "crop.html").read_text(encoding="utf-8")
    data = json.dumps(settings).replace("<", "\\u003c")
    page = page.replace("/*SETTINGS*/null", data).encode()
    token, result, done = secrets.token_urlsafe(16), {}, threading.Event()
    server = ThreadingHTTPServer(("127.0.0.1", 0), crop_handler(source, page, token, result, done))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/{token}/"
    print(f"Choose the crop in your browser: {url}\nCtrl-C here cancels.", flush=True)
    try:
        if open_browser:
            webbrowser.open(url)
        while not done.wait(0.5):  # short waits keep Ctrl-C working on Windows
            pass
    except KeyboardInterrupt:
        return None
    finally:
        server.shutdown()
        server.server_close()
    return result.get("offset")


def encode_crop(source, target, box, offset, panel, fps):
    """Crop, scale to the panel, and turn the picture a quarter turn left.

    The panel is a landscape screen mounted on its side. Turning the video here means the Pi can
    put decoded frames straight on the screen; rotating them itself is too slow at this size.
    """
    x, y = (offset, 0) if box[2] == "x" else (0, offset)
    result = run([
        need_tool("ffmpeg"), "-v", "error", "-stats", "-y", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a:0?", "-vf", f"crop={box[0]}:{box[1]}:{x}:{y},"
        f"scale={panel[0]}:{panel[1]}:flags=lanczos,setsar=1,transpose=cclock"
        + (f",fps={MAX_FPS}" if fps > MAX_FPS + 1 else ""),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "6M", "-bufsize", "12M",
        "-profile:v", "high", "-level:v", "4.0", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-metadata", f"comment={CROP_TAG}",
        "-movflags", "+faststart", str(target),
    ], stdin=subprocess.DEVNULL)
    if result.returncode:
        raise ToolError("ffmpeg couldn't crop the video.")


def cmd_crop(args):
    path = args.path.resolve()
    if not path.is_file():
        raise ToolError(f"No such file: {args.path}")
    if path.parent.parent != CHANNELS.resolve():
        raise ToolError("Crop a video inside a channel folder, e.g. videos/channels/01_lofi/NAME.mp4")
    original = ORIGINALS / path.parent.name / path.name

    def size_of(file):
        info, problems, _ = inspect(file)
        if problems:
            raise ToolError(f"{file.name} has problems: {'; '.join(problems)}")
        return info

    source = path
    info = size_of(path)
    already_cropped = info["ready"]
    if original.exists():
        if not already_cropped and not args.replace_original:
            raise ToolError(
                f"{path.name} isn't cropped, but an original is already kept at {original}.\n"
                "If this file is a newer download, use --replace-original to keep it instead."
            )
        if already_cropped:  # crop again, from the full picture
            source = original
            info = size_of(original)
    elif already_cropped:
        raise ToolError(f"{path.name} is already cropped and its original isn't on this computer.")

    width, height = info["width"], info["height"]
    box = crop_box(width, height, args.panel)

    room = width - box[0] if box[2] == "x" else height - box[1]
    if args.offset is not None:
        if not 0 <= args.offset <= room:
            raise ToolError(f"--offset must be between 0 and {room} for this video.")
        offset = args.offset
    else:
        offset = pick_offset(source, width, height, box, clamp_offset(room / 2, room),
                             not args.no_browser)
        if offset is None:
            print("Cancelled. Nothing was changed.")
            return 1
    offset = clamp_offset(offset, room)

    print(f"Cropping {box[0]}x{box[1]} at {box[2]}={offset}, saving as "
          f"{args.panel[1]}x{args.panel[0]} (turned for the screen)", flush=True)
    working = path.with_name(path.stem + ".cropping.mp4")
    try:
        encode_crop(source, working, box, offset, args.panel, info["fps"])
        problems = inspect(working, info["duration"])[1]
        if problems:
            raise ToolError(f"The cropped file failed its checks: {'; '.join(problems)}")
        if source == path:  # keep the uncropped file before the cropped one takes its name
            original.parent.mkdir(parents=True, exist_ok=True)
            os.replace(path, original)
        os.replace(working, path)
    finally:
        working.unlink(missing_ok=True)

    report(path)
    where = original.relative_to(ROOT).as_posix()
    print(f"\nFor docs/channels.md: Res {args.panel[1]}x{args.panel[0]}, Crop {box[2].upper()} {offset}, "
          f"Original `{where}` on this computer")
    return 0


def panel_size(text):
    match = re.match(r"^(\d+)x(\d+)$", text)
    if not match or not int(match[1]) or not int(match[2]):
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, e.g. 768x1024")
    return int(match[1]), int(match[2])


# --- doctor ----------------------------------------------------------------------------


def install_hint():
    if os.name == "nt":
        return "winget install --id Gyan.FFmpeg -e"
    return "brew install ffmpeg" if sys.platform == "darwin" else "sudo apt install ffmpeg"


def cmd_doctor(_args):
    ok = True

    def line(passed, name, detail, required=True):
        nonlocal ok
        ok = ok and (passed or not required)
        print(f"{'ok     ' if passed else 'MISSING' if required else 'note   '}  {name:<11} {detail}")

    line(sys.version_info >= (3, 10), "python", f"{sys.version.split()[0]} (needs 3.10 or newer)")
    try:
        result = run([ytdlp_python(), "-m", "yt_dlp", "--version"], capture_output=True)
        version = result.stdout.strip()
    except ToolError:
        version = ""
    pip = f'"{venv_python()}" -m pip install -U -r requirements.txt'
    line(bool(version), "yt-dlp", f"{version}  (update: {pip})" if version
         else f"run: python -m venv .venv, then {pip}")
    for name in ("ffmpeg", "ffprobe"):
        path = find_tool(name)
        line(bool(path), name, path or install_hint())
    runtime = shutil.which("deno") or shutil.which("node")
    line(bool(runtime), "js runtime", runtime or "install Node.js 22+ or deno; YouTube downloads need it")
    for name in ("ssh", "scp"):
        path = shutil.which(name)
        line(bool(path), name, path or "needed only to copy videos to the Pi", required=False)
    print("\nReady." if ok else "\nFix the MISSING lines, then run doctor again.")
    return 0 if ok else 1


# --- command line ----------------------------------------------------------------------


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # titles often hold characters cp1252 lacks
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Cable box tools for the dev computer.")
    commands = parser.add_subparsers(dest="command", required=True)

    doctor = commands.add_parser("doctor", help="check that this computer has every tool")
    doctor.set_defaults(func=cmd_doctor)

    download = commands.add_parser("download", help="download videos into a channel and check them")
    download.add_argument("urls", nargs="+", metavar="URL")
    download.add_argument("--channel", required=True, help="channel folder, e.g. 01_lofi")
    download.add_argument("--title", help="file name to use (default: the YouTube title)")
    download.add_argument("--overwrite", action="store_true", help="replace an existing file")
    download.set_defaults(func=cmd_download)

    validate = commands.add_parser("validate", help="check that videos will play on the Pi")
    validate.add_argument("paths", nargs="*", type=Path, help="files or folders (default: all channels)")
    validate.set_defaults(func=cmd_validate)

    crop = commands.add_parser("crop", help="crop a video to the screen's shape, placed by hand")
    crop.add_argument("path", type=Path, help="a video in a channel folder")
    crop.add_argument("--offset", type=int, help="skip the picker and use this position in pixels")
    crop.add_argument("--panel", type=panel_size, default=PANEL,
                      help=f"screen size as mounted (default {PANEL[0]}x{PANEL[1]})")
    crop.add_argument("--no-browser", action="store_true", help="print the address, don't open it")
    crop.add_argument("--replace-original", action="store_true",
                      help="replace the kept original with this newer uncropped file")
    crop.set_defaults(func=cmd_crop)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ToolError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
