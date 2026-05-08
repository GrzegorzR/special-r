"""Video and animated-image encoding: MP4 / GIF / WebP from frame sequences.

All three steps use `ffmpeg-python` (preferred over `ffmpy` for the
keyword-argument surface). `gif2webp` must be on PATH for `gif_to_webp`.
"""
from __future__ import annotations

import os
import subprocess

import ffmpeg


def frames_to_mp4(imgs_dir: str, out_file: str, fps: int = 60,
                  bitrate: str = "15M") -> None:
    """Encode a directory of PNG frames into an MP4 at `fps`."""
    (
        ffmpeg
        .input(f"{imgs_dir}/*.png", pattern_type="glob", framerate=fps)
        .output(out_file, video_bitrate=bitrate)
        .overwrite_output()
        .run()
    )


def mp4_to_gif(in_file: str, out_file: str, fps: int = 15,
               scale: int = 250) -> None:
    """Convert MP4 to GIF using a split-palette filter for decent colors."""
    vf = (f"fps={fps},scale={scale}:-1,split[s0][s1];"
          "[s0]palettegen[p];[s1][p]paletteuse")
    (
        ffmpeg
        .input(in_file)
        .output(out_file, vf=vf)
        .overwrite_output()
        .run()
    )


def gif_to_webp(in_file: str, out_file: str) -> None:
    """Convert GIF to animated WebP. Shells out to `gif2webp`."""
    subprocess.run(["gif2webp", in_file, "-o", out_file], check=True)


def _main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(
        prog="python -m special_r.io.video",
        description="Frame-sequence/MP4/GIF/WebP conversions.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("frames-to-mp4")
    p1.add_argument("imgs_dir")
    p1.add_argument("out_file")
    p1.add_argument("--fps", type=int, default=60)
    p1.add_argument("--bitrate", default="15M")

    p2 = sub.add_parser("mp4-to-gif")
    p2.add_argument("in_file")
    p2.add_argument("out_file")
    p2.add_argument("--fps", type=int, default=15)
    p2.add_argument("--scale", type=int, default=250)

    p3 = sub.add_parser("gif-to-webp")
    p3.add_argument("in_file")
    p3.add_argument("out_file")

    args = parser.parse_args(argv)
    if args.cmd == "frames-to-mp4":
        frames_to_mp4(args.imgs_dir, args.out_file, args.fps, args.bitrate)
    elif args.cmd == "mp4-to-gif":
        mp4_to_gif(args.in_file, args.out_file, args.fps, args.scale)
    elif args.cmd == "gif-to-webp":
        gif_to_webp(args.in_file, args.out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
