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
- **Type** and **Tone:** see [Channel types](#channel-types-draft). Both are for making sense
  of the lineup while building it; viewers never see them.

## Channel types (draft)

The lineup should feel random to a viewer but make sense to the builder. These types are a
first pass and expected to change.

| Type | Meaning | Example |
|---|---|---|
| **network** | An entire pre-existing channel or block | Toonami |
| **music** | A genre of music, like a radio station | lofi, 90s rock |
| **show** | One specific TV show | SpongeBob |
| **movie** | One specific movie | |
| **place** | Slice of life or culture of a place | Japan |
| **tv genre** | A genre of TV | game shows |
| **game** | A video game | DDR |

**Tone** is separate from type: `ironic`, `sincere`, or `?` (undecided). Many channels will
be ironic, others won't.

Ideas that don't fit the types cleanly yet, which may call for new types later:
- **Star Wars** is a franchise (films, shows, games), not one movie.
- **Young Money** is an artist collective / label, not a genre.
- **Early YouTube** is an internet era or platform.
- **DDR** could be **game** (gameplay footage) or **music** (its songs).
- The existing **`0_short_clips`** is short internet clips (close to "early YouTube"), and
  **`6_sets_in_japanese_locations`** is music and place at once.

## Lineup

| # | Folder | Status | Type | Tone | Theme | Videos |
|---|---|---|---|---|---|---|
| 0 | `0_short_clips` | collecting | ? | ? | Short clips (theme inferred from file names; confirm) | 3 |
| 6 | `6_sets_in_japanese_locations` | collecting | music / place? | ? | DJ / music sets filmed at locations in Japan (inferred; confirm) | 1 |

**Numbering clash to settle:** the idea list below puts `05 japan` and `06 90s rock`, but the
existing folder `6_sets_in_japanese_locations` already uses 6 and is probably the Japan
channel. `0_short_clips` isn't in the idea list. Decide whether to renumber or rename those
two folders (locally and on the Pi) before downloading into 05 or 06.

## Ideas

Channels planned but without a folder yet. The folder is created, and the row moves to the
Lineup, when the first video is downloaded. Types are **suggestions** (marked `?` where
unsure) until the user confirms them.

The starting list (2026-12-17), "just to start":

| # | Idea | Proposed folder | Type | Tone | Notes | Candidate videos |
|---|---|---|---|---|---|---|
| 01 | lofi | `01_lofi` | music | ? | | |
| 02 | Toonami | `02_toonami` | network | ? | | |
| 03 | DDR | `03_ddr` | game? | ? | Gameplay, or the songs as a music channel? | |
| 04 | game shows | `04_game_shows` | tv genre | ? | | |
| 05 | Japan | `05_japan` | place | ? | Clashes with existing `6_sets_in_japanese_locations` (see Lineup) | |
| 06 | 90s rock | `06_90s_rock` | music | ? | Number 6 is taken by the existing Japan sets folder | |
| 07 | SpongeBob | `07_spongebob` | show | ? | | |
| 08 | Drake & Josh | `08_drake_and_josh` | show | ? | `&` avoided in the folder name | |
| 09 | early YouTube | `09_early_youtube` | ? | ? | Internet era; no type fits yet | |
| 10 | Star Wars | `10_star_wars` | movie? | ? | Franchise rather than one movie | |
| 11 | Power Rangers | `11_power_rangers` | show | ? | | |
| 12 | Japanese city pop | `12_japanese_city_pop` | music | ? | | |
| 13 | Young Money | `13_young_money` | music? | ? | Artist collective / label | |

Folder names follow `NN_name` (lowercase, underscores); the OSD would show them as e.g.
`CH 8: drake and josh`.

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
