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
  - **Res** — width x height of the file as saved. Cropped files are 1024x768: they are stored
    turned a quarter left, to match the sideways screen.
  - **Crop X** — horizontal position of the portrait crop in the original, printed by
    `tools/cabletv.py crop` (`—` if not cropped).
  - **Original** — where the uncropped original is kept (`—` if none): normally
    `videos/originals/NN_name/`, plus which computer. Originals aren't in Git.
  - **On Pi** — `yes`, `no`, or `?` if not checked.
  - **Added** — date downloaded.
- **Type** and **Specificity:** see [Channel types](#channel-types-draft). Both are for making
  sense of the lineup while building it; viewers never see them.

## Channel types (draft)

The lineup should feel random to a viewer but make sense to the builder. Two labels per
channel, both a first pass and expected to change.

**Type** — what kind of channel it is:

| Type | Meaning | Example |
|---|---|---|
| **network** | An entire pre-existing channel or block | Toonami |
| **music** | A genre of music, like a radio station | lofi, 90s rock |
| **show** | One specific TV show | SpongeBob |
| **movie** | One specific movie | |
| **place** | Slice of life or culture of a place | |
| **tv genre** | A genre of TV | game shows |
| **game** | A video game | DDR |

**Specificity** — how wide the channel's net is:

| Specificity | Meaning | Examples |
|---|---|---|
| **broad** | A whole genre, network or era | lofi, Toonami, game shows |
| **specific** | One show, movie, game, artist or narrow genre | SpongeBob, DDR |
| **niche** | A hyper-specific YouTube video niche | DJ sets filmed in Japanese shops |

The types stretch a little: **movie** covers a film franchise (Star Wars) and **music** covers
an artist collective (Young Money) as well as genres.

Channels with no type yet, which may call for a new type later:
- **Early YouTube** is an internet era or platform.
- **`0_short_clips`** is short internet clips (close to "early YouTube").

## Lineup

| # | Folder | Status | Type | Specificity | Theme | Videos |
|---|---|---|---|---|---|---|
| 0 | `0_short_clips` | collecting | ? | broad | Short clips (theme inferred from file names; confirm) | 3 |
| 5 | `05_sets_in_japanese_locations` | collecting | music | niche | DJ / music sets filmed at locations in Japan (inferred; confirm) | 2 |

Channel 5 was `6_sets_in_japanese_locations` until 2026-12-17; it replaced the "05 Japan"
idea. Renamed on the Pi too on 2026-12-22.

## Ideas

Channels planned but without videos yet (01–03 have empty placeholder folders in Git). The row moves to the
Lineup when the first video is downloaded. **Specificity was confirmed by the user on
2026-12-17** for every channel, and types for every channel except the two marked `?`.

The starting list (2026-12-17), "just to start":

| # | Idea | Proposed folder | Type | Specificity | Notes | Candidate videos |
|---|---|---|---|---|---|---|
| 01 | lofi | `01_lofi` | music | broad | | |
| 02 | Toonami | `02_toonami` | network | broad | | |
| 03 | DDR | `03_ddr` | game | specific | | |
| 04 | game shows | `04_game_shows` | tv genre | broad | | |
| 06 | 90s rock | `06_90s_rock` | music | broad | | |
| 07 | SpongeBob | `07_spongebob` | show | specific | | |
| 08 | Drake & Josh | `08_drake_and_josh` | show | specific | `&` avoided in the folder name | |
| 09 | early YouTube | `09_early_youtube` | ? | broad | Internet era; no type fits yet | |
| 10 | Star Wars | `10_star_wars` | movie | specific | | |
| 11 | Power Rangers | `11_power_rangers` | show | specific | | |
| 12 | Japanese city pop | `12_japanese_city_pop` | music | specific | | |
| 13 | Young Money | `13_young_money` | music | specific | | |

Channel 05 is taken by the existing Japan sets channel (see Lineup). Folder names follow
`NN_name` (lowercase, underscores); the OSD would show them as e.g. `CH 8: drake and josh`.

## Channel details

### 0 · `0_short_clips`

| File | Source | Duration | Res | Crop X | Original | On Pi | Added |
|---|---|---|---|---|---|---|---|
| `here_lies_squidwards_hopes_and_dreams.mp4` | unknown (before tracking) | 0:16 | 500x360 | — | — | no | 2026-05-17 |
| `in_the_pool.mp4` | unknown (before tracking) | 0:21 | 640x360 | — | — | no | 2026-05-17 |
| `time_to_duel.mp4` | unknown (before tracking) | 0:05 | 640x360 | — | — | no | 2026-05-17 |

### 5 · `05_sets_in_japanese_locations`

| File | Source | Duration | Res | Crop X | Original | On Pi | Added |
|---|---|---|---|---|---|---|---|
| `morning mix at a Japanese tofu store.mp4` | unknown (before tracking) | 46:23 | 1024x768 (from 540x360) | 134 | `videos/originals/05_sets_in_japanese_locations/`, Windows PC | yes | 2026-05-28 |
| `chill japanese hiphop mix at Bonsai workshop l DJ SHOTA l Login.jp l hiphop chill ambient nujabes.mp4` | https://www.youtube.com/watch?v=TqTNaPB-4ow | 37:13 | 1024x768 (from 1512x1080) | 644 | `videos/originals/05_sets_in_japanese_locations/`, Windows PC | no (copied to `~/videos/bonsai.part`; move it into the channel folder under its real name) | 2026-12-22 |

## Notes

- **Everything downloaded before 2026-12-22 is 360p.** It was fetched with the old
  `best[height<=720]` setting, which picks YouTube's low-quality streams. Re-download these
  with `tools/cabletv.py download`, which fixes this; that needs their source URLs.
- **"On Pi" checked 2026-12-22** by file name and size. The Pi also has one video outside any channel, source
  unknown: `~/videos/raw/french_house_to_whimsically_vibe_to_720.mp4`, plus a file of the same
  size at `~/videos/french_house_to_whimsically_vibe_to[MISFORMATTED].mp4`.
- Recorded 2026-12-17 from the original MacBook's `videos/channels/` with `ffprobe`.
