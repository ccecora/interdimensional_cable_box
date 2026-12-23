#!/usr/bin/env bash
# Stage 1: minimal channel loop — no IPC, no state, no overlay
CHANNEL_DIR="${1:-$HOME/videos/channels/01_lofi}"

# The Zero W is too slow without hardware decoding. Use the -copy variant: plain v4l2m2m puts
# the video on an overlay that can't be rotated.
exec mpv \
  --profile=fast \
  --hwdec=v4l2m2m-copy \
  --panscan=1 \
  --video-rotate=270 \
  --really-quiet \
  --no-terminal \
  --fs \
  --loop-playlist \
  "$CHANNEL_DIR"
