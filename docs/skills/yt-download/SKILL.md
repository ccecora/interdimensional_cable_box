---
name: yt-download
description: >
  Download YouTube videos as mp4 files optimized for a vertical 1080x728 display (cyberdeck).
  Use this skill whenever the user wants to download a YouTube video, save a YouTube video,
  grab a video for offline playback, download a video to the Pi, or transfer a video to the
  cyberdeck. Also trigger when the user pastes a YouTube URL and asks to do something with it,
  or says things like "download this", "save this video", "grab this for later",
  "put this on the deck", or "get this video on the Pi". Even casual phrasing like
  "can you get this video" or "save this for the deck" should trigger this skill.
---

# yt-download

Download YouTube videos as H.264 mp4 files, optimized for a vertical 1080x728 cyberdeck display running on a Raspberry Pi Zero W.

## Prerequisites

- `yt-dlp` must be installed on the machine running the download
- `ssh`/`scp` access to the Pi is required for transfer (optional)
- `ffprobe` (part of ffmpeg) must be installed for validation

Confirm prerequisites are met before running commands. If not installed:

```bash
# macOS
brew install yt-dlp ffmpeg mpv

# Pi / Linux
pip3 install yt-dlp --break-system-packages
sudo apt install ffmpeg mpv
```

## Channel folder convention

Videos are stored in numbered channel folders under `videos/channels/` at the project root locally, and under `~/videos/channels/` on the Pi. Each folder is named `NN_name`: `NN` is the channel number (one or more digits, leading zeros optional) and `name` is a short label (underscores allowed):

```
videos/channels/
├── 01_lofi/
│   ├── chill_beats.mp4
│   └── rainy_day_mix.mp4
├── 02_ambient/
│   └── forest_sounds.mp4
└── 03_lectures/
    └── intro_to_linux.mp4
```

`tv.sh` only recognises folders matching `^(\d+)_(.+)$` and skips anything else, so every channel folder must follow this pattern.

Channels are a user-defined organizational concept — they have nothing to do with the YouTube channel that posted the video.

## Workflow

**Important: Prompt the user at each step. Do not skip ahead or assume answers.**

### Step 1: Get the video URL

If the user hasn't already provided a URL, ask for one. Accept any format:
- `https://youtube.com/watch?v=XXXXX`
- `https://www.youtube.com/watch?v=XXXXX`
- `https://youtu.be/XXXXX`
- `https://m.youtube.com/watch?v=XXXXX`

If the user provides just a video ID, construct the full URL.

### Step 2: Ask the user for the channel folder

List any existing channel folders so the user can pick one or create a new one:

```bash
ls -d videos/channels/*/ 2>/dev/null || echo "(no channels yet)"
```

Also read the **Lineup** and **Ideas** tables in `docs/channels.md`: they list planned channels
that don't have a folder yet, and channels whose files live on another computer.

Then ask:

> **Which channel should this go in?**
> Existing channels: `01_lofi`, `02_ambient` (or whatever exists)
> Pick one, or name a new one (e.g. `04_tutorials`).

Use their answer as the folder name under `videos/channels/`. If a new name doesn't match `NN_name` (digits, underscore, label), ask again: `tv.sh` would ignore it.

### Step 3: Ask the user for the video filename

Fetch the YouTube title to offer as a default:

```bash
yt-dlp --print title --skip-download "URL"
```

Then ask:

> **What should we title this video?**
> YouTube title is `<VIDEO_TITLE>`. Use that, or enter a custom name?

