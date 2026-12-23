#!/usr/bin/env bash
# Stage 1: minimal channel loop — no IPC, no state, no overlay
CHANNEL_DIR="${1:-$HOME/videos/channels/01_lofi}"

# Videos must be prepared with `tools/cabletv.py crop`: already cropped, and turned for the
# sideways screen. That lets the Zero W put hardware-decoded frames straight on the screen;
# it is too slow to rotate them at this size.
#   --drm-*: video on the bottom layer, mpv's own drawing (the channel banner) on top. With
#            mpv's default order the video disappears after the first frame.
exec mpv \
  --profile=fast \
  --hwdec=v4l2m2m \
  --drm-draw-plane=overlay \
  --drm-drmprime-video-plane=primary \
  --really-quiet \
  --no-terminal \
  --fs \
  --loop-playlist \
  "$CHANNEL_DIR"
