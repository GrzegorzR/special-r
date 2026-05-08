"""Render orchestrator: turn an `AnimationSpec` into PNG frames + MP4.

Pipeline:

    spec -> layout slots -> palettes + borders
         -> per-slot keyframe dicts (movements)
         -> SelectableStatePym instances with the spec's tween
         -> Scene.animate writes PNG frames
         -> postprocess.encode_mp4 (optional)

Cycle length is derived as `movement.num_keyframes *
transition.transition_time`. Frame count = `round(fps * cycle_seconds)`,
`dt = 1 / fps` so every displayed frame is a new simulation step.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from special_r.Scene import Scene
from special_r.mcp.layouts import PyramidSlot, build_layout
from special_r.mcp.movements import build_states, build_timeline, num_keyframes
from special_r.mcp.palettes import build_border_palettes, build_palettes
from special_r.mcp.postprocess import encode_mp4
from special_r.mcp.pyramids import (
    SelectableStatePym,
    TweenFactory,
    legacy_tanh_tween,
    linear_tween,
    smooth_tween,
)
from special_r.mcp.schema import (
    AnimationSpec,
    LinearTransition,
    RenderResult,
    SmoothTransition,
    TanhTransition,
    TransitionSpec,
)


DEFAULT_OUT_ROOT = Path("out/mcp")


@dataclass
class _BuiltScene:
    scene: Scene
    frames_num: int
    dt: float
    cycle_seconds: float


def _tween_factory(transition: TransitionSpec) -> TweenFactory:
    if isinstance(transition, SmoothTransition):
        return smooth_tween
    if isinstance(transition, LinearTransition):
        return linear_tween
    if isinstance(transition, TanhTransition):
        return legacy_tanh_tween
    raise ValueError(f"unknown transition spec: {type(transition).__name__}")


def _fill_scale(states: list[dict], scale: float) -> None:
    """Replace `None` scale placeholders with the spec's uniform scale."""
    for entry in states:
        entry["scale"] = [scale if s is None else s for s in entry["scale"]]


def _build_pyramids(
    spec: AnimationSpec,
    slots: list[PyramidSlot],
    states_list: list[dict],
    tween: TweenFactory,
) -> list[SelectableStatePym]:
    palettes = build_palettes(spec.palette, len(slots), spec.height)
    borders = build_border_palettes(
        spec.borders, len(slots), spec.height, fill_palettes=palettes
    )
    transition_time = spec.transition.transition_time

    pyms: list[SelectableStatePym] = []
    for slot, states, colors, border_colors in zip(slots, states_list, palettes, borders):
        p = SelectableStatePym(
            states,
            transition_time,
            spec.height,
            colors,
            borders_colors=border_colors,
        )
        p.set_tween(tween)
        pyms.append(p)
    return pyms


def _phases_total_keyframes(spec: AnimationSpec) -> int:
    """Sum of `num_keyframes(phase.movement) * phase.repeats` across phases."""
    assert spec.phases is not None
    total = 0
    for phase in spec.phases:
        total += num_keyframes(phase.movement) * phase.repeats
    return total


def _derive_timing(spec: AnimationSpec, total_keyframes: int | None = None) -> tuple[int, float, float]:
    """Return `(frames_num, dt, cycle_seconds)` for the spec."""
    if total_keyframes is None:
        if spec.phases:
            total_keyframes = _phases_total_keyframes(spec)
        else:
            total_keyframes = num_keyframes(spec.movement)
    cycle_seconds = total_keyframes * spec.transition.transition_time
    dt = 1.0 / spec.fps
    frames_num = max(1, round(spec.fps * cycle_seconds))
    return frames_num, dt, cycle_seconds


def build_scene(spec: AnimationSpec) -> _BuiltScene:
    """Build the `Scene` and timing for a spec without running it."""
    if spec.phases:
        slots, states_list, total_kf = build_timeline(spec)
    else:
        slots = build_layout(spec.layout, spec.img_size)
        states_list = build_states(spec.movement, slots, spec.img_size, spec.layout)
        total_kf = num_keyframes(spec.movement)

    _fill_scale(states_list, spec.scale)
    tween = _tween_factory(spec.transition)
    pyms = _build_pyramids(spec, slots, states_list, tween)

    scene = Scene(pyms, img_size=spec.img_size, bg_color=spec.bg_color)
    frames_num, dt, cycle_seconds = _derive_timing(spec, total_kf)
    return _BuiltScene(scene=scene, frames_num=frames_num, dt=dt, cycle_seconds=cycle_seconds)


def _frames_output_dir(out_root: Path, name: str) -> Path:
    return out_root / name / "frames"


def _mp4_output_path(out_root: Path, name: str) -> Path:
    return out_root / name / f"{name}.mp4"


def render(
    spec: AnimationSpec,
    out_root: Path | str | None = None,
    *,
    clear_frames: bool = True,
) -> RenderResult:
    """Render the full animation described by `spec`.

    Layout:
        out_root/<spec.name>/frames/pym####.png
        out_root/<spec.name>/<spec.name>.mp4
    """
    root = Path(out_root) if out_root is not None else DEFAULT_OUT_ROOT
    frame_dir = _frames_output_dir(root, spec.name)

    if clear_frames and frame_dir.exists():
        shutil.rmtree(frame_dir)
    frame_dir.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    built = build_scene(spec)
    built.scene.animate(
        built.dt, output_dir=str(frame_dir), save_range=(0, built.frames_num)
    )

    mp4_path: Path | None = None
    if spec.render.target in ("mp4", "mp4+png"):
        mp4_path = encode_mp4(
            frame_dir=frame_dir,
            out_path=_mp4_output_path(root, spec.name),
            fps=spec.fps,
            post=spec.render.post,
            crf=spec.render.crf,
            preset=spec.render.preset,
        )

    if spec.render.target == "png_sequence":
        output_path = str(frame_dir)
    else:
        output_path = str(mp4_path) if mp4_path else str(frame_dir)

    if spec.render.target == "mp4" and not mp4_path:
        raise RuntimeError("mp4 encoding failed unexpectedly")

    return RenderResult(
        output_path=output_path,
        frame_dir=str(frame_dir),
        frames=built.frames_num,
        duration_s=built.cycle_seconds,
        img_size=spec.img_size,
        fps=spec.fps,
        spec_echo=spec,
    )


def render_single_frame(
    spec: AnimationSpec,
    frame_index: int = 0,
    out_root: Path | str | None = None,
) -> Path:
    """Render a single frame from `spec`, useful for cheap previews.

    Returns the absolute path to the produced PNG.
    """
    if frame_index < 0:
        raise ValueError("frame_index must be non-negative")

    root = Path(out_root) if out_root is not None else DEFAULT_OUT_ROOT
    frame_dir = root / spec.name / "preview"
    if frame_dir.exists():
        shutil.rmtree(frame_dir)
    frame_dir.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    built = build_scene(spec)
    end = max(1, frame_index + 1)
    built.scene.animate(built.dt, output_dir=str(frame_dir), save_range=(0, end))
    produced = frame_dir / f"pym{frame_index:04d}.png"
    if not produced.exists():
        raise RuntimeError(f"frame {frame_index} was not produced at {produced}")
    return produced
