# Interdimensional Cable Box

Raspberry Pi Zero W "cable box" in an old PC case: plays local YouTube downloads as TV
channels with mpv on a portrait monitor.

Read `HANDOFF.md` first (status, open conflicts, next steps, progress log).

**Keep `HANDOFF.md` current.** With every change, update its status sections (§3 conflicts,
§4 roadmap, §5 done, §6 next steps) and add an entry at the top of §9 Progress log, in the
same commit as the work. Update the other `docs/` files when the facts they record change; in particular, any
change to downloaded videos or channels goes into `docs/channels.md`. The spec is
`docs/design/cyberdeck-tv-design.md`: build stage by stage, extend `bin/tv.sh` rather than
rewriting it, and don't start a stage until the previous one passes its success criteria on
the Pi.

Hard constraints:
- Pi Zero W, Pi OS Lite 32-bit (Trixie). H.264 only. Keep the KMS driver.
- Every video on the Pi must come from `tools/cabletv.py crop` (1024x768, already turned, ≤30 fps).
  `tv.sh` does not rotate; anything else plays sideways.
- mpv OSD must use `osd-overlay` with ASS `\frz90` (the monitor is a landscape screen on its side).
- bash + inline python3 only on the Pi; no socat/jq.
- Pi: `ssh ironhide@192.168.1.151` (README also uses an `ssh pi` alias). Boot files are in `/boot/firmware/`.
- The Pi's shell is bash: use `~/.bashrc`, not `.zshrc`.
- Dev-machine work (download, crop, validate) goes through `tools/cabletv.py`; it must keep working on
  macOS, Windows and Linux. Tests: `python -m unittest discover tools`.
- `.context/`, `.claude/` and `videos/` are gitignored. `docs/design/cyberdeck-tv-design.md` is the
  canonical spec; `.context/` is an old local copy.
- Ask before changing the Pi's boot config or wiring; settle HANDOFF §3 conflicts with the user.
