# Design decisions and problems solved

## Design decisions

| Decision | Why | Alternatives rejected |
|---|---|---|
| **Raspberry Pi OS Lite (32-bit, Trixie)** | Lightest current OS for a 512 MB single-core board; no desktop to compete for RAM | **LibreELEC/Kodi** was the first pick, but its last Pi Zero build is 9.2 (2020, Kodi 18); 10.0+ has no Zero/Pi 1 images |
| **mpv for playback** | Lightweight, hardware-accelerated, plays nearly every format, JSON IPC socket for scripting | Browser playback: the Zero W can't handle HTML5 video |
| **yt-dlp for YouTube**, download first rather than stream | Local files can use higher quality (up to 1080p here); streaming must stay ≤480p | Kodi YouTube add-on (went with LibreELEC) |
| **Download up to 1080p, save as 1024x768** | A cropped 720p video fills only half of the panel's pixels; cropped 1080p fills all of them. Replaces the 720p cap | 720p; 1440p and up (no gain) |
| **H.264 only** | The Zero W's hardware decoder handles H.264; VP9/AV1 stutter or fail | |
| **Fill the screen, crop the sides** (first with `panscan=1`; now in `cabletv.py crop`) | User explicitly wanted no black bars, accepting cropped sides | Letterboxing; rotating the video to fill |
| **Turn videos while cropping; `tv.sh` doesn't rotate** | Lets the Pi show decoded frames directly: full detail at 45% CPU instead of dropping 1 frame in 4 (figures in `docs/pi-setup.md` §4) | Rotating in mpv: only manages 540x720 |
| **At most 30 fps** | Tested smooth, and even on a 60 Hz screen; `crop` reduces faster videos | 60 fps |
| **Keep the KMS driver** | Needed for hardware-accelerated video | Legacy driver (would make `display_rotate` work but loses acceleration; deprecated) |
| **Subfolders = channels**, under `~/videos/channels/` | User's choice; simplest mental model | Flat folder, playlist files |
| **Channel folders `NN_name`** (e.g. `01_lofi`, `0_short_clips`), parsed `^(\d+)_(.+)$`, sorted by number, non-matching folders skipped with a warning | User-defined channel number + label, unrelated to the YouTube uploader; numeric sort avoids `10_` sorting before `2_`; gaps in numbering are fine | Using the YouTube channel name (built first, then explicitly rejected); plain names |
| **OSD shows `CH <int>: <name>`**, leading zeros dropped, underscores shown as spaces | Reads like a TV | |
| **State keyed by directory name**, with cached `number` and `name` | Renumbering a channel keeps its position | Keyed by index |
| **Build in stages on the real hardware**; each stage passes its criteria before the next; extend `tv.sh`, never rewrite | No throwaway prototypes | Build everything at once (an early chat draft did this and was dropped) |
| **Local input is primary** (arrow keys, Space, Esc via an evdev reader spawned with `--input k`; USB controller later as `--input c`); SSH is a peer on the same FIFO | The box is used in front of the screen; SSH stays for development | SSH-only control |
| **TV remote: infrared universal remote (Acoyer SRP9232D) read by a GPIO27 IR receiver** | Classic channel up/down buttons; keeps the only USB data port free; the receiver fits the front panel; any IR remote can replace it | Bluetooth remotes (few have channel buttons, unreliable pairing reports), Samsung Bluetooth Smart Remote (doesn't pair with Linux), Flirc USB receiver (uses the USB port) |
| **Boot always starts on channel index 0** | Predictable power-on, like a TV's default channel | Resume last channel |
| **Channel up/down mid-playback, resume per channel** | User wants TV-like surfing and to return to the exact spot | Finish video first; restart video; forget position |
| **Forward and backward cycling** | Like a TV remote's up/down | Forward only; random |
| **One persisted shuffled playlist per channel** | Stable order across reboots; rebuilt only when files change | Reshuffle every start |
| **mpv playlist mode, relaunch only on channel switch** | No gaps between videos; less process churn on a slow CPU | Relaunch mpv per video (first draft) |
| **Named pipe `/tmp/tv_control` opened with `exec 3<>`** | Any process (SSH, future remote) can send `next`/`prev`/`quit`; read-write open means reads don't block without a writer | `socat`; signals |
| **Inline python3 for JSON + socket** | Always present on Pi OS; no extra packages | `jq`, `socat` |
| **State in `~/.tv_state.json`** | Simple, human-readable | sqlite |
| **OSD via `osd-overlay` + ASS `\frz90`** | Only mpv path that renders rotated text (see problem log) | `show-text`, `--osd-msg1` |
| **OSD look: simple `CH 2: nature`, Terminus font, lime green `#00FF44`, 3 px black border, top-right** | User wanted a blocky retro-TV feel and minimal text | Richer "TV guide" text |
| **Boot via `~/.bashrc` on tty1** (the Pi's shell is bash); SSH sessions never auto-launch | User asked for a shell-rc launch; the design originally said `.zshrc` | systemd unit (still viable) |
| **Crop videos to the panel's portrait shape before they reach the Pi, with the user choosing where the crop sits** (`tools/cabletv.py crop`): one position per video | `panscan=1` always crops around the centre, which can cut off the subject | Centre crop at playback time (today) |
| **Do all cropping on the computer, never on the Pi** | Re-encoding on a Zero W would take far too long | Cropping on the Pi |
| **Keep the uncropped original** of every video, in `videos/originals/NN_name/` | Allows re-cropping later | Keeping only the cropped file |
| **Dev tooling is one Python script, `tools/cabletv.py`**, standard library only, with yt-dlp in `.venv` | Same commands on macOS, Windows and Linux | Per-OS shell scripts; WSL; Docker (the crop preview needs a local window) |
| **Power button: any press = graceful shutdown** | Simplicity; avoids SD corruption from pulled plugs | Long press = forced off |
| **Power SW on GPIO3** | Only pin that also wakes a halted Pi | |
| **330 Ω on each LED** | Limits current to protect GPIO | |
| **yt-download skill prompts at every step** | User wants to pick channel and filename each time; hard-codes the Pi address; validates codec/resolution and test-plays 5 s | Fully automatic naming |

## Problems hit and fixes

### Setup

| Problem | Cause | Fix |
|---|---|---|
| LibreELEC download page had no Pi Zero image | Support dropped after 9.2 | Switched to Pi OS Lite + mpv + yt-dlp |
| "Should I download the Linux Imager on a Mac?" | | Use the macOS `.dmg` build |
| Nothing on the monitor after first boot | Headless boot; Lite has no desktop | Expected. Confirm via SSH. Check the **mini**-HDMI port/adapter (an earlier answer wrongly said micro) and power the monitor on its input before the Pi boots |
| SSH password rejected | Used `pi@` but a custom username was set in Imager | `ssh ironhide@…` |
| Raspberry Pi Connect as a fallback | Not supported on the Zero W | Fixed SSH instead |

### Display rotation

| Problem | Cause | Fix |
|---|---|---|
| `display_rotate=1` in `config.txt` did nothing | Ignored by the KMS driver Trixie/Bookworm use | Don't use it |
| `video=HDMI-A-1:rotate=90` in `config.txt` did nothing | Kernel command-line option placed in the firmware config | Belongs in `/boot/firmware/cmdline.txt` (single line). It later ended up active |
| Text console orientation | KMS `video=` setting vs console | `fbcon=rotate:3` in `cmdline.txt` (result unconfirmed) |
| Video orientation | | Was `--video-rotate=270` in mpv; now videos are saved turned |
| Black bars around landscape video on the portrait panel | mpv preserves aspect ratio | Was `panscan=1`; now `cabletv.py crop` |

### OSD channel banner (the long one)

Goal: a readable banner in the physical top-right corner of the portrait screen.

1. `{\an9}` ASS alignment in `--osd-msg1` → "broken escape sequence"; text in the wrong place.
2. mpv's `--osd-align-x/y` flags → landed in the top-right of the **unrotated** frame.
   `--osd-align-x=left --osd-align-y=top` maps to the physical top-right, but text is sideways.
3. Root cause: the KMS rotation happens **after** mpv renders, so the OSD is rotated with
   everything else. `display_rotate` (which would avoid this) is ignored by KMS.
4. `{\frz90}` in `--osd-msg1` → printed literally. `--osd-msg1` is plain text.
5. `show-text` over IPC with `\frz90` → also printed literally. Plain text.
6. **`osd-overlay` over IPC with `ass-events` → works.** First attempt `\an7\frz90` rotated
   correctly but was cut off; `\pos(700,50)` put it low and too far right (only "CH" visible).
7. Axis mapping under `rotate=90`: ASS **x controls physical top↔bottom** (0 = top) and
   **y controls physical right↔left** (0 = right).
8. Final: `{\an3\frz90\pos(30,30)}CH 1: lofi`. `\an3` anchors so the text grows inward
   from the corner instead of off-screen. Confirmed on the panel.

```python
import socket, json
s = socket.socket(socket.AF_UNIX); s.connect('/tmp/mpv.sock')
s.send(json.dumps({'command': ['osd-overlay', 1, 'ass-events',
    '{\\an3\\frz90\\pos(30,30)}CH 1: lofi']}).encode() + b'\n')
# clear:
s.send(json.dumps({'command': ['osd-overlay', 1, 'none', '']}).encode() + b'\n')
```

`--osd-font`, `--osd-color` etc. do not affect `osd-overlay`; style inline with ASS
(`\fn`, `\fs`, `\c`, `\bord`, `\3c`; colours in BGR). The fully styled string is untested.

To test without a full script: start mpv in the background with
`--input-ipc-server=/tmp/mpv.sock … &`, then send commands with a `python3 -c` one-liner.

### yt-dlp and downloads

| Problem | Cause | Fix |
|---|---|---|
| `HTTP Error 429`, `nsig extraction failed`, "YouTube is forcing SABR streaming", `Requested format is not available` | apt's yt-dlp was months out of date | Remove apt package; `sudo pip3 install yt-dlp --break-system-packages` |
| `-bash: /usr/bin/yt-dlp: No such file or directory` | bash cached the old path | `hash -r` (new binary is `/usr/local/bin/yt-dlp`) |
| `bestvideo[ext=mp4]+bestaudio[ext=m4a]` failed | Same stale yt-dlp; over-specific selector | Fell back to `best[height<=720]` |
| Downloads look poor | `best[height<=720]` picks pre-muxed streams that YouTube caps around 360p–480p | Use DASH `bestvideo…+bestaudio` with `vcodec^=avc1` and `--merge-output-format mp4` (**fixed** 2026-12-22 in `tools/cabletv.py`: the same video went from 640x360 to 1280x720) |
| `mpv: command not found` on the Mac after `pip install mpv` | That package is a Python binding | `pip3 uninstall mpv; brew install mpv` |

### Skill iterations (yt-download)

1. Download to `%(title)s.mp4`; optional `scp` to the Pi.
2. Added validation: file size, `ffprobe` codec/resolution, 5 s test play.
3. Hard-coded `ironhide@192.168.1.151`.
4. Organised by YouTube uploader with `%(channel)s/` → **user corrected:** "channel" means the
   project's own `NN_name` folders. (The skill then used `videos/NN_name/`, missing the
   `channels/` level the repo uses; corrected to `videos/channels/NN_name/`.)
5. Final: prompts for URL, channel folder (lists existing ones), filename (offers the YouTube
   title), transfer y/n; validates `h264` and height ≤ 720; remote test play uses
   `--panscan=1 --video-rotate=270`.
