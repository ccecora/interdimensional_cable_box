---
name: yt-download
description: >
  Download YouTube videos as mp4 files optimized for a vertical 768x1024 display (cyberdeck).
  Use this skill whenever the user wants to download a YouTube video, save a YouTube video,
  grab a video for offline playback, download a video to the Pi, or transfer a video to the
  cyberdeck. Also trigger when the user pastes a YouTube URL and asks to do something with it,
  or says things like "download this", "save this video", "grab this for later",
  "put this on the deck", or "get this video on the Pi". Even casual phrasing like
  "can you get this video" or "save this for the deck" should trigger this skill.
---

# yt-download

Download YouTube videos as H.264 mp4 files, optimized for a vertical 768x1024 cyberdeck display running on a Raspberry Pi Zero W.

## Prerequisites

Downloading and validating go through `tools/cabletv.py` in the project repo, which works the
same on macOS, Windows and Linux. Run every command from the repo root. Use `python3` where
`python` doesn't exist (macOS, Linux).

```bash
python tools/cabletv.py doctor
```

If anything is reported MISSING, follow the hint it prints (setup: `docs/pi-setup.md` §8).
`ssh`/`scp` are only needed for the transfer to the Pi.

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

Look in `videos/channels/` (it may not exist yet).

Also read the **Lineup** table in `docs/channels.md`: it lists planned channels (status `idea`)
that may not have a folder yet, and channels whose files live on another computer.

Then ask:

> **Which channel should this go in?**
> Existing channels: `01_lofi`, `02_ambient` (or whatever exists)
> Pick one, or name a new one (e.g. `04_tutorials`).

Use their answer as the folder name under `videos/channels/`. If a new name doesn't match `NN_name` (digits, underscore, label), ask again: `tv.sh` would ignore it.

### Step 3: Ask the user for the video filename

Fetch the YouTube title to offer as a default (Windows: `.venv\Scripts\python`; macOS and
Linux: `.venv/bin/python`):

```bash
.venv/bin/python -m yt_dlp --print title --skip-download "URL"
```

Then ask:

> **What should we title this video?**
> YouTube title is `<VIDEO_TITLE>`. Use that, or enter a custom name?

Use their answer as the title. The tool adds `.mp4` and replaces characters that aren't valid
in file names.

### Step 4: Download and validate

With the user's channel folder and title confirmed, run:

```bash
python tools/cabletv.py download "URL" --channel CHANNEL --title "TITLE"
```

This downloads, merges, validates, and prints a ready-made row for `docs/channels.md` (Step 8).
It resumes an interrupted download when run again, and won't replace an existing file without
`--overwrite`.

Key decisions baked in:
- **1080p max**: after cropping, that fills the 768x1024 panel exactly. Higher gains nothing. If
  only 720p or less exists, it still works but looks softer.
- **30 fps is best**: `crop` reduces faster videos to 30. 24 fps plays, but looks less fluid.
- **H.264 only**: the Pi Zero W has hardware H.264 decoding. VP9 and AV1 stutter or fail, so the
  tool never falls back to them.
- **Separate video and audio streams, merged with ffmpeg**: YouTube's pre-merged files are
  usually only 360p.

If the download fails, update yt-dlp first; `doctor` prints the exact command. YouTube changes
often and old versions stop working. If there is no H.264 version at 1080p or below, tell the
user the video isn't suitable.

### Step 5: Crop, then ask about transfer to the Pi

Crop on this computer before anything goes to the Pi:

```bash
python tools/cabletv.py crop "videos/channels/CHANNEL/TITLE.mp4"
```

This opens a page in the user's browser and waits. Run it in the background and tell the user to
drag the green frame to the part they want, skip through the video to check it, and press **Save
crop**. The user chooses the position; never pick it for them. The saved file is 1024x768 and turned a
quarter left on purpose, to match the sideways screen, so it looks sideways on a computer. **Never
copy an uncropped video to the Pi**: it would play sideways. The cropped video then takes the
file's place in the channel, and the uncropped one moves to `videos/originals/CHANNEL/`. Running
it again crops afresh from that original.

