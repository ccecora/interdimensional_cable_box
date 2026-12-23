# Interdimensional Cable Box — Handoff

> **Last updated 2026-12-23.** First compiled from the repo plus five claude.ai
> conversations in the "Interdimensional Cable Box" project (initial Pi setup, power button,
> audio output, channel-surfing design, video quality); changes since are in
> [§9 Progress log](#9-progress-log).
>
> **Keep this file current.** Every change to the project updates the status here (§3–§6)
> and adds an entry at the top of §9, in the same commit as the work.
>
> **Start with Blocker 3** (see [Blockers](#blockers)): the Pi restarts by itself during
> playback. Blocker 2 (dev tooling not fully cross-platform) is also open. Pi access was restored on 2026-12-22.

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
is the canonical copy. It started as `.context/cyberdeck-tv-design.md`, which is gitignored
and exists only on the original Mac; edit the one in `docs/design/`. It defines the stages,
success criteria, channel parsing rules, state format and keymap. This handoff adds what the
design doc doesn't cover: the Pi's setup, hardware, history, and problems found while
reviewing it.

## 2. Repo layout today

```
tools/cabletv.py   Dev-machine tool: doctor, download, validate, crop
tools/crop.html    The crop picker page that `crop` opens in the browser
tests/             Tests for the dev tools. Run: python -m unittest discover tests
requirements.txt   yt-dlp, installed into .venv/ (ignored)
bin/tv.sh          Stage 1: exec mpv --loop-playlist on one channel folder of prepared videos
README.md          Project overview, control aliases, deploy (scp bin/tv.sh pi:~/bin/)
HANDOFF.md         This file
CLAUDE.md          Pointer and rules for Claude Code
docs/              Spec, hardware, Pi setup, decisions, photos, skill copy (see §8)
.gitignore         Python template + .context/, .claude/, videos/
.context/          (ignored, original Mac only) old copy of the design doc
.claude/           (ignored) local Claude Code settings
videos/channels/   Channel folders. Only .gitkeep placeholders are in Git (01_lofi, 02_toonami, 03_ddr)
videos/originals/  (ignored) uncropped originals, on the computer that cropped them
```

**On a new computer:** follow [docs/pi-setup.md §8](docs/pi-setup.md#8-dev-machines)
(tools, SSH, installing the skill, getting videos). Videos are not in Git. The checklist
covers macOS, Windows and Linux. The yt-download
skill's reference copy is in `docs/skills/` because `.claude/` is ignored; Claude Code uses
the installed copy at `~/.claude/skills/yt-download/` on each computer, and claude.ai has
its own copy.

## Blockers

### Blocker 1: Pi access (RESOLVED 2026-12-22)

SSH key login and `sudo` both work again, and nothing was reflashed. Access notes are kept
outside Git, on the original MacBook. Never put passwords or access details in this repo.

**If the card ever has to be reflashed:** this wipes the card. Anything only on the Pi is lost: its videos
(a Mac or Windows PC can't read the Pi's ext4 root partition without extra tools; the four
videos in `docs/channels.md` also exist on the original MacBook) and all hand
configuration. `bin/tv.sh` is in the repo and the configuration is documented in
`docs/pi-setup.md`.
- In Imager, set hostname `Ironhide`, user `ironhide`, Wi-Fi, and SSH with **public-key
  authentication** (paste the dev machine's public key) so a password is never needed.
  Store the password in a password manager anyway.
- Afterwards, clear the old host key on each dev machine: `ssh-keygen -R 192.168.1.151`.
  Check the IP didn't change.
- Redo the setup in this order, recording the real values as you go:
  1. No boot rotation needed (§3 conflict 1). Keep `dtoverlay=vc4-kms-v3d` in `config.txt`.
  2. `sudo apt update && sudo apt full-upgrade`
  3. `sudo apt install mpv ffmpeg python3-pip fonts-terminus`
  4. yt-dlp from pip, not apt: `sudo pip3 install yt-dlp --break-system-packages`
  5. No `mpv.conf` needed; `tv.sh` sets every option
  6. Check HDMI audio with `aplay -l` (see `docs/pi-setup.md` §5)
  7. `mkdir -p ~/bin ~/videos/channels`; copy `bin/tv.sh` and the channel folders over
     with `scp`
  8. Run the state capture in `docs/pi-setup.md` §9 and commit its output
- Suggestion: capture these steps as a script in the repo (e.g. `bin/pi-bootstrap.sh`)
  so a future reset is one command.

### Blocker 2: the dev tooling has only run on the original MacBook (as of 2026-12-22)

The project has never run on the computer now used for development. The dev-machine side
assumes macOS: `brew install` in the skill and in `docs/pi-setup.md` §8, bash/zsh command
syntax, POSIX paths, and an `ssh pi` alias. The Pi side stays as it is (Linux, bash); this
is only about the computer that downloads, crops, validates and copies videos. See §6 step
0b.

### Blocker 3: the Pi restarts by itself during playback (OPEN, 2026-12-22)

Four times in one night: once between about 22:16 and 22:22, after the user had been playing test
clips in the new mode, and once at about 22:35, 8.5 minutes into a test of the new `tv.sh` on the
converted tofu store video. The third was at about 23:24, 21 minutes into a `soak.py` run on the
24 fps Bonsai video (started 23:02). The fourth was at about 00:56 on 2026-12-23, about 83 minutes
into a run looping only that video (started 23:33).

- **Third restart, evidence:** 24 frames/s, 45.5 °C, 239 MB available and no throttling at the last
  sample (23:24:12); the new kernel started at 23:24:34. No kernel message reached the computer
  streaming `dmesg -w`. The last soak lines never reached the SD card, so it was not a clean
  reboot. `get_rsts` was `20` again. This fits a kernel lockup or panic followed by the hardware
  watchdog (about 16 s at most on this chip), but that is an inference: no error was captured.
- **Fourth restart, evidence:** last sample 00:56:30, healthy (24 frames/s, 45.5 °C, 233 MB
  available, no throttling); new kernel at 00:56:54. `get_rsts` `20`. `ramoops` was on and saved a
  console log (`/var/lib/systemd/pstore/console-ramoops-0`, root only; copy in
  `~/quality-test/crash-console.log`) but no panic record (`dmesg-ramoops-*`). That points to a silent lockup rather than a kernel panic.
- **Not a video memory leak:** free CMA rises and falls (0 to 56 MB). It sat at 0–2 MB for long
  stretches without trouble, and was 2 MB at the fourth restart.
- **Probably not power:** after the second restart `vcgencmd get_rsts` gave `20`, which reads as a
  watchdog reset rather than a power-on (a normal reboot can look the same). No low-voltage flags;
  the adapter is rated 3 A.
- **Not heat, memory or lag:** 50 °C, 240 MB available and all 24 frames/s on screen up to the end.
- **Main suspect, unproven:** the new playback mode (`--hwdec=v4l2m2m` with the `--drm-` plane
  options). The old mode (`--hwdec=v4l2m2m-copy --video-rotate=270`, commit `0a99660`) was never
  tested for more than a few minutes.

Next:
1. Run the new mode with `tools/pi/playback_logger.py` (copy it to the Pi; usage is at its top) until it
   fails. It replaces `soak.py` for this: it logs the kernel, the graphics firmware (which decodes
   the video) and mpv, plus a line a second with playback position, dropped frames, firmware and
   SD card response times, interrupts, power, temperature and memory. As root it also puts a
   heartbeat in the kernel log each second, which `ramoops` keeps through a reset. Tried for 32 s
   in each mode without root on 2026-12-23; the heartbeat and firmware log are untested.
   `--brightness 10` dims the picture in the display hardware for overnight runs (tested: no
   dropped frames; the user confirmed the picture dims).
2. Run the old mode equally long (`playback_logger.py … old …`). At 1024x768 it drops about 1 frame a
   second and mpv uses about 95% CPU (new mode: 0 dropped, about 42%).
3. The recorder's file was read on 2026-12-23: only boot messages, ending 30 s after boot, so it
   says nothing about the freeze. See the console filter (`/proc/sys/kernel/printk`): messages
   above its level (3 on this Pi) never reach it. `playback_logger.py` raises the level
   while it runs. Recorder setting: `dtoverlay=ramoops,console-size=32768`, added to `config.txt` 2026-12-22 with the user's OK; backup `/boot/firmware/config.txt.bak-ramoops`.
   The journal now survives restarts too, but ended without an error.
4. If the new mode is the cause: try a kernel/mpv update, a smaller size, or a Pi Zero 2 W.
5. Then the 24 vs 30 fps comparison the user asked for (Bonsai video only). The 30 fps copy is in
   `videos/benchmarks/30fps/` on the Windows PC, not yet on the Pi; one frame in five is a repeat.

Don't start Stage 2 until this is resolved: runs have lasted 8.5, 21 and 83 minutes before a
restart, so passing 30 minutes once doesn't show it is fixed.

## 3. Open conflicts to settle with the user

| # | Conflict | Evidence | How to settle |
|---|---|---|---|
| 1 | **Where the screen rotation lives** | Older notes said KMS rotation, via `video=` in `config.txt` | **Settled 2026-12-22:** the Pi doesn't rotate anything. `video=` in `config.txt` has no effect. Videos are saved already turned by `tools/cabletv.py crop`; README, design doc and Pi setup corrected |
| 2 | **Display resolution** | Older notes said 1024x728 or 1080x728 | **Settled 2026-12-22:** 1024x768. The user identified the panel (VSDISPLAY 15" G150XGE-1000; see `docs/hardware.md`), and the Pi drives it in that mode. README, design doc and skill corrected |
| 3 | **Download quality** | Old setting picked 360p | **Fixed 2026-12-22:** up to 1080p H.264, saved as 1024x768. Smooth on the TV at 30 fps |
| 4 | **SSH target** | README uses `ssh pi` (presumably a `~/.ssh/config` alias); the skill hard-codes `ironhide@192.168.1.151` | Prefer `ironhide@192.168.1.151`, or one configurable host (part of §6 step 0b) |

Resolved by the repo's design doc (no longer open): the folder is `~/videos/channels/`;
channels are `NN_name` parsed with `^(\d+)_(.+)$`, sorted by number, shown as
`CH <int>: <name with spaces>`; state is keyed by directory name; boot always starts on
channel index 0. The Pi's login shell is **bash** (confirmed by the user), so Stage 4 uses
`~/.bashrc`; the design doc and README were corrected from `.zshrc`. The yt-download skill
now uses `videos/channels/NN_name/` locally and `~/videos/channels/NN_name/` on the Pi.
`docs/design/` is the canonical design doc (`.context/` doesn't travel between computers).

## 4. Roadmap

Stages 1–4 come from the design doc (each must pass its success criteria on hardware before
the next; "we don't rewrite, we extend" `tv.sh`). Stages 5–6, the dev environment and the
content track are collected from the other conversations; their order is a proposal.

| Stage | Scope | Status |
|---|---|---|
| 0. Base system | Pi OS Lite, SSH, rotated display, mpv, HDMI audio | Access restored 2026-12-22 (SSH key and `sudo`). `mpv.conf` and `asound.conf` don't exist on the Pi; mpv opens the HDMI audio device, but nobody has confirmed hearing it |
| Dev environment | Download/crop/validate tooling that runs on Mac, Windows and Linux | **In progress**: `doctor`, `download`, `validate` and `crop` work on the Windows PC; `push` and `log` not built; not yet run on macOS or Linux (Blocker 2) |
| 1. Channel playlist loop | `tv.sh` plays one channel folder with `--loop-playlist` | Full-detail picture confirmed by the user 2026-12-22, but **the Pi restarts during playback (Blocker 3)**. Sound untested: needs a speaker (§6 step 1b) |
| — Todo before Stage 2 | Placeholder `videos/channels/01_lofi/` etc. with `.gitkeep`; README usage for TTY1 vs SSH | **Done** 2026-12-22 |
| 2. Channel overlay | IPC socket + reusable overlay function; styled ASS string validated on hardware | Not started |
| 3. Switching with resume | Control FIFO, `tv-remote.sh`, local keyboard reader (`--input k`, evdev), state file, pause | Not started |
| 4. Auto-launch on boot | TTY1 autolaunch, SSH sessions untouched, control aliases | Not started |
| 5. Front panel | Power switch → graceful shutdown/wake, reset, power LED, HDD LED | Wiring designed; no software; physical wiring state unknown |
| 6. USB controller | `--input c` reader | Future (design doc) |
| Content track | yt-download skill | Works on the original MacBook; paths fixed; quality fixed (playback on the Pi unchecked); crop-to-portrait with manual centering built, not yet tried on a real video or the TV; installed copies need syncing |

## 5. What's done

- **Pi:** Raspberry Pi OS Lite 32-bit, Debian 13 Trixie, headless, SSH as
  `ironhide@192.168.1.151` (hostname `Ironhide`). Details: [docs/pi-setup.md](docs/pi-setup.md).
  SSH key login works from the MacBook and the Windows PC, and `sudo` works with a new password (2026-12-22).
- **Pi state captured** 2026-12-22: [docs/pi-state.txt](docs/pi-state.txt).
- **Playback:** `tv.sh` shows prepared videos directly from the hardware decoder; options and
  measurements in [docs/pi-setup.md](docs/pi-setup.md) §4.
- **yt-dlp:** current version from pip in `/usr/local/bin` on the Pi (the apt one was too old).
- **Stage 1** committed (`bin/tv.sh`).
- **OSD research:** a working recipe for readable text on the rotated screen
  (`osd-overlay`, `\an3\frz90\pos(30,30)`). The plain version is confirmed; the styled
  version is not.
- **Front panel wiring design:** [docs/design/pi-panel-circuit.html](docs/design/pi-panel-circuit.html)
  plus a pin table and **one pin correction** in [docs/hardware.md](docs/hardware.md).
- **yt-download skill:** interactive download → channel folder → optional copy to Pi →
  validation. Copy at [docs/skills/yt-download/SKILL.md](docs/skills/yt-download/SKILL.md).
  Uses `videos/channels/NN_name/` and rejects folder names that `tv.sh` would skip.
- **Channel tracking:** [docs/channels.md](docs/channels.md) lists every channel (planned or
  not, in one table) and downloaded video with its source, since `videos/` isn't in Git. The skill updates it.
- **Handoff docs** committed; Pi shell corrected to bash across the design doc, README and
  docs.

Not done or unconfirmed: Stages 2–6, power-button software, LED control, console autologin,
whether the front panel is physically wired, and whether the dev
tooling works on any computer other than the original MacBook. Known not done: `/etc/asound.conf`
was never created.

## 6. Next steps

0. **Regain access to the Pi.** **Done 2026-12-22**; see Blocker 1.

0b. **Make the dev environment work on any computer (Mac, Windows or Linux).** Added
   2026-12-22; can run in parallel with step 0. Start by checking what this computer is (OS,
   shell) and which of yt-dlp, ffmpeg/ffprobe, mpv, git and ssh/scp it has. Record it in
   `docs/pi-setup.md` §8 under "Machines used so far". **Done 2026-12-22** for the Windows
   PC `jazz`: it lacks yt-dlp, ffmpeg/ffprobe and mpv.

   **Approved and started 2026-12-22:** the Python CLI below, `tools/cabletv.py`, with yt-dlp
   from pip in `.venv` and ffmpeg from the OS package manager (validation needs `ffprobe`, which
   `imageio-ffmpeg` doesn't include). `doctor`, `download` and `validate` are built and tested on
   the Windows PC, and so is `crop` (step 4). Remaining: `push` (copy to the Pi, host set in one place), `log` (write the
   `docs/channels.md` row that `download` prints today), and a run on the MacBook.

   Then propose an approach to the user before building it. Options to weigh:
   - **Python tooling in the repo.** yt-dlp is itself Python, so a small Python CLI (e.g.
     `tools/cabletv.py`: download, crop preview, crop, validate, copy to Pi, update
     `docs/channels.md`) with a `requirements.txt` or `pyproject.toml` runs the same way
     everywhere. The skill would call it instead of carrying bash snippets. ffmpeg could come
     from a Python package that bundles it (e.g. `imageio-ffmpeg`) or from the OS.
   - **Per-OS setup instructions or scripts:** brew (macOS), winget or scoop (Windows), apt
     (Linux), plus one "doctor" command that checks every tool is installed.
   - **WSL on Windows:** keeps bash, but adds a dependency and makes mpv crop previews
     awkward.
   - **A dev container or Docker:** reproducible, but the crop preview needs a local video
     window, so it doesn't suit this project well.

   Whatever is chosen:
   - Add a `.gitattributes` with `*.sh text eol=lf` so Windows checkouts don't break scripts
     that run on the Pi. **Done 2026-12-22.**
   - Don't depend on an `ssh pi` alias; use `ironhide@192.168.1.151`, or a configurable host
     in one place (settles §3 conflict 4). Windows 10+ has OpenSSH (`ssh`, `scp`) built in.
   - Update the yt-download skill (`docs/skills/` and the installed copies) and the
     `docs/pi-setup.md` §8 checklist to match.
   - Test the full flow on this computer: download → crop → validate → copy to the Pi (the
     last part once Pi access is back).

1. **Capture the Pi's real state** with the command in
   [docs/pi-setup.md §9](docs/pi-setup.md#9-capture-the-real-state-of-the-pi). **Captured
   2026-12-22** in `docs/pi-state.txt`. Left: settle conflicts 1, 2 and 4 in §3 with the user.

1b. **Test audio (action item for the user).** Added 2026-12-22; waiting for a compatible
   speaker for the monitor's 3.5 mm jack. mpv already opens the HDMI audio device without
   errors. Then play a channel with `tv.sh` and check that it's audible, stays in sync, and the
   volume is usable. If it's silent, see `docs/pi-setup.md` §5.

2. **Finish "Todo before Stage 2".** **Done 2026-12-22.** The placeholders are `01_lofi`,
   `02_toonami` and `03_ddr`, following `docs/channels.md`; the design doc's original
   `02_nature` and `03_synthwave` clashed with that lineup. Stage 3's channel scan should skip
   folders without videos.

3. **Sync the installed skill copies** (pending since 2026-12-17). The repo copy has the
   `videos/channels/` paths and the Step 8 `docs/channels.md` update; the others don't yet:
   - claude.ai: save the yt-download update proposed in chat.
   - Claude Code on each computer: copy `docs/skills/yt-download/SKILL.md` to
     `~/.claude/skills/yt-download/SKILL.md`.

   The repo copy changed again on 2026-12-22 to use `tools/cabletv.py`, and again that day for the
   single Lineup table in `docs/channels.md`.

   **Download quality: fixed 2026-12-22.** The format string is in `tools/cabletv.py`. It
   accepts H.264 (`vcodec^=avc1`) only; the earlier proposal's fallbacks were dropped because
   they could pick a codec the Zero W can't decode. Left to check: it looks better on the panel
   and plays smoothly on the Pi.

4. **Crop each video to the portrait frame, placed by hand.** **Built 2026-12-22** as
   `tools/cabletv.py crop FILE`. Without it, mpv's `panscan=1` cuts the sides off around the
   centre, so the important part of the picture can end up off-screen.

   It opens a local browser page with the video and a draggable frame, crops with ffmpeg
   (H.264), checks the result, and only then moves the original to
   `videos/originals/NN_name/`. One position per video. Running it again re-crops from the
   original. Always crop on a computer, never on the Pi.

   The size is `source_height × panel_width ÷ panel_height`: 810x1080 from
   1920x1080, scaled to 768x1024 and saved turned as **1024x768**.

   Left: use the picker on a real 1080p video. If one position per video proves too limiting, consider several per video.

5. **Stage 2** per the design doc. Install `fonts-terminus` first. Wait for
   `/tmp/mpv.sock` to exist before sending the overlay. Keep the no-extra-dependencies rule
   (bash + inline `python3`; no `socat`/`jq`). Answer the design doc's open questions 2–3 here.

6. **Stage 3** per the design doc. Problems found while reviewing the design:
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

7. **Stage 4** per the design doc. Also needed and not in it: console autologin
   (`sudo raspi-config` → System Options → Boot / Auto Login → Console Autologin), and the
   autolaunch line and aliases at the end of `~/.bashrc` (Pi OS's `~/.profile` sources it
   for login shells).

8. **Stage 5, front panel.** The user wants any power-button press to do a graceful
   shutdown (GPIO3 also wakes a halted Pi). A designed Python script + systemd service
   exists, but `dtoverlay=gpio-shutdown` does the same with no code; propose it. Fix the
   HDD LED ground pin before wiring. See [docs/hardware.md](docs/hardware.md).

## 7. Constraints behind every decision

- **Pi Zero W:** single-core ARMv6, 512 MB RAM, 32-bit OS. H.264 is the only codec with
  practical hardware decoding; browser video is hopeless. Local files: 1024x768 at ≤30 fps, prepared by `tools/cabletv.py crop`.
- **The KMS driver (`vc4-kms-v3d`) stays** for hardware-accelerated video. That rules out
  `display_rotate` and forces the OSD workaround.
- **Landscape panel mounted on its side:** mpv draws for a landscape screen, so anything mpv draws
  must be counter-rotated by hand.
- **Headless appliance:** no desktop; SSH, a tty, and mpv on DRM.
- **One micro-USB OTG data port:** keyboard/controller plus a USB drive needs an OTG hub.
- **Dev computers vary:** the download/crop/validate side must work on Mac, Windows and
  Linux (Blocker 2). The Pi side stays bash.
- **Secrets never go in the repo:** not the Pi's password, not Wi-Fi credentials.

## 8. Document index

| File | Contents |
|---|---|
| `HANDOFF.md` | This file |
| [CLAUDE.md](CLAUDE.md) | Short pointer so Claude Code loads this context |
| [docs/design/cyberdeck-tv-design.md](docs/design/cyberdeck-tv-design.md) | **The spec**: stages, success criteria, parsing, state, keymap |
| [docs/design/pi-panel-circuit.html](docs/design/pi-panel-circuit.html) | Front panel wiring diagram, verbatim (open in a browser) |
| [docs/hardware.md](docs/hardware.md) | Parts, GPIO pin table, a pin correction, risks, power-button design |
| [docs/pi-setup.md](docs/pi-setup.md) | Everything configured on the Pi that isn't in the repo; dev machines; state capture |
| [docs/pi-state.txt](docs/pi-state.txt) | What was really on the Pi on 2026-12-22 |
| [docs/decisions-and-fixes.md](docs/decisions-and-fixes.md) | Decisions with reasons; problems hit and how they were fixed |
| [docs/skills/yt-download/SKILL.md](docs/skills/yt-download/SKILL.md) | The yt-download skill as last edited |
| [docs/channels.md](docs/channels.md) | Channel lineup (all 14 channels), and every downloaded video with its source URL |
| [docs/images/](docs/images/) | Photos: Pi case GPIO labels; PC front panel connectors |

## 9. Progress log

Newest first. One entry per change: date, commit, what changed, what it leaves open. Update
§3–§6 in the same commit. An entry can't contain its own commit's hash, so new entries name the
commit by its subject line (`git log --grep` finds it); older entries use hashes.

| Date | Commit | Change | Still open |
|---|---|---|---|
| 2026-12-23 | "Add brightness option to playback logger" | `playback_logger.py --brightness PERCENT` | Overnight run in the new mode |
| 2026-12-23 | "Add playback logger and record soak test results" | Turned on the `ramoops` crash recorder on the Pi. Fourth restart, after 83 minutes: console log saved, no panic record. 24 fps playback uses about 42% CPU | Run `tools/pi/playback_logger.py` (new: logs kernel, firmware, mpv and health) until the next failure; same test in the old mode; 24 vs 30 fps run |
| 2026-12-22 | "List all channels in one table…" | `docs/channels.md`: merged Lineup and Ideas into one table of all 14 channels (0 and 5 were missing from the long list). Checked against `videos/` on the Windows PC and the Pi: files match. Updated the yt-download skill to suit. Added the **internet** type for channels 0 and 9, so every channel now has a type | Confirm the themes of 0 and 5 |
| 2026-12-22 | "Record soak test results…" | Two soak tests of the new playback mode: 15 minutes clean, then a restart after 21 minutes with no error captured (Blocker 3). Made a 30 fps copy of the Bonsai video for a benchmark. Bonsai video is in its channel folder on the Pi | Crash capture with `ramoops`; same test in the old mode; 24 vs 30 fps run |
| 2026-12-22 | "Move tests into tests/…" | Moved `tools/test_cabletv.py` to `tests/`; the test command is now `python -m unittest discover tests` | — |
| 2026-12-22 | "Play full-detail videos on the Pi…" | Download up to 1080p; `crop` saves 1024x768 files already turned, ≤30 fps; `tv.sh` shows them directly (45% CPU, was 88% at half the detail). Settled §3 conflict 1. Converted the tofu store video; downloaded and cropped a 1080p Bonsai workshop mix. **The Pi restarted twice: Blocker 3.** A test banner drew at 51% CPU | Replace the tofu store video with a 1080p download (needs its URL); longer playback test; mpv takes about 10 s to start, so Stage 3 should keep it running and load channels over IPC |
| 2026-12-22 | "Add audio test action item…" | User confirmed `tv.sh` plays on the TV; the 360p source looks grainy. Added the audio test (§6 step 1b) | Get a speaker; measure the highest quality the Pi can play (768x1024 fills the panel) |
| 2026-12-22 | "Add crop picker and channel placeholders…" | `tools/cabletv.py crop`: browser page to place the portrait crop, one position per video, originals kept in `videos/originals/`. Finished the to-do list before Stage 2: placeholder channel folders in Git, README usage for TTY1 and SSH | Crop a real video and play it on the Pi; `push`, `log` |
| 2026-12-22 | "Add crop picker and channel placeholders…" | Key login from the Windows PC. Renamed the channel 5 folder on the Pi, deployed `tv.sh`, and measured playback: software decoding couldn't keep up even at 360p, so `tv.sh` now uses hardware decoding (figures in `docs/pi-setup.md` §4). Settled the screen resolution as 1024x768 (§3 conflict 2) | Confirm picture, orientation and sound by eye (§3 conflict 1) |
| 2026-12-22 | "Restore SSH access to the Pi and capture its state…" | Restored SSH key login and `sudo` without reflashing. Captured `docs/pi-state.txt`: panel is 1024x768, `video=` is not on the kernel command line, no `mpv.conf`, `asound.conf` or `~/bin/tv.sh`. Filled "On Pi" in `docs/channels.md` | §3 conflicts 1 and 2; rename the channel 5 folder and copy `tv.sh` to the Pi |
| 2026-12-22 | "Add cross-platform cabletv tool…" | New `tools/cabletv.py` (`doctor`, `download`, `validate`) with tests and `requirements.txt`. Fixed download quality (360p → 720p H.264 on a test video). Skill and docs now use the tool | `crop`, `push`, `log`; run it on the MacBook; playback check on the Pi; sync installed skill copies |
| 2026-12-22 | "Add cross-platform cabletv tool…" | Recorded the Windows PC's tools in `docs/pi-setup.md` §8; added `.gitattributes` (`tv.sh` had been checked out with CRLF there, which breaks it on the Pi); tried the Pi from there: unreachable, no key; corrected the password-reset row in `docs/pi-setup.md` §1 | Find the Pi on the network; try key login from the MacBook; — |
| 2026-12-22 | "Record Pi password blocker and cross-platform dev environment…" | Noted that the project has never run on the current dev computer; added Blocker 2, §6 step 0b (make the dev tooling cross-platform, with options to weigh) and a Dev environment roadmap row | Choose the approach for cross-platform dev tooling |
| 2026-12-22 | "Record Pi password blocker and cross-platform dev environment…" | Recorded that the Pi's password is unknown (Blocker 1): recovery options and a reflash checklist; §6 step 0; Base system marked blocked | Regain Pi access; decide between password reset and reflash |
| 2026-12-17 | "Confirm channel types…" | User confirmed types: Japan sets = music, DDR = game, Star Wars = movie, Young Money = music (other suggested types stand) | No type yet for `0_short_clips` and early YouTube |
| 2026-12-17 | "Confirm specificity for all channels…" | User confirmed specificity for every channel and idea: `0_short_clips` broad, Japanese city pop specific, all other suggestions as listed | Channel types (since confirmed, see above) |
| 2026-12-17 | "Track channel specificity instead of tone; make the Japan sets channel 05…" | `docs/channels.md`: dropped the Tone column (too blurry to track) for **Specificity** (broad / specific / niche). Renamed local folder `6_sets_in_japanese_locations` → `05_sets_in_japanese_locations`, replacing the "05 Japan" idea; `0_short_clips` stays channel 0 | Rename the folder on the Pi too, if it's there; confirm suggested types |
| 2026-12-17 | "Add first 13 channel ideas and draft channel types…" | `docs/channels.md`: 13 channel ideas (01 lofi … 13 Young Money) with proposed folders; a draft list of channel types (network, music, show, movie, place, tv genre, game) plus a separate tone (ironic/sincere); suggested type per idea | Confirm types and tones; ideas that don't fit a type (Star Wars, Young Money, early YouTube); numbering clash between `05 japan`/`06 90s rock` and the existing `6_sets_in_japanese_locations`, and where `0_short_clips` fits |
| 2026-12-17 | "Add docs/channels.md to track channels and downloads…" | New `docs/channels.md`: lineup, ideas, and a row per downloaded video (source, duration, resolution, crop offset, original, on Pi). Seeded with the 4 files on the original MacBook (all 360p, source URLs unknown). yt-download skill gained Step 8 to keep it updated | Source URLs of existing videos; which files are on the Pi; installed skill copies to sync |
| 2026-12-17 | "Make the repo self-contained…" | Readied the repo for work on another computer: committed the `.gitignore` change (`.claude/`), made `docs/design/` the canonical design doc (README no longer links to the ignored `.context/`), added the two project photos to `docs/images/` (cropped, location data removed; the case label confirms pin 18 is GPIO24), added a new-computer setup checklist. Recorded crop decisions: keep originals; always crop on the computer | Where originals live; one vs several crop offsets; how to pick the offset |
| 2026-12-17 | "Plan crop-to-portrait with manual centering…" | New action item (§6 step 4): the yt-download skill should crop each video to the portrait panel's shape, with the user choosing where the crop sits; flow sketched, crop size worked out | Open questions in §6 step 4; crop size depends on §3 conflict 2 |
| 2026-12-17 | "Add progress log to HANDOFF.md…" | Added this progress log and the "keep this file current" rule (also in `CLAUDE.md`) | — |
| 2026-12-17 | `b845c73` | yt-download skill and docs use `videos/channels/NN_name/` (Pi: `~/videos/channels/`). Skill rejects folder names not matching `^(\d+)_(.+)$`; fixed an unexpanded `"~/…"` in its quick reference | Installed skill copies (claude.ai, `~/.claude/skills/`) not yet synced; download quality |
| 2026-12-17 | `c920b18` | User confirmed the Pi's shell is **bash**: design doc, README and docs now use `~/.bashrc`. The ignored `.context/` design doc was updated to match | — |
| 2026-12-17 | `d483809` | Added `HANDOFF.md`, `CLAUDE.md`, `docs/` (hardware, Pi setup, decisions and fixes, verbatim design doc and wiring diagram, skill copy) | Conflicts in §3 |
| 2026-05-17 | `5d6e820` | Stage 1: `bin/tv.sh` minimal channel playlist loop | — |
| 2026-05-16 | `7430fd0` | README; `.context/` ignored | — |
