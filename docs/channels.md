# Channels

The lineup of channels and every video downloaded for them. `videos/` is not in Git, so this
file is the record of what exists, where it came from and where it is, even without access to
the computer that holds the files.

**Keep it current.** Update it whenever a channel idea is added, a video is downloaded,
cropped, copied to the Pi or removed. The yt-download skill does this as its last step.

## Conventions

- **Folder:** `videos/channels/NN_name/` locally, `~/videos/channels/NN_name/` on the Pi.
  `NN` is the channel number (digits, gaps allowed), `name` a short label. `tv.sh` ignores
  folders that don't match `^(\d+)_(.+)$`. The OSD shows `CH <number>: <name with spaces>`.
- **Channel status:** `idea` (no folder yet) → `collecting` (folder exists, still adding) →
  `live` (on the Pi and playing).
- **Video columns:**
  - **Source** — the YouTube URL, so the video can be re-downloaded.
  - **Res** — width x height of the file as saved.
  - **Crop X** — horizontal offset chosen for the portrait crop (`—` until cropping exists;
    see HANDOFF §6 step 4).
  - **Original** — where the uncropped original is kept (`—` if none).
  - **On Pi** — `yes`, `no`, or `?` if not checked.
  - **Added** — date downloaded.

## Lineup

| # | Folder | Status | Theme | Videos |
|---|---|---|---|---|
| 0 | `0_short_clips` | collecting | Short clips (theme inferred from file names; confirm) | 3 |
| 6 | `6_sets_in_japanese_locations` | collecting | DJ / music sets filmed at locations in Japan (inferred; confirm) | 1 |

## Ideas

Channels planned but without a folder yet. Give each a number and folder name when the first
video is downloaded.

| Idea | Notes | Candidate videos |
|---|---|---|
| _(add ideas here)_ | | |

## Channel details

### 0 · `0_short_clips`

| File | Source | Duration | Res | Crop X | Original | On Pi | Added |
|---|---|---|---|---|---|---|---|
| `here_lies_squidwards_hopes_and_dreams.mp4` | unknown (before tracking) | 0:16 | 500x360 | — | — | ? | 2026-05-17 |
| `in_the_pool.mp4` | unknown (before tracking) | 0:21 | 640x360 | — | — | ? | 2026-05-17 |
| `time_to_duel.mp4` | unknown (before tracking) | 0:05 | 640x360 | — | — | ? | 2026-05-17 |

### 6 · `6_sets_in_japanese_locations`

| File | Source | Duration | Res | Crop X | Original | On Pi | Added |
|---|---|---|---|---|---|---|---|
| `morning mix at a Japanese tofu store.mp4` | unknown (before tracking) | 46:23 | 540x360 | — | — | ? | 2026-05-28 |

## Notes

- **Everything downloaded so far is 360p.** It was fetched with the old
  `best[height<=720]` setting, which picks YouTube's low-quality streams. Re-download these
  once the quality fix lands (HANDOFF §6 step 3); that needs their source URLs.
- **"On Pi" is unchecked.** The Pi's `~/videos/channels/` may hold different files. Fill the
  column from the state capture in `docs/pi-setup.md` §9 (it lists the Pi's channel folders).
- Recorded 2026-12-17 from the original MacBook's `videos/channels/` with `ffprobe`.
