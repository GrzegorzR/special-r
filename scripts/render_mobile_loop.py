"""Render the mobile loop variant of movie_1/scene_5_2 via the MCP generator.

Historically this script implemented the layout, movement, and ffmpeg
plumbing directly. Those primitives now live in `special_r.mcp` so this
file is a thin spec builder that wires them together and calls
`generator.render`. Output is written to `out/mcp/<name>/<name>.mp4`
plus the PNG frames under `out/mcp/<name>/frames/`.

Usage:
    python scripts/render_mobile_loop.py [name] [out_root]
"""

from __future__ import annotations

import sys

from special_r.mcp.generator import render
from special_r.mcp.schema import (
    AnimationSpec,
    IrregularScene52Layout,
    PostProcessSpec,
    RenderSpec,
    Scene1BordersPalette,
    Scene1ColorsetsPalette,
    SmoothTransition,
    XytWalk4DirMovement,
)


def build_mobile_loop_spec(name: str = "mobile_loop") -> AnimationSpec:
    return AnimationSpec(
        name=name,
        img_size=(1920, 1080),
        bg_color="#82808A",
        fps=60,
        height=13,
        scale=0.92,
        layout=IrregularScene52Layout(),
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        movement=XytWalk4DirMovement(twist=0.025, num_keyframes=8, phase="by_index"),
        transition=SmoothTransition(transition_time=0.75, slope_param=6.0),
        render=RenderSpec(
            target="mp4",
            post=PostProcessSpec(rotate_cw=1, zoom=1.25, crop=(1080, 1920)),
            crf=18,
            preset="medium",
        ),
    )


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "mobile_loop"
    out_root = sys.argv[2] if len(sys.argv) > 2 else None
    spec = build_mobile_loop_spec(name)
    result = render(spec, out_root=out_root)
    print(f"frames: {result.frames}  duration: {result.duration_s:.2f}s")
    print(f"frame_dir: {result.frame_dir}")
    print(f"output:    {result.output_path}")


if __name__ == "__main__":
    main()
