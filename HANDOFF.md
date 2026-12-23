# Interdimensional Cable Box — Handoff

> **Last updated 2026-12-22.** First compiled from the repo plus five claude.ai
> conversations in the "Interdimensional Cable Box" project (initial Pi setup, power button,
> audio output, channel-surfing design, video quality); changes since are in
> [§9 Progress log](#9-progress-log).
>
> **Keep this file current.** Every change to the project updates the status here (§3–§6)
> and adds an entry at the top of §9, in the same commit as the work.
>
> **Two blockers come first** (see [Blockers](#blockers)): the Pi's password is unknown, and
> the dev tooling has only ever run on the original MacBook.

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
tools/cabletv.py   Dev-machine tool: doctor, download, validate (tests: tools/test_cabletv.py)
requirements.txt   yt-dlp, installed into .venv/ (ignored)
bin/tv.sh          Stage 1: exec mpv --panscan=1 --video-rotate=270 --loop-playlist on one channel folder
README.md          Project overview, control aliases, deploy (scp bin/tv.sh pi:~/bin/)
HANDOFF.md         This file
CLAUDE.md          Pointer and rules for Claude Code
docs/              Spec, hardware, Pi setup, decisions, photos, skill copy (see §8)
.gitignore         Python template + .context/, .claude/, videos/
.context/          (ignored, original Mac only) old copy of the design doc
.claude/           (ignored) local Claude Code settings
videos/channels/   (ignored) 0_short_clips/ (3 short mp4s), 05_sets_in_japanese_locations/ (1 mix)
```

**On a new computer:** follow [docs/pi-setup.md §8](docs/pi-setup.md#8-dev-machines)
(tools, SSH, installing the skill, getting videos). Videos are not in Git. The checklist
covers macOS, Windows and Linux. The yt-download
skill's reference copy is in `docs/skills/` because `.claude/` is ignored; Claude Code uses
the installed copy at `~/.claude/skills/yt-download/` on each computer, and claude.ai has
its own copy.

## Blockers

### Blocker 1: the Pi's password is unknown (as of 2026-12-22)

The `ironhide` password set in Raspberry Pi Imager is not recorded anywhere (correctly: it
must never go in the repo), and the user no longer knows it. Until access is restored,
nothing on the Pi can be checked or changed: the state capture (§6 step 1), renaming
`6_sets_in_japanese_locations` to `05_sets_in_japanese_locations` there, copying videos, and
every stage from 2 on.

Options, least destructive first:

1. **Check for existing key access.** If any computer already has an SSH key on the Pi,
   this succeeds without a password:
   `ssh -o PasswordAuthentication=no ironhide@192.168.1.151 true`
   - Windows PC `jazz` (2026-12-22): no SSH key there, and the Pi was **unreachable**: no
     answer to ping or on port 22 at `192.168.1.151` from the same subnet, and
     `ironhide.local` didn't resolve. First check that it's powered on, and look for its
     current address in the router's device list.
   - Original MacBook: not tried yet.
2. **Reset the password without reflashing** (recommended; keeps everything on the card,
   including any videos that only exist on the Pi). Needs a USB keyboard on the Pi's OTG
   port and the screen (the console may appear rotated).
   - Put the SD card in a computer. The boot partition (`bootfs`) is FAT, so it opens
     normally. Back up `cmdline.txt`, then add ` init=/bin/sh` to the end of its single line.
   - Boot the Pi. At the root shell: `mount -o remount,rw /`, then `passwd ironhide`, then
     `sync`.
   - Put the card back in the computer, restore the original `cmdline.txt`, and boot
     normally.
   - Don't rely on `userconf.txt`: it is most likely only applied on a fresh image's first
     boot.
3. **Reset the OS (reflash).** Wipes the card. Anything only on the Pi is lost: its videos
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
     1. Boot rotation: `video=HDMI-A-1:rotate=90` in `/boot/firmware/cmdline.txt` (settles
        §3 conflict 1). Keep `dtoverlay=vc4-kms-v3d` in `config.txt`.
     2. `sudo apt update && sudo apt full-upgrade`
     3. `sudo apt install mpv ffmpeg python3-pip fonts-terminus`
     4. yt-dlp from pip, not apt: `sudo pip3 install yt-dlp --break-system-packages`
     5. `~/.config/mpv/mpv.conf` with `panscan=1` and `video-rotate=270`
     6. Check HDMI audio with `aplay -l` (see `docs/pi-setup.md` §5)
     7. `mkdir -p ~/bin ~/videos/channels`; copy `bin/tv.sh` and the channel folders over
        with `scp`
     8. Run the state capture in `docs/pi-setup.md` §9 and commit its output
   - Suggestion: capture these steps as a script in the repo (e.g. `bin/pi-bootstrap.sh`)
     so a future reset is one command.

Whatever option is used, set up key login afterwards
(`ssh-copy-id ironhide@192.168.1.151`) so this can't block the project again.

### Blocker 2: the dev tooling has only run on the original MacBook (as of 2026-12-22)

The project has never run on the computer now used for development. The dev-machine side
assumes macOS: `brew install` in the skill and in `docs/pi-setup.md` §8, bash/zsh command
syntax, POSIX paths, and an `ssh pi` alias. The Pi side stays as it is (Linux, bash); this
is only about the computer that downloads, crops, validates and copies videos. See §6 step
0b.

## 3. Open conflicts to settle with the user

| # | Conflict | Evidence | How to settle |
|---|---|---|---|
| 1 | **Where the screen rotation lives** | Design doc and README: `video=HDMI-A-1:rotate=90` in `/boot/config.txt`. But `video=` is a kernel command-line option (only works in `/boot/firmware/cmdline.txt`), and on Trixie the boot files are under `/boot/firmware/`. A first attempt in `config.txt` did nothing; OSD testing later proved a KMS rotation **is** active | `cat /proc/cmdline` once Pi access is back (Blocker 1); then correct the README and design doc |
| 2 | **Display resolution** | Project notes, README, design doc: 1024x728. User in setup chat: 1080x728. OSD positioning was tuned against 728x1024 | `cat /sys/class/drm/card*-HDMI-A-1/modes` (1024x768 is a common panel mode; "728" may be a typo) |
| 3 | **Download quality** | **Fixed 2026-12-22** in `tools/cabletv.py`: a test video came out 1280x720 H.264, where the old setting picked 640x360 | Check smooth playback on the Pi once access is back |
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
| 0. Base system | Pi OS Lite, SSH, rotated display, mpv, HDMI audio | **Blocked**: Pi password unknown (Blocker 1); a reflash would mean redoing it |
| Dev environment | Download/crop/validate tooling that runs on Mac, Windows and Linux | **In progress**: `doctor`, `download` and `validate` work on the Windows PC; `crop`, `push` and `log` not built; not yet run on macOS or Linux (Blocker 2) |
| 1. Channel playlist loop | `tv.sh` plays one channel folder with `--loop-playlist` | **Done**, committed |
| — Todo before Stage 2 | Placeholder `videos/channels/01_lofi/` etc. with `.gitkeep`; README usage for TTY1 vs SSH | **Not done** |
| 2. Channel overlay | IPC socket + reusable overlay function; styled ASS string validated on hardware | Not started |
| 3. Switching with resume | Control FIFO, `tv-remote.sh`, local keyboard reader (`--input k`, evdev), state file, pause | Not started |
| 4. Auto-launch on boot | TTY1 autolaunch, SSH sessions untouched, control aliases | Not started |
| 5. Front panel | Power switch → graceful shutdown/wake, reset, power LED, HDD LED | Wiring designed; no software; physical wiring state unknown |
| 6. USB controller | `--input c` reader | Future (design doc) |
| Content track | yt-download skill | Works on the original MacBook; paths fixed; quality fixed (playback on the Pi unchecked); **crop-to-portrait with manual centering planned**; installed copies need syncing |

## 5. What's done

- **Pi:** Raspberry Pi OS Lite 32-bit, Debian 13 Trixie, headless, SSH as
  `ironhide@192.168.1.151` (hostname `Ironhide`). Details: [docs/pi-setup.md](docs/pi-setup.md).
  **Access is currently blocked:** the password is unknown (Blocker 1).
- **Playback:** mpv with `panscan=1` and `video-rotate=270` (in `~/.config/mpv/mpv.conf`
  and in `tv.sh`); KMS rotation `rotate=90` active.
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
- **Channel tracking:** [docs/channels.md](docs/channels.md) lists every channel, idea and
  downloaded video with its source, since `videos/` isn't in Git. The skill updates it.
- **Handoff docs** committed; Pi shell corrected to bash across the design doc, README and
  docs.

Not done or unconfirmed: Stages 2–6, power-button software, LED control, console autologin,
whether the front panel is physically wired, whether the HDMI audio steps were applied,
whether `bin/tv.sh` in the repo matches `~/bin/tv.sh` on the Pi, and whether the dev
tooling works on any computer other than the original MacBook.

## 6. Next steps

0. **Regain access to the Pi.** See Blocker 1; every Pi-side step depends on it. Try key
   access first, then the password reset; reflash only if those fail or the user chooses to.

0b. **Make the dev environment work on any computer (Mac, Windows or Linux).** Added
   2026-12-22; can run in parallel with step 0. Start by checking what this computer is (OS,
   shell) and which of yt-dlp, ffmpeg/ffprobe, mpv, git and ssh/scp it has. Record it in
   `docs/pi-setup.md` §8 under "Machines used so far". **Done 2026-12-22** for the Windows
   PC `jazz`: it lacks yt-dlp, ffmpeg/ffprobe and mpv.

   **Approved and started 2026-12-22:** the Python CLI below, `tools/cabletv.py`, with yt-dlp
   from pip in `.venv` and ffmpeg from the OS package manager (validation needs `ffprobe`, which
   `imageio-ffmpeg` doesn't include). `doctor`, `download` and `validate` are built and tested on
   the Windows PC. Remaining: `crop` (a local browser page for choosing the crop, so mpv isn't
   needed; see step 4), `push` (copy to the Pi, host set in one place), `log` (write the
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
   [docs/pi-setup.md §9](docs/pi-setup.md#9-capture-the-real-state-of-the-pi), commit the
   output, and settle conflicts 1, 2 and 4 in §3. Needs step 0.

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

3. **Sync the installed skill copies** (pending since 2026-12-17). The repo copy has the
   `videos/channels/` paths and the Step 8 `docs/channels.md` update; the others don't yet:
   - claude.ai: save the yt-download update proposed in chat.
   - Claude Code on each computer: copy `docs/skills/yt-download/SKILL.md` to
     `~/.claude/skills/yt-download/SKILL.md`.

   The repo copy changed again on 2026-12-22 to use `tools/cabletv.py`.

   **Download quality: fixed 2026-12-22.** The format string is in `tools/cabletv.py`. It
   accepts H.264 (`vcodec^=avc1`) only; the earlier proposal's fallbacks were dropped because
   they could pick a codec the Zero W can't decode. Left to check: it looks better on the panel
   and plays smoothly on the Pi.

4. **Crop each video to the portrait frame, centred by hand** (content track; added
   2026-12-17, not started). Today mpv's `panscan=1` fills the portrait panel by cutting the
   sides off every landscape video, always around the centre, so the important part of the
   picture can end up off-screen. The user wants the skill to produce videos already cropped
   to the panel's shape, with the user watching each video and choosing where the crop sits.

   What the crop is: the full height of the source and a strip of width
   `source_height × panel_width ÷ panel_height`. For a 1280x720 source on a 728x1024 portrait
   panel that is **512x720** (about 40% of the frame). The width depends on the real panel
   resolution, so settle §3 conflict 2 first (1024x768 would give 540; 1080x728 gives 485).

   Sketch of the flow, to confirm with the user:
   1. Download as today (after the quality fix).
   2. Preview on the dev computer with the crop box applied and let the user move it until
      the right content is in view, e.g. `mpv --video-crop=512x720+X+0 file.mp4`
      (mpv ≥ 0.38) or ffmpeg still frames with the box drawn at a few candidate offsets.
   3. Record the chosen offset `X` and bake it in:
      `ffmpeg -i in.mp4 -vf "crop=512:720:X:0" -c:v libx264 -pix_fmt yuv420p -c:a copy out.mp4`.
      Cropping forces a re-encode; keep it H.264 so the Zero W can decode it.
   4. Validate as today, plus check the output is 512x720 (or the agreed size), and test-play
      on the Pi.

   Side benefits: smaller files and less decoding work for the Zero W. Retest the mpv
   rotation flags with portrait-shaped files; with the aspect already matching, `panscan`
   should become a no-op.

   Decided (2026-12-17):
   - **Keep the uncropped original** somewhere, for re-cropping later. Where is not decided;
     a suggestion is `videos/originals/NN_name/` locally (ignored by Git like the rest of
     `videos/`). Only the cropped file goes to the Pi.
   - **Always crop on the computer** before the file is copied to the Pi; never on the Pi.

   Still open:
   - One fixed offset per video, or different offsets for different parts of a video
     (for example, a set where the subject moves around)?
   - How to pick the offset: an interactive preview, or choosing from a few framed stills?
   - Where exactly the originals live (see above).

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
  practical hardware decoding; browser video is hopeless. Stream ≤480p; local files ≤720p.
- **The KMS driver (`vc4-kms-v3d`) stays** for hardware-accelerated video. That rules out
  `display_rotate` and forces the OSD workaround.
- **Portrait panel + KMS rotation:** mpv renders in unrotated space, so anything mpv draws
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
| [docs/decisions-and-fixes.md](docs/decisions-and-fixes.md) | Decisions with reasons; problems hit and how they were fixed |
| [docs/skills/yt-download/SKILL.md](docs/skills/yt-download/SKILL.md) | The yt-download skill as last edited |
| [docs/channels.md](docs/channels.md) | Channel lineup, ideas, and every downloaded video with its source URL |
| [docs/images/](docs/images/) | Photos: Pi case GPIO labels; PC front panel connectors |

## 9. Progress log

Newest first. One entry per change: date, commit, what changed, what it leaves open. Update
§3–§6 in the same commit. An entry can't contain its own commit's hash, so new entries name the
commit by its subject line (`git log --grep` finds it); older entries use hashes.

| Date | Commit | Change | Still open |
|---|---|---|---|
| 2026-12-22 | "Add cross-platform cabletv tool…" | New `tools/cabletv.py` (`doctor`, `download`, `validate`) with tests and `requirements.txt`. Fixed download quality (360p → 720p H.264 on a test video). Skill and docs now use the tool | `crop`, `push`, `log`; run it on the MacBook; playback check on the Pi; sync installed skill copies |
| 2026-12-22 | "Add cross-platform cabletv tool…" | Recorded the Windows PC's tools in `docs/pi-setup.md` §8; added `.gitattributes` (`tv.sh` had been checked out with CRLF there, which breaks it on the Pi); tried the Pi from there: unreachable, no key; corrected the password-reset row in `docs/pi-setup.md` §1 | Find the Pi on the network; try key login from the MacBook; — |
| 2026-12-22 | "Record Pi password blocker and cross-platform dev environment…" | Noted that the project has never run on the current dev computer; added Blocker 2, §6 step 0b (make the dev tooling cross-platform, with options to weigh) and a Dev environment roadmap row | Choose the approach for cross-platform dev tooling |
| 2026-12-22 | "Record Pi password blocker and cross-platform dev environment…" | Recorded that the Pi's password is unknown (Blocker 1): recovery options (key check, `init=/bin/sh` password reset, reflash with public-key SSH) and a reflash checklist; §6 step 0; Base system marked blocked | Regain Pi access; decide between password reset and reflash |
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
