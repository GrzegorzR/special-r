"""ffmpeg-based post-processing for rendered PNG sequences.

`encode_mp4` composes an ffmpeg filter chain from a `PostProcessSpec`
in a fixed order:

    transpose (rotate_cw)  ->  scale (zoom)  ->  crop  ->  pingpong

Each step is skipped when its field is the no-op default (rotate_cw=0,
zoom=1.0, crop=None, pingpong=False). The chain terminates with
`setsar=1,format=yuv420p` so every output is a playable baseline H.264
MP4 regardless of source aspect ratio.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from special_r.mcp.schema import PostProcessSpec


def _filter_chain(post: PostProcessSpec) -> str:
    parts: list[str] = []
    for _ in range(post.rotate_cw):
        parts.append("transpose=1")
    if post.zoom != 1.0:
        parts.append(f"scale=iw*{post.zoom}:ih*{post.zoom}:flags=lanczos")
    if post.crop is not None:
        cw, ch = post.crop
        parts.append(f"crop={cw}:{ch}")
    parts.append("setsar=1")
    parts.append("format=yuv420p")
    return ",".join(parts)


def _filter_complex_pingpong(post: PostProcessSpec) -> str:
    """Build a `-filter_complex` string that appends a reversed copy."""
    chain_parts: list[str] = []
    for _ in range(post.rotate_cw):
        chain_parts.append("transpose=1")
    if post.zoom != 1.0:
        chain_parts.append(f"scale=iw*{post.zoom}:ih*{post.zoom}:flags=lanczos")
    if post.crop is not None:
        cw, ch = post.crop
        chain_parts.append(f"crop={cw}:{ch}")
    chain_parts.append("setsar=1")
    chain = ",".join(chain_parts)
    return (
        f"[0:v]{chain},split=2[fwd][rev];"
        "[rev]reverse[rr];"
        "[fwd][rr]concat=n=2:v=1[out]"
    )


def _ensure_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe is None:
        raise RuntimeError("ffmpeg not found on PATH")
    return exe


def encode_mp4(
    frame_dir: str | Path,
    out_path: str | Path,
    fps: int,
    post: PostProcessSpec,
    *,
    crf: int = 18,
    preset: str = "medium",
    frame_pattern: str = "pym%04d.png",
) -> Path:
    """Encode `frame_dir/<frame_pattern>` to MP4 at `out_path`.

    Returns the resolved output path. Raises `subprocess.CalledProcessError`
    if ffmpeg exits non-zero.
    """
    ffmpeg = _ensure_ffmpeg()
    frame_dir = Path(frame_dir)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    common = [
        ffmpeg,
        "-y",
        "-r",
        str(fps),
        "-i",
        str(frame_dir / frame_pattern),
    ]
    encode = [
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-movflags",
        "+faststart",
        "-r",
        str(fps),
        str(out_path),
    ]

    if post.pingpong:
        cmd = common + [
            "-filter_complex",
            _filter_complex_pingpong(post),
            "-map",
            "[out]",
        ] + encode
    else:
        cmd = common + ["-vf", _filter_chain(post)] + encode

    subprocess.run(cmd, check=True, capture_output=True)
    return out_path
