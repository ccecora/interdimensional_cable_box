# Cyberdeck TV — Design Document & Conversation Context

## Project Overview

A Raspberry Pi Zero W cyberdeck housed in an old PC case. The monitor is 1024x768 oriented vertically, connected via HDMI. Videos are downloaded with yt-dlp, cropped to portrait and turned on a computer (`tools/cabletv.py crop`), and played with mpv.

The PC case's front panel connectors (POWER SW, RESET SW, POWER LED, HDD LED) are wired to the Pi's GPIO pins per the wiring diagram in `pi-panel-circuit.html`.

## Goal

Build a "TV channel" system that:
- Loops through videos in channel subfolders like a TV
- Supports channel up/down (forward and backward cycling)
- Saves playback position (timestamp) per video so switching channels and switching back resumes mid-video
- Displays a retro-styled OSD channel banner on switch
- Launches automatically on boot via `~/.bashrc`
- Is controlled primarily by local input on the Pi (keyboard now, USB controller later)
- SSH control remains available as a peer transport for development and remote debugging

---

## Development Stages

Build iteratively in the production framework. Each stage must pass its success criteria on hardware before moving to the next. No throwaway prototypes — every piece written here is what ships. Stages add to the same `tv.sh`; we don't rewrite, we extend.

### Stage 1: Channel playlist loop ✓ Complete

Minimal `tv.sh` that launches mpv against one channel folder with `--loop-playlist`. No IPC, no state, no overlay.

- **Files:** `~/bin/tv.sh` (minimal)
- **Success criteria:**
  - All videos in `~/videos/channels/01_lofi/` play in sequence
  - After the last video, playback loops back to the first
  - Video is correctly oriented (vertical) on the physical display
  - Gap-free transitions between videos (no visible black frames or stutters; if mpv cannot achieve this natively, this becomes an investigation task before moving on)
  - `Ctrl-C` from a terminal cleanly exits mpv

### Todo (before Stage 2)

- [x] Add a dummy `videos/channels/` directory framework to the repo with placeholder subfolders (`01_lofi/`, `02_toonami/`, `03_ddr/`, matching `docs/channels.md`) and a `.gitkeep` in each, so the repo reflects the expected structure without committing actual video files
- [x] Update README with proper usage covering both contexts: running directly on the Pi (TTY1) vs. launching/controlling over SSH

### Stage 2: Channel overlay

Add the mpv IPC socket and a Python helper that sends `osd-overlay` to display the channel name. Validate the full styled ASS string (font, color, border) on hardware — this has not been tested yet (see Open Design Questions).

The overlay must fire on **every channel entry** — both initial startup and channel-switch events. Build it as a reusable function so Stage 3 wires it into the switch flow without duplication.

- **Files:** `~/bin/tv.sh` (adds `--input-ipc-server`, overlay function, fires on launch)
- **Success criteria:**
  - Channel name banner appears in physical top-right corner whenever mpv launches against a channel
  - Text is correctly oriented (counter-rotated via `\frz90`)
  - Terminus font, lime green (`#00FF44`), 3px black border render correctly
  - Overlay clears after ~3 seconds (duration TBD — see Open Design Questions)
  - Video plays underneath without interruption while overlay is visible
  - Overlay function is callable from anywhere in `tv.sh` (not hardcoded to launch path)

### Stage 3: Channel switching with resume

Add the named control pipe, `tv-remote.sh`, the local keyboard reader (`--input k`, default), the channel list scan, and `~/.tv_state.json` persistence. Position must be saved via IPC `get_property` (`time-pos`, `playlist-pos`) before mpv is killed.

**Keymap (local keyboard and IR remote):**

| Key | Command |
|-----|---------|
| `→` (Right arrow) | `next` (channel up) |
| `←` (Left arrow) | `prev` (channel down) |
| `Space` | `pause` (toggle pause/play) |
| `Esc` | `quit` |
| Remote CH+ (`KEY_CHANNELUP`) | `next` |
| Remote CH− (`KEY_CHANNELDOWN`) | `prev` |
| Remote OK or Play/Pause (`KEY_OK`, `KEY_ENTER`, `KEY_PLAYPAUSE`) | `pause` |

`pause` is a new command on the bus — main loop forwards it to mpv via IPC (`cycle pause`) without killing mpv or changing channel.

The local input reader opens every input device that reports these keys (the keyboard and the `gpio_ir_recv` IR device), not only the keyboard. Remote hardware and setup: `docs/hardware.md` and `docs/pi-setup.md` §11.

