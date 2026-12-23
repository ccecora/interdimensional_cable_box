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
- **Channel status:** `idea` (no videos yet) → `collecting` (has videos, still adding) →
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
| **internet** | Clips from an internet era or platform | early YouTube, short clips |

**Specificity** — how wide the channel's net is:

| Specificity | Meaning | Examples |
|---|---|---|
| **broad** | A whole genre, network or era | lofi, Toonami, game shows |
| **specific** | One show, movie, game, artist or narrow genre | SpongeBob, DDR |
| **niche** | A hyper-specific YouTube video niche | DJ sets filmed in Japanese shops |

The types stretch a little: **movie** covers a film franchise (Star Wars) and **music** covers
an artist collective (Young Money) as well as genres.

## Lineup

Every channel, planned or with videos, in number order: 14 in all. Candidate videos for a
channel go in its Notes.

| # | Channel | Folder | Status | Type | Specificity | Videos | Notes |
|---|---|---|---|---|---|---|---|
| 0 | short clips | `0_short_clips` | collecting | internet | broad | 3 | Short internet clips (theme inferred from file names; confirm). Files are only on the original MacBook |
| 1 | lofi | `01_lofi` | idea | music | broad | 0 | Empty placeholder folder in Git |
| 2 | Toonami | `02_toonami` | idea | network | broad | 0 | Empty placeholder folder in Git |
| 3 | DDR | `03_ddr` | idea | game | specific | 0 | Empty placeholder folder in Git |
| 4 | game shows | `04_game_shows` | idea | tv genre | broad | 0 |  |
| 5 | sets in Japanese locations | `05_sets_in_japanese_locations` | collecting | music | niche | 2 | DJ / music sets filmed at locations in Japan (theme inferred; confirm). Both videos are on the Pi |
| 6 | 90s rock | `06_90s_rock` | idea | music | broad | 0 |  |
| 7 | SpongeBob | `07_spongebob` | idea | show | specific | 0 |  |
| 8 | Drake & Josh | `08_drake_and_josh` | idea | show | specific | 0 | `&` avoided in the folder name |
| 9 | early YouTube | `09_early_youtube` | idea | internet | broad | 0 |  |
| 10 | Star Wars | `10_star_wars` | idea | movie | specific | 0 | The film franchise |
| 11 | Power Rangers | `11_power_rangers` | idea | show | specific | 0 |  |
| 12 | Japanese city pop | `12_japanese_city_pop` | idea | music | specific | 0 |  |
| 13 | Young Money | `13_young_money` | idea | music | specific | 0 | Artist collective |

The user confirmed specificity for every channel on 2026-12-17, and types the same day, except
**internet** (channels 0 and 9), added 2026-12-22.

Folders for channels still at `idea` are proposed names, apart from the three placeholders.
Names are lowercase with underscores; the OSD would show e.g. `CH 8: drake and josh`.

Channel 5 was `6_sets_in_japanese_locations` until 2026-12-17; it replaced the "05 Japan"
idea. Renamed on the Pi too on 2026-12-22.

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
| `chill japanese hiphop mix at Bonsai workshop l DJ SHOTA l Login.jp l hiphop chill ambient nujabes.mp4` | https://www.youtube.com/watch?v=TqTNaPB-4ow | 37:13 | 1024x768 (from 1512x1080) | 644 | `videos/originals/05_sets_in_japanese_locations/`, Windows PC | yes | 2026-12-22 |

## Notes

- **Everything downloaded before 2026-12-22 is 360p.** It was fetched with the old
  `best[height<=720]` setting, which picks YouTube's low-quality streams. Re-download these
  with `tools/cabletv.py download`, which fixes this; that needs their source URLs.
- **"On Pi" checked 2026-12-22** by file name and size. The Pi also has one video outside any channel, source
  unknown: `~/videos/raw/french_house_to_whimsically_vibe_to_720.mp4`, plus a file of the same
  size at `~/videos/french_house_to_whimsically_vibe_to[MISFORMATTED].mp4`.
- Recorded 2026-12-17 from the original MacBook's `videos/channels/` with `ffprobe`.