If the user re-downloads a video that was already cropped, `crop` stops and asks for
`--replace-original`; check with the user first, because it deletes the older original.

Then ask:

> **Transfer this to the Pi?** (y/n)

If yes:

```bash
ssh ironhide@192.168.1.151 'mkdir -p ~/videos/channels/CHANNEL'
scp "videos/channels/CHANNEL/TITLE.mp4" ironhide@192.168.1.151:~/videos/channels/CHANNEL/
```

- Hostname: `Ironhide` / User: `ironhide` / IP: `192.168.1.151`

### Step 6: Check the result

`download` already validated the file: H.264, height 1080 or less, a pixel format the Pi can
decode, a duration matching YouTube's, and a clean decode at the start and end. To check files
again:

```bash
python tools/cabletv.py validate "videos/channels/CHANNEL"
```

- **`problem:`** lines mean the file won't work on the Pi. Download it again with `--overwrite`.
- **`warning:`** lines (no audio, high frame rate, low resolution) are for the user to judge.

### Step 7: Play it on the TV

```bash
ssh -t ironhide@192.168.1.151 "~/bin/tv.sh ~/videos/channels/CHANNEL"
```

Ask the user how it looks; Ctrl-C stops it. Expect about 10 seconds of black first.

### Step 8: Record it in `docs/channels.md`

`videos/` is not in Git, so `docs/channels.md` is the only record of what was downloaded and
where it came from. After every download (and again after a transfer), update it:

- **First video in a channel:** if the channel is already in the **Lineup** table, change its
  status from `idea` to `collecting`; otherwise add a row in number order (number, channel,
  folder, status, type, specificity, videos, notes). Also add a `### N · \`NN_name\`` section under **Channel details**. For a new
  channel, ask the user for a one-line theme and put it in Notes.
- **The video:** add a row to that channel's table: file name, source URL, duration and
  resolution (the row printed in Step 4 has these filled in), crop position (printed by `crop`; `—` if not cropped),
  where the original is kept (`—` if none), On Pi (`yes` if Step 5 copied it, else `no`), and
  today's date. Update the channel's video count in the Lineup.
- **Re-download of an existing file:** update its row instead of adding a new one.

Then commit the change (`git add docs/channels.md`) and follow the repo's `HANDOFF.md` rule
of adding a progress-log entry. Then ask the user whether to push: pushing makes the record
available from other computers.

## Batch downloads

For multiple URLs, ask the user for the channel folder once (all videos go in the same folder). Titles use YouTube defaults for batch to avoid prompting per-video.

```bash
python tools/cabletv.py download "URL1" "URL2" "URL3" --channel CHANNEL
```

Each file is validated as it finishes; record every printed row in `docs/channels.md` (Step 8).

The tool downloads single videos only. If the user provides a playlist URL, ask whether they want
all of it or specific videos, list its videos with
`.venv/bin/python -m yt_dlp --flat-playlist --print url "PLAYLIST_URL"`, and pass those URLs.

## Quick reference

| What | Command |
|---|---|
| Check this computer's setup | `python tools/cabletv.py doctor` |
| Download | `python tools/cabletv.py download "URL" --channel CHANNEL --title "TITLE"` |
| Validate a file or folder | `python tools/cabletv.py validate "PATH"` |
| Crop to the screen's shape | `python tools/cabletv.py crop "videos/channels/CHANNEL/TITLE.mp4"` |
| Validate every channel | `python tools/cabletv.py validate` |
| List available formats | `.venv/bin/python -m yt_dlp --list-formats "URL"` |
| Transfer to Pi | `scp -r "videos/channels/CHANNEL" ironhide@192.168.1.151:~/videos/channels/` |
| Play on Pi | `ssh -t ironhide@192.168.1.151 "~/bin/tv.sh ~/videos/channels/CHANNEL"` |
| Update yt-dlp | `.venv/bin/python -m pip install -U -r requirements.txt` |