Use their answer as the filename (append `.mp4` if they don't include it). Sanitize any characters that are problematic for filenames (slashes, colons, quotes, etc).

### Step 4: Download the video

With the user's channel folder and title confirmed, run:

```bash
mkdir -p "videos/channels/CHANNEL"
yt-dlp -f "best[height<=720]" -o "videos/channels/CHANNEL/TITLE.mp4" "URL"
```

Key decisions baked in:
- **720p max**: The display is 1080x728 vertical — 720p matches the narrow dimension perfectly. Higher resolutions waste storage and download time.
- **H.264 mp4**: The Pi Zero W has hardware H.264 decoding. Other codecs (VP9, AV1) will stutter or fail.

If the user requests a specific resolution, respect it, but warn if it exceeds 720p that it won't look better on the display.

If the download fails with a format error:
1. Run `yt-dlp --list-formats "URL"` to see available formats
2. Pick the best available H.264 mp4 format at or below 720p
3. Retry with the specific format code: `yt-dlp -f FORMAT_CODE -o "videos/channels/CHANNEL/TITLE.mp4" "URL"`

If the download fails with extraction or 429 errors, the user likely needs to update yt-dlp:
```bash
pip3 install yt-dlp --upgrade --break-system-packages
```
Remind them to run `hash -r` afterward if the shell can't find the command.

### Step 5: Ask about transfer to the Pi

After download completes, ask:

> **Transfer this to the Pi?** (y/n)

If yes:

```bash
ssh ironhide@192.168.1.151 'mkdir -p ~/videos/channels/CHANNEL'
scp "videos/channels/CHANNEL/TITLE.mp4" ironhide@192.168.1.151:~/videos/channels/CHANNEL/
```

- Hostname: `Ironhide` / User: `ironhide` / IP: `192.168.1.151`

### Step 6: Validate the download

After downloading (and optional transfer), validate the file is playable and at the correct resolution.

**Check file size and codec/resolution:**

```bash
ls -lh "videos/channels/CHANNEL/TITLE.mp4"
ffprobe -v error -show_entries stream=codec_name,width,height,duration -of default=noprint_wrappers=1 "videos/channels/CHANNEL/TITLE.mp4"
```

**Verify the ffprobe output meets all three criteria:**
- `codec_name=h264` — correct codec for Pi Zero W hardware decoding
- `height` is **720 or less** — matches the 1080x728 display
- `duration` looks reasonable for the video length

If any check fails, report the issue to the user:
- **Wrong codec**: redownload with an explicit format code from `yt-dlp --list-formats`
- **Height > 720**: redownload with `-f "best[height<=720]"` or a specific format code
- **0-byte file or missing**: the download silently failed — rerun the yt-dlp command

**Play the first 5 seconds to visually confirm:**

```bash
mpv --length=5 "videos/channels/CHANNEL/TITLE.mp4"
```

**Remote validation (if transferred to Pi):**

```bash
ssh ironhide@192.168.1.151 'ffprobe -v error -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1 ~/videos/channels/CHANNEL/TITLE.mp4 && mpv --length=5 --panscan=1 --video-rotate=270 ~/videos/channels/CHANNEL/TITLE.mp4'
```

Remote validation plays with `--panscan=1 --video-rotate=270` to confirm it looks correct on the vertical display. If playback stutters on the Pi, the resolution or codec is too heavy — redownload at `height<=480`.

### Step 7: Confirm full playback command

After validation passes, remind the user how to play the full video:

```
mpv "videos/channels/CHANNEL/TITLE.mp4"
```

If they have `~/.config/mpv/mpv.conf` set up with `panscan=1` and `video-rotate=270`, no extra flags are needed. Otherwise:

```
mpv --panscan=1 --video-rotate=270 "videos/channels/CHANNEL/TITLE.mp4"
```

### Step 8: Record it in `docs/channels.md`

`videos/` is not in Git, so `docs/channels.md` is the only record of what was downloaded and
where it came from. After every download (and again after a transfer), update it:

- **New channel:** add a row to the **Lineup** table (number, folder, status `collecting`,
  theme) and a `### N · \`NN_name\`` section under **Channel details**. Ask the user for a
  one-line theme. If the channel came from the **Ideas** table, remove it there.
- **The video:** add a row to that channel's table: file name, source URL, duration and
  resolution (from the `ffprobe` output in Step 6), crop offset (`—` until cropping exists),
  where the original is kept (`—` if none), On Pi (`yes` if Step 5 copied it, else `no`), and
  today's date. Update the channel's video count in the Lineup.
- **Re-download of an existing file:** update its row instead of adding a new one.

Then commit the change (`git add docs/channels.md`) and follow the repo's `HANDOFF.md` rule
of adding a progress-log entry. Then ask the user whether to push: pushing makes the record
available from other computers.

## Batch downloads

For multiple URLs, ask the user for the channel folder once (all videos go in the same folder). Titles use YouTube defaults for batch to avoid prompting per-video.

```bash
mkdir -p "videos/channels/CHANNEL"
yt-dlp -f "best[height<=720]" -o "videos/channels/CHANNEL/%(title)s.mp4" "URL1" "URL2" "URL3"
```

If the user provides a playlist URL, ask whether they want the full playlist or specific videos. Ask for the channel folder name. For full playlists:

```bash
mkdir -p "videos/channels/CHANNEL"
yt-dlp -f "best[height<=720]" -o "videos/channels/CHANNEL/%(title)s.mp4" "PLAYLIST_URL"
```

After batch download, validate all files at once, then record every file in
`docs/channels.md` (Step 8):

```bash
for f in videos/channels/CHANNEL/*.mp4; do echo "=== $f ==="; ffprobe -v error -show_entries stream=codec_name,width,height -of default=noprint_wrappers=1 "$f"; done
```

## Quick reference

| What | Command |
|---|---|
| List channels | `ls -d videos/channels/*/` |
| Fetch video title | `yt-dlp --print title --skip-download "URL"` |
| Download single video | `yt-dlp -f "best[height<=720]" -o "videos/channels/CHANNEL/TITLE.mp4" "URL"` |
| List available formats | `yt-dlp --list-formats "URL"` |
| Validate file | `ffprobe -v error -show_entries stream=codec_name,width,height,duration -of default=noprint_wrappers=1 "FILE"` |
| Transfer to Pi | `scp -r "videos/channels/CHANNEL" ironhide@192.168.1.151:~/videos/channels/` |
| Play on Pi | `mpv "$HOME/videos/channels/CHANNEL/TITLE.mp4"` |
| Update yt-dlp | `pip3 install yt-dlp --upgrade --break-system-packages` |
