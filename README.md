# Interdimensional Cable Box

A Raspberry Pi Zero W cyberdeck built into an old PC case that behaves like a TV. Channels are folders of videos; channel up/down cycles between them; playback position is saved per video so switching back resumes mid-stream. A retro OSD banner flashes the channel name on each switch.

## Hardware

- Raspberry Pi Zero W running Raspbian Trixie (KMS driver `vc4-kms-v3d`)
- 15" 1024x768 HDMI monitor mounted vertically (portrait)
- PC case front panel (POWER SW, RESET SW, POWER LED, HDD LED) wired to the Pi's GPIO per [docs/hardware.md](docs/hardware.md)

Project status, roadmap and next steps: [HANDOFF.md](HANDOFF.md). Spec: [docs/design/cyberdeck-tv-design.md](docs/design/cyberdeck-tv-design.md).
- The Pi sends an ordinary landscape picture; videos are saved already turned to suit the sideways monitor

## How it works

- Videos live under `~/videos/channels/<channel-name>/` and are downloaded with `yt-dlp` and cropped to the screen's portrait shape by `tools/cabletv.py`
- `mpv` plays each channel's folder as a looping playlist, with an IPC socket at `/tmp/mpv.sock`
- A single `tv.sh` daemon manages channel state, OSD overlays, and channel switches
- Control commands (`next`, `prev`, `quit`) are sent through a named pipe at `/tmp/tv_control`
- Per-channel playlist order, video index, and timestamp are persisted in `~/.tv_state.json`
- The OSD banner is rendered via mpv's `osd-overlay` IPC command using inline ASS (with `\frz90` to turn text to match the sideways monitor)

## Usage

**What works today (Stage 1):** `tv.sh` plays one channel folder on a loop. Pass the folder; without
one it plays `~/videos/channels/01_lofi`.

### On the Pi (keyboard and screen, TTY1)

```bash
~/bin/tv.sh ~/videos/channels/01_lofi
```

Ctrl-C stops it.

### Over SSH, from another computer

The picture still appears on the Pi's screen. `-t` is needed so that Ctrl-C reaches the Pi.

```bash
ssh -t ironhide@192.168.1.151 '~/bin/tv.sh ~/videos/channels/01_lofi'
```

### Planned (Stages 3 and 4, not built yet)

- On the Pi, `tv.sh` starts by itself on TTY1 via `~/.bashrc`; SSH logins never start it. Arrow keys
  change channel, and a USB controller is planned.
- Aliases on the Pi: `tv` (launch), `tvn` (channel up), `tvp` (channel down), `tvq` (quit).
- Over SSH: `ssh ironhide@192.168.1.151 '~/bin/tv-remote.sh next'` (or `prev`).

## Dependencies

- `mpv`
- `python3`
- `fonts-terminus` (`sudo apt install fonts-terminus`)

## Deploy

Scripts live in `bin/` and deploy to `~/bin/` on the Pi:

```bash
ssh ironhide@192.168.1.151 'mkdir -p ~/bin'
scp bin/tv.sh ironhide@192.168.1.151:~/bin/
ssh ironhide@192.168.1.151 'chmod +x ~/bin/tv.sh'
```

## Downloading and cropping videos

This happens on your own computer, never on the Pi. Set it up with
[docs/pi-setup.md §8](docs/pi-setup.md#8-dev-machines), then:

```bash
python tools/cabletv.py download "URL" --channel 01_lofi
python tools/cabletv.py crop "videos/channels/01_lofi/NAME.mp4"
```
