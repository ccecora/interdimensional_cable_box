# Pi setup not captured in the repo

Everything here was configured by hand over SSH and lives only on the Pi's SD card.
The real state on 2026-12-22 is in [pi-state.txt](pi-state.txt); it wins where this file disagrees.
Items marked **unconfirmed** were suggested in a conversation but never confirmed as
applied. Run the commands in [§9](#9-capture-the-real-state-of-the-pi) and commit the
output so the repo stops depending on memory.

## 1. Identity and access

| Item | Value |
|---|---|
| Hostname | `Ironhide` |
| Shell | **bash**. Aliases and the TTY1 autolaunch go in `~/.bashrc` (Pi OS's `~/.profile` sources it for login shells) |
| User | `ironhide` (not the old default `pi`; SSH failed until the real username was used) |
| IP | `192.168.1.151` on the home LAN. Not known to be a DHCP reservation; set one on the router so scripts can rely on it |
| SSH | `ssh ironhide@192.168.1.151`. Key login works from the MacBook (2026-12-22). `ironhide.local` did not resolve from it. `ironhide@raspberrypi.local` won't work because the hostname isn't `raspberrypi` |
| Remote desktop | Not available. Raspberry Pi Connect screen sharing needs a 64-bit OS with Wayland (Pi 4/5/400 class) |

## 2. OS image

- **Raspberry Pi OS Lite (32-bit)**, Debian 13 **Trixie** (`cat /etc/os-release`).
- Flashed with **Raspberry Pi Imager**, macOS build. In Imager's settings (gear icon):
  hostname, SSH enabled, username/password, Wi-Fi SSID/password, all set before writing,
  so the Pi boots headless and joins Wi-Fi with no keyboard or monitor.
- Boot files live in **`/boot/firmware/`** on Trixie (not `/boot/`).
- Display driver: KMS, `dtoverlay=vc4-kms-v3d` in `config.txt`. **Keep it**; removing it
  kills hardware video acceleration.

## 3. Display rotation

The panel is mounted vertically. History of what was tried:

| Attempt | Where | Result |
|---|---|---|
| `display_rotate=1` | `config.txt`, under `[all]` | No effect: legacy firmware setting, ignored by KMS |
| `video=HDMI-A-1:rotate=90` | `config.txt`, under `[all]` | No effect at the time. `video=` is a **kernel command-line** option; it belongs in `cmdline.txt` |
| `fbcon=rotate:3` (270°) | appended to the single line in `/boot/firmware/cmdline.txt` | Suggested to rotate the text console; **result unconfirmed** |
| `video=HDMI-A-1:rotate=90` | reported later as "already specified in my boot config" | **Active**: OSD testing showed mpv's output being rotated after rendering |

**Checked 2026-12-22:** `video=HDMI-A-1:rotate=90` is only in `config.txt` and is not in
`/proc/cmdline`, so KMS rotation is probably **not** active; `fbcon=rotate:3` is in
`cmdline.txt`. Not yet confirmed on the screen.

**Earlier belief (likely wrong):** KMS scanout rotation `video=HDMI-A-1:rotate=90` is active
(most likely in `cmdline.txt`, despite the design doc saying `config.txt`), and mpv adds
`--video-rotate=270`. That combination was confirmed by eye to show video correctly. Verify
with `cat /proc/cmdline` and `grep -n rotate /boot/firmware/config.txt`.

Rotation values: `rotate=90` is clockwise, `rotate=270` counter-clockwise; for fbcon,
`1` = 90° clockwise, `3` = 270°.

## 4. mpv

Installed with `sudo apt install mpv`.

`~/.config/mpv/mpv.conf` **does not exist** on the Pi (2026-12-22). Intended contents:

```
panscan=1
video-rotate=270
```

**Unconfirmed** additions from the audio conversation:

```
ao=alsa
audio-device=alsa/default
```

- `panscan=1` crops the sides so the video fills the portrait screen with no black bars
  (user's explicit preference).
- `video-rotate=270` pairs with the KMS rotation above. If the rotation setup changes, retest.
- **Hardware decoding must be asked for** (`--profile=fast --hwdec=v4l2m2m-copy`, set in `tv.sh`).
  Measured on the Pi 2026-12-22, about 9 s per run after start-up:

  | Video | Options | Dropped frames | CPU | In sync |
  |---|---|---|---|---|
  | 540x360, 24 fps | `profile=fast`, software | 132 | 98% | no, 2 s behind |
  | 540x360, 24 fps | `+ hwdec=v4l2m2m-copy` | 0 | 65% | yes |
  | 540x720, 30 fps (the cropped size) | `+ hwdec=v4l2m2m-copy` | 0 | 88% | yes |
  | 540x720, already turned 90° | `hwdec=v4l2m2m`, no `--video-rotate` | 0 | 44% | yes |

  Plain `hwdec=v4l2m2m` with `--video-rotate` logs overlay errors and probably shows no picture.
  Saving videos already turned would halve the load, if Stage 2's banner or 60 fps videos need the
  room; how that looks on the screen hasn't been checked.
- mpv takes about 10 s from launch to a moving picture.

Channel-engine launch flags (confirmed working in testing):

```bash
mpv --panscan=1 --video-rotate=270 \
  --input-ipc-server=/tmp/mpv.sock \
  --really-quiet --no-terminal --fs --loop-playlist \
  <files>
```

## 5. Audio (HDMI → monitor aux jack) — unconfirmed

Checked 2026-12-22: HDMI audio is card 0, device 0 (`vc4hdmi`). `hdmi_drive` is not set and
`/etc/asound.conf` doesn't exist. Sound itself wasn't tested.

Steps suggested, not confirmed as applied:

1. `/boot/firmware/config.txt`: `hdmi_drive=2` (force HDMI audio mode). The conversation
   also suggested `audio_pwm_mode=515`, which concerns the analog PWM output and is
   irrelevant here. These are legacy-firmware settings; under KMS check whether they matter.
2. `aplay -l` to find the HDMI card number.
3. `/etc/asound.conf`:
   ```
   defaults.pcm.card 0
   defaults.pcm.device 0
   defaults.ctl.card 0
   ```
   (adjust to the card `aplay -l` shows)
4. mpv.conf: `ao=alsa`, `audio-device=alsa/default`.
5. Test: `aplay /usr/share/sounds/alsa/Noise.wav`, then a video.

## 6. Packages and tools on the Pi

| Tool | How it was installed | Notes |
|---|---|---|
| mpv | `apt` | |
| yt-dlp | `sudo apt remove yt-dlp`, then `sudo pip3 install yt-dlp --break-system-packages` | Lands in **`/usr/local/bin/yt-dlp`**. After switching, bash had cached `/usr/bin/yt-dlp`; `hash -r` fixed it. Update with `sudo pip3 install -U yt-dlp --break-system-packages` |
| python3-pip | `sudo apt install python3-pip` (if missing) | `--break-system-packages` is needed because Trixie blocks global pip installs; harmless for a standalone CLI |
| ffmpeg / ffprobe | `sudo apt install ffmpeg` | Needed for validation and for merging DASH video+audio |
| python3 | preinstalled | Used for JSON and the mpv socket in `tv.sh` |
| fonts-terminus | **not yet installed** | `sudo apt install fonts-terminus`, needed for the OSD |

## 7. Video storage on the Pi

- Channels live in `~/videos/channels/NN_name/` (parsing rules in the design doc). Videos
  are copied from a dev machine with `scp`; the repo's local copies under
  `videos/channels/` are gitignored.
- Early tests used files such as `videos/raw/french_house_to_whimsically_vibe_to_720.mp4`.
- The repo's `bin/tv.sh` is deployed to `~/bin/tv.sh` (2026-12-22; how: README, Deploy).
- Optional USB storage: `lsblk`, then `sudo mkdir -p /mnt/usb && sudo mount /dev/sda1 /mnt/usb`.
  Needs an OTG hub if anything else uses the single USB data port.

## 8. Dev machines

### Setting up a new computer

Everything needed to continue is in Git except the items below.

1. `git clone https://github.com/ccecora/interdimensional_cable_box.git`
2. Tools, from the repo root:
   - ffmpeg: `winget install --id Gyan.FFmpeg -e` (Windows), `brew install ffmpeg` (macOS) or
     `sudo apt install ffmpeg` (Linux).
   - A JavaScript runtime, which YouTube downloads need: Node.js 22+ or deno.
   - yt-dlp, in a virtual environment (Python 3.10+): `python -m venv .venv`, then
     `.venv\Scripts\python -m pip install -r requirements.txt` (Windows) or
     `.venv/bin/python -m pip install -r requirements.txt` (macOS, Linux).
   - Check it all with `python tools/cabletv.py doctor` (`python3` on macOS and Linux).
   - Optional: mpv, for playing videos locally.
3. SSH to the Pi: `ssh ironhide@192.168.1.151` with the password set in Imager. The README's
   `ssh pi` form needs a host alias in `~/.ssh/config`:
   ```
   Host pi
     HostName 192.168.1.151
     User ironhide
   ```
   Optionally `ssh-copy-id pi` for password-free control.
4. Claude Code skill: `mkdir -p ~/.claude/skills/yt-download && cp docs/skills/yt-download/SKILL.md ~/.claude/skills/yt-download/`
   (claude.ai has its own copy of the skill on your account).
5. Videos are **not** in Git (`videos/` is ignored); `docs/channels.md` lists every video
   with its source URL. The Pi's `~/videos/channels/` holds the
   copies that play; pull them back with `scp -r pi:~/videos/channels videos/` if needed, or
   re-download. Originals kept for re-cropping need to be copied over by hand.
6. Not carried over and not needed: `.context/` (superseded by `docs/design/`) and
   `.claude/settings.local.json` (local Claude Code permissions).

### Machines used so far

- **MacBook** (`macbookair`): the repo is cloned at
  `~/Desktop/projects/interdimensional_cable_box` (remote
  `github.com/ccecora/interdimensional_cable_box`). Used for SSH, Imager and downloads:
  `brew install yt-dlp ffmpeg mpv`. `pip install mpv` installs a Python binding, not the
  player; uninstall it if present. The README's `ssh pi` implies a `pi` host alias in
  `~/.ssh/config`.
- **Windows PC** (`jazz`): another clone at
  `C:\Users\chase\projects\interdimensional_cable_box`. The skill's install commands assume
  macOS/Linux; use WSL or `winget`/`scoop` equivalents there. Checked 2026-12-22:
  - Windows 11, PowerShell 5.1 plus Git Bash; i7-12700K, RTX 4070, 464 GB free.
  - Has: git 2.43, OpenSSH 9.5 (`ssh`, `scp`), Python 3.13 and 3.11, Node 22, winget, choco.
  - Missing when checked: yt-dlp, ffmpeg/ffprobe, mpv. yt-dlp is now in the repo's `.venv`;
    ffmpeg 9.1 is installed with winget. `doctor` reports Ready.
  - Key login to the Pi works (set up 2026-12-22). No `~/.ssh/config`, so no `pi` alias.
  - On the same subnet as the Pi's recorded address (`192.168.1.157/24`), but
    `192.168.1.151`. `ironhide.local` resolves here while the Pi is on.
  - Git checks files out with CRLF here (`core.autocrlf=true`); `.gitattributes` keeps
    `*.sh` as LF so scripts copied to the Pi still run.
- **yt-download skill:** installed for Claude Code at `~/.claude/skills/yt-download/` on the
  Mac and as a claude.ai skill; reference copy in `docs/skills/`. It hard-codes
  `ironhide@192.168.1.151`. Downloads and validation now go through `tools/cabletv.py`.

## 9. Capture the real state of the Pi

Run from a dev machine and commit the output (for example as `docs/pi-state.txt`) so the
next person doesn't rely on this file's guesses:

```bash
ssh ironhide@192.168.1.151 '
  echo "== os ==";        cat /etc/os-release | head -4; uname -a
  echo "== cmdline ==";   cat /proc/cmdline
  echo "== config.txt (non-comment) =="; grep -v "^\s*#" /boot/firmware/config.txt | sed "/^\s*$/d"
  echo "== display modes =="; cat /sys/class/drm/card*-HDMI-A-1/modes 2>/dev/null
  echo "== mpv.conf ==";  cat ~/.config/mpv/mpv.conf 2>/dev/null
  echo "== asound.conf =="; cat /etc/asound.conf 2>/dev/null
  echo "== audio devices =="; aplay -l 2>/dev/null
  echo "== tools ==";     which mpv yt-dlp ffprobe python3; yt-dlp --version; mpv --version | head -1
  echo "== fonts ==";     fc-list | grep -i terminus
  echo "== videos ==";    find ~/videos -maxdepth 3 -type d 2>/dev/null
  echo "== deployed tv.sh =="; cat ~/bin/tv.sh 2>/dev/null
  echo "== services ==";  systemctl list-unit-files --state=enabled | grep -iE "power|tv" 
  echo "== rc files ==";  ls -la ~/.bashrc ~/.bash_profile ~/.profile 2>/dev/null
  echo "== bin ==";       ls -la ~/bin 2>/dev/null
'
```

## 10. Everyday commands (from the "Cyberdeck Video Commands" cheat sheet)

```bash
# Download on a dev machine
python tools/cabletv.py download "URL" --channel 01_lofi

# Stream without downloading (the Zero W can't decode higher than ~480p live)
yt-dlp -f "best[height<=480]" -o - "URL" | mpv -

# Play
mpv video.mp4                                     # with mpv.conf in place
mpv --panscan=1 --video-rotate=270 video.mp4      # without it

# Copy from a dev machine
scp video.mp4 ironhide@192.168.1.151:~/

# Inspect a file
ffprobe -v error -show_entries stream=codec_name,width,height,duration -of default=noprint_wrappers=1 video.mp4
yt-dlp --list-formats "URL"
```
