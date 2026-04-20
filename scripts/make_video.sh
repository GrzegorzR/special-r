#!/usr/bin/env bash
# Assemble a directory of pym0000.png frames into an MP4.
# Usage: scripts/make_video.sh <frames_dir> <output.mp4> [bitrate]
set -euo pipefail

if [ "$#" -lt 2 ]; then
    echo "usage: $0 <frames_dir> <output.mp4> [bitrate]" >&2
    exit 1
fi

frames_dir="$1"
output="$2"
bitrate="${3:-15000k}"

ffmpeg -r 60 -i "${frames_dir}/pym%04d.png" -vcodec mpeg4 -y -b "${bitrate}" "${output}"
