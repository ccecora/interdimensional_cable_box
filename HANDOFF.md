# Interdimensional Cable Box — Handoff

> Status as of 2026-12-17. Compiled from the repo (last commit: "Add Stage 1: minimal
> channel playlist loop") plus five claude.ai conversations in the "Interdimensional Cable
> Box" project: initial Pi setup, power button, audio output, channel-surfing design, video
> quality.

## 1. What this project is

An old PC case turned into a retro "cable box" cyberdeck. A **Raspberry Pi Zero W**
inside the case drives a **portrait-mounted monitor over HDMI** and plays locally stored
YouTube videos with **mpv**. Videos are grouped into **channels** (folders named
`NN_name`), and the box behaves like a TV: it boots straight into channel 0, arrow keys
(later a USB controller) switch channels mid-video, each channel resumes where it left off,
and a retro lime-green `CH 1: lofi` banner flashes on every channel entry. The PC case's
front panel (power switch, reset switch, power LED, HDD LED) is wired to the Pi's GPIO.

Project tagline: *"Transforming my old PC into an Inter-dimensional, Algorithm
Transcending Cable Box 🛸"*

**The design doc is the spec.** [docs/design/cyberdeck-tv-design.md](docs/design/cyberdeck-tv-design.md)
is a verbatim copy of `.context/cyberdeck-tv-design.md`, which is **gitignored** and so was
never versioned. It defines the stages, success criteria, channel parsing rules, state
format and keymap. This handoff adds what the design doc doesn't cover: the Pi's setup,
hardware, history, and problems found while reviewing it.

## 2. Repo layout today

```
bin/tv.sh          Stage 1: exec mpv --panscan=1 --video-rotate=270 --loop-playlist on one channel folder
README.md          Project overview, control aliases, deploy (scp bin/tv.sh pi:~/bin/)
.gitignore         Python template + .context/, .claude/, videos/
.context/          (ignored) cyberdeck-tv-design.md
.claude/           (ignored) settings.local.json
videos/channels/   (ignored) 0_short_clips/ (3 short mp4s), 6_sets_in_japanese_locations/ (1 mix)
```

This handoff adds `HANDOFF.md`, `CLAUDE.md` and `docs/`. The yt-download skill is copied to
`docs/skills/` because `.claude/` is ignored; the working copy is installed at
`~/.claude/skills/yt-download/` on the Mac.

## 3. Open conflicts to settle with the user

| # | Conflict | Evidence | How to settle |
|---|---|---|---|
| 1 | **Pi login shell** | Design doc and README assume zsh (`.zshrc`). Errors on the Pi read `-bash: /usr/bin/yt-dlp: …`, so the login shell is probably **bash** | `echo $SHELL` on the Pi. Use bash rc files or install zsh on purpose before Stage 4 |
| 2 | **Where the screen rotation lives** | Design doc and README: `video=HDMI-A-1:rotate=90` in `/boot/config.txt`. But `video=` is a kernel command-line option (only works in `/boot/firmware/cmdline.txt`), and on Trixie the boot files are under `/boot/firmware/`. A first attempt in `config.txt` did nothing; OSD testing later proved a KMS rotation **is** active | `cat /proc/cmdline`; then correct the README and design doc |
| 3 | **Display resolution** | Project notes, README, design doc: 1024x728. User in setup chat: 1080x728. OSD positioning was tuned against 728x1024 | `cat /sys/class/drm/card*-HDMI-A-1/modes` (1024x768 is a common panel mode; "728" may be a typo) |
| 4 | **yt-download skill writes to the wrong place** | Skill saves to `videos/NN_name/`; the repo and design use `videos/channels/NN_name/`. On the Pi it copies to `~/videos/NN_name/` instead of `~/videos/channels/` | Update the skill's paths |
| 5 | **Download quality** | Skill uses `-f "best[height<=720]"`, later found to pick YouTube's low-quality pre-muxed streams | Test the fix in [§6](#6-next-steps) and update the skill |
| 6 | **SSH target** | README uses `ssh pi` (presumably a `~/.ssh/config` alias); the skill hard-codes `ironhide@192.168.1.151` | Confirm the alias exists on each dev machine; pick one form |
| 7 | **Two copies of the design doc** | `.context/` (ignored) and `docs/design/` (this commit) | Ask the user which to keep editing; suggest `docs/design/` and deleting `.context/` |

Resolved by the repo's design doc (no longer open): the folder is `~/videos/channels/`;
channels are `NN_name` parsed with `^(\d+)_(.+)$`, sorted by number, shown as
`CH <int>: <name with spaces>`; state is keyed by directory name; boot always starts on
channel index 0.

## 4. Roadmap

Stages 1–4 come from the design doc (each must pass its success criteria on hardware before
the next; "we don't rewrite, we extend" `tv.sh`). Stages 5–6 and the content track are
collected from the other conversations; their order is a proposal.

| Stage | Scope | Status |
|---|---|---|
| 0. Base system | Pi OS Lite, SSH, rotated display, mpv, HDMI audio | **Done** (audio config unconfirmed) |
| 1. Channel playlist loop | `tv.sh` plays one channel folder with `--loop-playlist` | **Done**, committed |
| — Todo before Stage 2 | Placeholder `videos/channels/01_lofi/` etc. with `.gitkeep`; README usage for TTY1 vs SSH | **Not done** |
| 2. Channel overlay | IPC socket + reusable overlay function; styled ASS string validated on hardware | Not started |
| 3. Switching with resume | Control FIFO, `tv-remote.sh`, local keyboard reader (`--input k`, evdev), state file, pause | Not started |
| 4. Auto-launch on boot | TTY1 autolaunch, SSH sessions untouched, control aliases | Not started |
| 5. Front panel | Power switch → graceful shutdown/wake, reset, power LED, HDD LED | Wiring designed; no software; physical wiring state unknown |
| 6. USB controller | `--input c` reader | Future (design doc) |
| Content track | yt-download skill: quality fix, path fix | Skill works; fixes pending |

## 5. What's done

- **Pi:** Raspberry Pi OS Lite 32-bit, Debian 13 Trixie, headless, SSH as
  `ironhide@192.168.1.151` (hostname `Ironhide`). Details: [docs/pi-setup.md](docs/pi-setup.md).
- **Playback:** mpv with `panscan=1` and `video-rotate=270` (in `~/.config/mpv/mpv.conf`
  and in `tv.sh`); KMS rotation `rotate=90` active.
- **yt-dlp:** current version from pip in `/usr/local/bin` (the apt one was too old).
- **Stage 1** committed (`bin/tv.sh`).
- **OSD research:** a working recipe for readable text on the rotated screen
  (`osd-overlay`, `\an3\frz90\pos(30,30)`). The plain version is confirmed; the styled
  version is not.
- **Front panel wiring design:** [docs/design/pi-panel-circuit.html](docs/design/pi-panel-circuit.html)
  plus a pin table and **one pin correction** in [docs/hardware.md](docs/hardware.md).
- **yt-download skill:** interactive download → channel folder → optional copy to Pi →
  validation. Copy at [docs/skills/yt-download/SKILL.md](docs/skills/yt-download/SKILL.md).

Not done or unconfirmed: Stages 2–6, power-button software, LED control, console autologin,
whether the front panel is physically wired, whether the HDMI audio steps were applied,
whether `bin/tv.sh` in the repo matches `~/bin/tv.sh` on the Pi.

## 6. Next steps

1. **Capture the Pi's real state** with the command in
   [docs/pi-setup.md §9](docs/pi-setup.md#9-capture-the-real-state-of-the-pi), commit the
   output, and settle conflicts 1–3 and 6 in §3.

2. **Finish "Todo before Stage 2".** For the placeholder folders: `.gitignore` has
   `videos/`, and Git can't re-include files inside an ignored directory. Change it to
   something like:
   ```gitignore
   videos/**
   !videos/channels/
   !videos/channels/*/
   !videos/channels/*/.gitkeep
   ```
   and check with `git status --ignored`.

3. **Fix download quality and paths in the skill** (content track, can run in parallel).
   Proposed format string from the video-quality chat, **untested**:
   ```bash
   yt-dlp -f "bestvideo[height<=720][vcodec^=avc1]+bestaudio[ext=m4a]/bestvideo[height<=720][ext=mp4]+bestaudio/best[height<=720]" \
     --merge-output-format mp4 -o "videos/channels/CHANNEL/TITLE.mp4" "URL"
   ```
   `vcodec^=avc1` pins H.264, the only codec the Zero W decodes comfortably; merging needs
   ffmpeg on the downloading machine. Done when `ffprobe` shows `h264` at height ≤720, it
   looks better on the panel, and it plays smoothly on the Pi. Update the installed skill
   (`~/.claude/skills/yt-download/`) and the copy in `docs/skills/`.

4. **Stage 2** per the design doc. Install `fonts-terminus` first. Wait for
   `/tmp/mpv.sock` to exist before sending the overlay. Keep the no-extra-dependencies rule
   (bash + inline `python3`; no `socat`/`jq`). Answer open questions 2–3 here.

5. **Stage 3** per the design doc. Problems found while reviewing the design:
   - **Hand mpv the persisted playlist, not the folder.** Stage 1 passes the folder, so mpv
     plays alphabetically; the design also persists a shuffled playlist and resumes by
     `video_index`. Those only line up if mpv gets the files in saved order (argument list
     or a temporary `.m3u`).
   - **`--start` probably applies to every playlist entry.** mpv re-applies global options
     per file, so `--start=142.5` would make each later video start at 142.5 s. Verify, then
     scope it to the first file (mpv's `--{ … --}` per-file grouping) or seek over IPC after
     the first file loads.
   - Save `playlist-pos` and `time-pos` **before** stopping mpv.
   - Only `osd-overlay` renders rotated text; `show-text` and `--osd-msg1` don't.
   - Ask open question 1 (reshuffle vs same order after a full cycle).

6. **Stage 4** per the design doc. Also needed and not in it: console autologin
   (`sudo raspi-config` → System Options → Boot / Auto Login → Console Autologin), and the
   rc file of whichever shell §3 #1 turns up.

7. **Stage 5, front panel.** The user wants any power-button press to do a graceful
   shutdown (GPIO3 also wakes a halted Pi). A designed Python script + systemd service
   exists, but `dtoverlay=gpio-shutdown` does the same with no code; propose it. Fix the
   HDD LED ground pin before wiring. See [docs/hardware.md](docs/hardware.md).

## 7. Constraints behind every decision

- **Pi Zero W:** single-core ARMv6, 512 MB RAM, 32-bit OS. H.264 is the only codec with
  practical hardware decoding; browser video is hopeless. Stream ≤480p; local files ≤720p.
- **The KMS driver (`vc4-kms-v3d`) stays** for hardware-accelerated video. That rules out
  `display_rotate` and forces the OSD workaround.
- **Portrait panel + KMS rotation:** mpv renders in unrotated space, so anything mpv draws
  must be counter-rotated by hand.
- **Headless appliance:** no desktop; SSH, a tty, and mpv on DRM.
- **One micro-USB OTG data port:** keyboard/controller plus a USB drive needs an OTG hub.

## 8. Document index

| File | Contents |
|---|---|
| `HANDOFF.md` | This file |
| [CLAUDE.md](CLAUDE.md) | Short pointer so Claude Code loads this context |
| [docs/design/cyberdeck-tv-design.md](docs/design/cyberdeck-tv-design.md) | **The spec**: stages, success criteria, parsing, state, keymap. Verbatim copy of `.context/` |
| [docs/design/pi-panel-circuit.html](docs/design/pi-panel-circuit.html) | Front panel wiring diagram, verbatim (open in a browser) |
| [docs/hardware.md](docs/hardware.md) | Parts, GPIO pin table, a pin correction, risks, power-button design |
| [docs/pi-setup.md](docs/pi-setup.md) | Everything configured on the Pi that isn't in the repo; dev machines; state capture |
| [docs/decisions-and-fixes.md](docs/decisions-and-fixes.md) | Decisions with reasons; problems hit and how they were fixed |
| [docs/skills/yt-download/SKILL.md](docs/skills/yt-download/SKILL.md) | The yt-download skill as last edited |