- **Files:** `~/bin/tv-remote.sh`, local keyboard reader (likely `~/bin/tv-input.py`), `~/bin/tv.sh` (full main loop + state persistence + `--input` flag + child-process spawn)
- **Success criteria:**
  - Right/Left arrows on the local keyboard advance/reverse channels; Space toggles pause; Esc quits
  - `ssh pi 'tv-remote.sh next'` also advances; `prev`, `pause`, and `quit` work the same way (peer to local input)
  - Local keyboard and SSH peer can both be exercised in the same session without conflict
  - CH+/CH− on the IR remote change channel and OK pauses, alongside the keyboard and SSH
  - Overlay flashes the new channel name on each switch (reuses Stage 2 overlay function)
  - Switching away from a channel and back resumes on the same video, within 1 second of where playback left off
  - `~/.tv_state.json` reflects current channel, video index, and timestamp after each switch
  - Any `quit` source saves state and cleanly exits (mpv terminated, child reader terminated)
  - Playlist within a channel only rebuilds when files are added/removed from the folder
  - `--input c` is parsed but may exit with "not implemented" — wiring lands in a future stage

### Stage 4: Auto-launch on boot

Wire `~/.bashrc` to auto-launch `tv.sh` on TTY1 and expose aliases for control from secondary SSH sessions.

- **Files:** `~/.bashrc` additions
- **Success criteria:**
  - Pi boots → physical display shows the first channel within a few seconds of login on TTY1
  - Boot always starts on the first channel (channel index 0), regardless of what was playing in the prior session
  - SSH sessions get a normal shell (do NOT auto-launch `tv.sh`)
  - `tv`, `tvn`, `tvp`, `tvq` aliases work from any SSH session

---

## Hardware & OS Details

- **Board:** Raspberry Pi Zero W
- **OS:** Raspbian Trixie (uses KMS display driver `vc4-kms-v3d`)
- **Display:** 1024x768 monitor, physically mounted vertically (portrait)
- **Rotation method:** none on the Pi (corrected 2026-12-22). The `video=HDMI-A-1:rotate=90` line in `config.txt` has no effect; videos are saved already turned, and OSD text is turned with `\frz90`
  - `display_rotate=3` does NOT work on Trixie/Bookworm — ignored by KMS driver
  - Cannot remove KMS overlay (`dtoverlay=vc4-kms-v3d`) — would lose hardware acceleration needed for video playback on Zero W
- **Video player:** mpv
- **Shell:** bash
- **Python3:** available on the Pi

---

## Directory Structure

```
~/videos/channels/
  ├── 01_lofi/
  │   ├── track1.mp4
  │   └── track2.mp4
  ├── 02_nature/
  │   ├── forest.mp4
  │   └── ocean.mp4
  └── 03_synthwave/
      └── neon.mp4
```

