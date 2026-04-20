#!/usr/bin/env bash
# Assemble a directory of pym0000.png frames into an MP4.
# Usage: scripts/make_video.sh <frames_dir> <output.mp4> [bitrate]
ffmpeg -r 60 -i pym%04d.png -vcodec mpeg4 -y -b 15000k  pym_3.mp4
ffmpeg -r 60 -i 5/6/%04d.png -vcodec mpeg4 -y -b 64000k  5_6.mp4
