"""End-to-end generator tests using the `png_sequence` target.

`png_sequence` avoids ffmpeg so these tests stay fast and hermetic.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from special_r.mcp.generator import build_scene, render, render_single_frame
from special_r.mcp.schema import (
    AnimationSpec,
    GridMorphMovement,
    PhaseSpec,
    PostProcessSpec,
    RenderSpec,
    RowLayout,
    Scene1BordersPalette,
    SingleColorPalette,
    SmoothTransition,
    StaticMovement,
    UniformGridLayout,
    XytWalk4DirMovement,
)


def _tiny_spec(name: str, tmp_path_name: str | None = None) -> AnimationSpec:
    return AnimationSpec(
        name=name,
        img_size=(400, 400),
        bg_color="#202030",
        fps=30,
        height=5,
        scale=0.9,
        layout=UniformGridLayout(rows=2, cols=2, tile_size=(100, 100), margin=60),
        palette=SingleColorPalette(color="#FFAA00"),
        borders=Scene1BordersPalette(),
        movement=XytWalk4DirMovement(twist=0.03, num_keyframes=4, phase="none"),
        transition=SmoothTransition(transition_time=0.2),
        render=RenderSpec(target="png_sequence", post=PostProcessSpec()),
    )


def test_build_scene_timing(tmp_path: Path):
    spec = _tiny_spec("build_timing")
    built = build_scene(spec)
    # num_keyframes (4) * transition_time (0.2) = 0.8s; 30fps -> 24 frames.
    assert built.frames_num == 24
    assert abs(built.dt - 1.0 / 30) < 1e-9
    assert abs(built.cycle_seconds - 0.8) < 1e-9
    assert len(built.scene.objects) == 4


def test_render_png_sequence_produces_expected_frame_count(tmp_path: Path):
    spec = _tiny_spec("e2e_png")
    result = render(spec, out_root=tmp_path)
    frame_dir = Path(result.frame_dir)
    assert frame_dir.is_dir()
    pngs = sorted(frame_dir.glob("pym*.png"))
    assert len(pngs) == result.frames == 24
    assert result.duration_s == 0.8
    assert result.output_path == str(frame_dir)
    assert result.fps == 30
    assert result.img_size == (400, 400)


def test_preview_frame_matches_first_rendered_frame(tmp_path: Path):
    spec = _tiny_spec("preview_only")
    preview = render_single_frame(spec, frame_index=0, out_root=tmp_path)
    assert preview.is_file()
    assert preview.name == "pym0000.png"


def test_default_spec_is_vertical_and_builds():
    spec = AnimationSpec(
        name="portrait_default",
        render=RenderSpec(target="png_sequence"),
    )
    assert spec.img_size == (1080, 1920)
    # UniformGridLayout default is 6x4 = 24 tiles
    built = build_scene(spec)
    assert len(built.scene.objects) == 24


def test_phases_timeline_concatenates_and_respects_repeats(tmp_path: Path):
    home = UniformGridLayout(rows=2, cols=2, tile_size=(80, 80), margin=60)
    target = UniformGridLayout(rows=2, cols=2, tile_size=(60, 60), margin=120)

    spec = AnimationSpec(
        name="phases_concat",
        img_size=(400, 400),
        bg_color="#202030",
        fps=30,
        height=4,
        scale=0.9,
        layout=home,
        palette=SingleColorPalette(color="#FFAA00"),
        borders=Scene1BordersPalette(),
        transition=SmoothTransition(transition_time=0.2),
        render=RenderSpec(target="png_sequence"),
        phases=[
            PhaseSpec(
                movement=XytWalk4DirMovement(twist=0.02, num_keyframes=4, phase="none"),
                repeats=2,
            ),
            PhaseSpec(
                movement=GridMorphMovement(targets=[target], hold_rest=True),
                repeats=1,
            ),
            PhaseSpec(
                movement=StaticMovement(num_keyframes=1),
                repeats=3,
            ),
        ],
    )
    built = build_scene(spec)
    # total keyframes = 2*4 + 2 + 3*1 = 13; cycle = 13 * 0.2 = 2.6s; 30fps => 78 frames.
    assert abs(built.cycle_seconds - 2.6) < 1e-9
    assert built.frames_num == 78
    assert len(built.scene.objects) == 4


def test_phases_reject_slot_count_mismatch():
    home = UniformGridLayout(rows=2, cols=3)  # 6 slots
    spec = AnimationSpec(
        name="phases_bad",
        layout=home,
        render=RenderSpec(target="png_sequence"),
        phases=[
            PhaseSpec(movement=StaticMovement(num_keyframes=1)),
            PhaseSpec(
                layout=RowLayout(count=7),  # 7 slots != 6
                movement=StaticMovement(num_keyframes=1),
            ),
        ],
    )
    with pytest.raises(ValueError, match="must match"):
        build_scene(spec)