Each channel is a subdirectory of `~/videos/channels/` in the format `NN_name/` (see [Channel Parsing](#channel-parsing) under Architecture for the exact rules).

---

## Critical Technical Findings (from testing)

### Screen Rotation & OSD

**Corrected 2026-12-22:** nothing on the Pi rotates the picture. The monitor is a landscape screen mounted on its side, so everything mpv draws appears turned. Where this section says "KMS rotation", read "sideways monitor"; the OSD rules are the same. This means:

1. Videos must be turned beforehand (`tools/cabletv.py crop`); don't add `--video-rotate`
2. mpv's OSD coordinate system does NOT rotate with the KMS rotation
3. `--osd-align-x=left --osd-align-y=top` maps to the physical top-right corner of the vertical screen
4. OSD text rendered via `--osd-msg1` or `show-text` is plain text only — no ASS tag support, so text appears sideways after KMS rotation

### Working OSD Solution: `osd-overlay`

The `osd-overlay` IPC command supports full ASS rendering, including `\frz90` to counter-rotate text.

**Confirmed working command:**

```python
import socket, json
s = socket.socket(socket.AF_UNIX)
s.connect('/tmp/mpv.sock')
s.send(json.dumps({'command': [
    'osd-overlay', 1, 'ass-events', '{\\an3\\frz90\\pos(30,30)}CH 1: lofi'
]}).encode() + b'\n')
```

**To clear the overlay:**

```python
s.send(json.dumps({'command': [
    'osd-overlay', 1, 'none', ''
]}).encode() + b'\n')
```

**Key ASS parameters:**
- `\an3` — anchor point so text flows inward from corner (not off-screen)
- `\frz90` — rotates text 90° to counter the KMS rotation
- `\pos(30,30)` — positions in physical top-right corner of vertical screen

### OSD Styling

The `--osd-font`, `--osd-color`, etc. mpv flags do NOT apply to `osd-overlay`. All styling must be inline ASS:

```
{\an3\frz90\pos(30,30)\fnTerminus\fs28\c&H44FF00&\bord3\3c&H000000&}CH 2: nature
```

- ASS uses BGR color format: lime green `#00FF44` → `&H44FF00&`
- Font: Terminus (install via `sudo apt install fonts-terminus`)
- Font size: 28
- Border: 3px black outline

**This styled version has NOT been tested yet — should be tested before building.**

### mpv Launch Flags (confirmed working)

```bash
mpv --profile=fast --hwdec=v4l2m2m --drm-draw-plane=overlay --drm-drmprime-video-plane=primary \
  --input-ipc-server=/tmp/mpv.sock \
  --really-quiet \
  --no-terminal \
  --fs \
  --loop-playlist \
  videos/channels/01_lofi/
```

Note: `--osd-font` and `--osd-color` flags are NOT needed since OSD uses ASS inline styling via overlay.

---

## Architecture

### Process Model

One single bash script (`tv.sh`) running as a loop:

```
boot → .bashrc → tv.sh
                  │
                  ├─ scan ~/videos/channels/ → build sorted channel list
                  ├─ load state from ~/.tv_state.json
                  ├─ create named pipe /tmp/tv_control
                  │
                  └─ MAIN LOOP:
                       │
                       ├─ launch mpv with:
                       │    • playlist of current channel's folder
                       │    • --start=<saved timestamp>
                       │    • --playlist-start=<saved video index>
                       │    • --loop-playlist (keep cycling within channel)
                       │    • IPC socket at /tmp/mpv.sock
                       │
                       ├─ flash OSD overlay via IPC (channel name, ~3 sec)
                       │
                       └─ POLL LOOP (while mpv is alive):
                            read from /tmp/tv_control (named pipe)
                            │
                            ├─ "next"  → save position via IPC → kill mpv → channel++ → restart MAIN LOOP
                            ├─ "prev"  → save position via IPC → kill mpv → channel-- → restart MAIN LOOP
                            ├─ "pause" → send `cycle pause` via IPC (mpv toggles; loop continues)
                            └─ "quit"  → save position via IPC → kill mpv → exit
```

### mpv Playlist Mode

Rather than relaunching mpv per video, mpv handles the full channel playlist natively with `--loop-playlist`:
- Plays all videos in the channel folder sequentially and loops
- No gaps between videos
- Only kill/relaunch mpv on channel switches
- Query mpv via IPC for current playlist index + timestamp when saving state

### Channel Parsing

Channels live under `~/videos/channels/` and each directory must match the pattern `NN_name/`:

- `NN` — channel number, one or more digits (leading zeros optional; parsed as an integer)
- `name` — channel name (underscores allowed within; will be displayed in the OSD)

**Scanning rules:**
1. Glob `~/videos/channels/*/`
2. For each directory, match the basename against `^(\d+)_(.+)$`
3. Skip non-matching directories (log a warning)
4. Sort matched directories by the parsed numeric prefix (ascending)
5. The sorted list is the ordered channel list; index 0 = lowest-numbered channel

**OSD display format:** `CH <number>: <name>` — e.g. `01_lofi/` renders as `CH 1: lofi`. Number is the parsed integer (leading zeros dropped). Underscores within `name` are converted to spaces for display only (e.g. `02_late_night/` → `CH 2: late night`).

**Cycling:**
- `next` / `prev` cycle through the sorted list and wrap at the ends
- Gaps in the numbering are fine (`01_lofi`, `03_synth` yields a 2-channel list — `02` is just skipped, not "missing")
- Cycling is by list position, not by channel number

**Edge cases:**
- Empty `~/videos/channels/` or zero matching directories — `tv.sh` exits with a clear error
- Duplicate channel numbers — both are kept; sort is stable, directory name breaks ties
- Channel added/removed between runs — state file is reconciled on launch: stale entries pruned, new directories get a fresh entry (`video_index: 0`, `timestamp: 0.0`)

### State File (`~/.tv_state.json`)

State is keyed by directory name (stable across renumbering — renaming `02_nature` to `05_nature` preserves its position). `current_channel_index` is a position into the sorted channel list, always reset to 0 on boot (see Stage 4).

```json
{
  "current_channel_index": 0,
  "channels": {
    "01_lofi": {
      "number": 1,
      "name": "lofi",
      "playlist": ["track1.mp4", "track2.mp4"],
      "video_index": 0,
      "timestamp": 142.5
    },
    "02_nature": {
      "number": 2,
      "name": "nature",
      "playlist": ["forest.mp4", "ocean.mp4"],
      "video_index": 1,
      "timestamp": 0.0
    }
  }
}
```

- Playlist is shuffled once per channel, then persisted
- Playlist only rebuilds when files are added/removed from the folder
- `timestamp` saves exact playback position for resume
- `number` and `name` are cached from the directory parse so the OSD doesn't need to re-parse on every switch

### IPC Communication

- **mpv IPC socket:** `/tmp/mpv.sock` — used to query position, send OSD overlays
- **Control pipe:** `/tmp/tv_control` — named pipe (FIFO) for receiving commands
  - Opened with `exec 3<> /tmp/tv_control` (read-write mode so reads don't block)
- **PID file:** `/tmp/tv.pid`

### Querying mpv State (for saving position on channel switch)

```python
# Get current timestamp
s.send(json.dumps({'command': ['get_property', 'time-pos']}).encode() + b'\n')

# Get current playlist index
s.send(json.dumps({'command': ['get_property', 'playlist-pos']}).encode() + b'\n')
```

### Control Inputs

`/tmp/tv_control` is the universal control bus. Anything that writes `next` / `prev` / `quit` into the pipe drives the main loop. Multiple input sources can be active simultaneously — they don't conflict.

`tv.sh` takes an `--input` flag selecting which **local** input reader it spawns as a child process:

| Flag value | Reader | Status |
|------------|--------|--------|
| `k` (default) | Local keyboard | Stage 3 |
| `c` | Local USB game controller | Future |

The local reader is its own process; it captures local input on the Pi and writes commands to the pipe. SSH-based control via `tv-remote.sh` writes to the same pipe and works regardless of `--input` value.

**Local keyboard reader (`--input k`)**

Spawned by `tv.sh` as a child process. Reads keypresses and translates to pipe writes. Exact keymap TBD (see Open Design Questions). Likely implemented in Python via `evdev` since the same library will read the USB controller in the `c` mode.

**SSH peer (`tv-remote.sh`)**

Minimal script that writes commands to the named pipe:

```bash
#!/usr/bin/env bash
echo "$1" > /tmp/tv_control
```

Usage via SSH from Mac:
```bash
ssh pi 'tv-remote.sh next'
ssh pi 'tv-remote.sh prev'
ssh pi 'tv-remote.sh quit'
```

### .bashrc Integration

Append to the end of `~/.bashrc`. On Pi OS, `~/.profile` sources `~/.bashrc` for login shells, so the TTY1 autologin shell runs it too.

```bash
export TV_DIR="$HOME/videos/channels"

# Aliases for control (when SSHed into a second terminal)
alias tv='~/bin/tv.sh'
alias tvn='~/bin/tv-remote.sh next'
alias tvp='~/bin/tv-remote.sh prev'
alias tvq='~/bin/tv-remote.sh quit'

# Auto-launch on TTY1 (the physical display)
[[ $(tty) == /dev/tty1 ]] && exec ~/bin/tv.sh
```

---

## Open Design Questions (still need answers)

1. When all videos in a channel have fully cycled through, reshuffle or replay in same order?
2. OSD banner duration — 3 seconds good? (validated in Stage 2)
3. Full ASS-styled OSD string (font/color/border) — confirm rendering on hardware (validated in Stage 2)
4. Should a remote button quit the TV (e.g. Exit/Back → `quit`), given an accidental press would stop playback? (Stage 3)
5. Should number buttons on the remote jump straight to a channel number? (Stage 3)
6. Does the reader read the IR remote under the existing `--input k`, or get its own value (e.g. `--input r`)? (Stage 3)

---

## Dependencies

- `mpv` (should already be installed)
- `python3` (should already be installed)
- `fonts-terminus` — `sudo apt install fonts-terminus`

---

## Reference Files in Project

- `docs/design/pi-panel-circuit.html` — GPIO wiring diagram for front panel connections (see `docs/hardware.md` for a pin correction)
- `docs/images/pi-case-gpio-labels.jpg` — photo of the Pi Zero W case with GPIO header labels
- `docs/images/front-panel-connectors.jpg` — photo of the PC front panel connectors
