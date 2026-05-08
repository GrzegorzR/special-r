"""Pydantic v2 models for the MCP pyramid-scene spec.

The root model is `AnimationSpec`. Each substructure (layout, palette,
movement, transition, render) is a discriminated union on a `type` tag
so the JSON Schema emitted for MCP tool inputs is self-documenting.

Design notes:

- All spec objects are immutable (`frozen=True`) where practical so
  the same spec can be safely echoed back in `RenderResult`.
- Hex colours are accepted either as `#RRGGBB` strings or as 3-tuples
  of ints; stored normalised as `#RRGGBB` uppercase.
- Sizes are `(w, h)` tuples throughout, matching the rest of the
  codebase. `img_size` defaults to the landscape canvas used in
  `movie_1` (1920 x 1080).
"""

from __future__ import annotations

import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator


HEX_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")


def _normalise_hex(value: str) -> str:
    """Return `#RRGGBB` uppercase; raises if the string is not 6 hex chars."""
    if not HEX_RE.match(value):
        raise ValueError(f"invalid hex colour: {value!r}")
    s = value.lstrip("#")
    return "#" + s.upper()


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=False)


# ---------------------------------------------------------------------------
# Layouts
# ---------------------------------------------------------------------------


class UniformGridLayout(_Base):
    """Evenly spaced grid of identical tiles inside a margin-padded canvas."""

    type: Literal["uniform_grid"] = "uniform_grid"
    rows: int = Field(6, ge=1, le=20)
    cols: int = Field(4, ge=1, le=20)
    tile_size: tuple[int, int] = (195, 195)
    margin: int = Field(100, ge=0)


class IrregularScene52Layout(_Base):
    """Hand-authored 20-tile layout matching `movie_1/scene_5_2`."""

    type: Literal["irregular_scene_5_2"] = "irregular_scene_5_2"


class RowLayout(_Base):
    """Single horizontal row of `count` tiles at `center_y`."""

    type: Literal["row"] = "row"
    center_y: int = Field(960, ge=0)
    count: int = Field(5, ge=1, le=20)
    spacing: int = Field(260, ge=0)
    tile_size: tuple[int, int] = (195, 195)


class FreeSlot(_Base):
    """One tile in a `FreeLayout`: explicit position + size."""

    pos: tuple[int, int]
    size: tuple[int, int]


class FreeLayout(_Base):
    """Fully hand-authored list of slots.

    Each entry in `slots` becomes one pyramid with its own `pos` and
    `size`, so the same spec can express scene_3_2's 5-cluster layout,
    scene_4's growing-size grid, or any other non-uniform arrangement.
    Slot order is preserved as the `index` used for palette cycling and
    phase-by-index movements.
    """

    type: Literal["free"] = "free"
    slots: list[FreeSlot] = Field(default_factory=list, min_length=1, max_length=128)


LayoutSpec = Annotated[
    Union[UniformGridLayout, IrregularScene52Layout, RowLayout, FreeLayout],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------


class NamedPalette(_Base):
    """Use one of the named palettes in `special_r.palettes.named`.

    The palette is cycled by index across pyramids. Per-pyramid colour
    *lists* are built by repeating the selected palette colour `height`
    times, or by returning the named palette directly when its length
    matches `height`.
    """

    type: Literal["named"] = "named"
    name: Literal[
        "vienna_wom",
        "vienna_strips",
        "blue_crystal_vienna",
        "schiele_1",
        "mech_keyboard",
        "nikifor_1",
        "to_zdjecie",
        "chinskie",
        "colorset_little_sad_boy_aka_lsd",
    ] = "vienna_wom"


class GradientPalette(_Base):
    """Hex gradient interpolated in `colour.Color` space."""

    type: Literal["gradient"] = "gradient"
    start: str = "#FFFFFF"
    end: str = "#8C0303"
    reverse_per_pyramid: bool = False

    @field_validator("start", "end")
    @classmethod
    def _check_hex(cls, v: str) -> str:
        return _normalise_hex(v)


class Scene1ColorsetsPalette(_Base):
    """The 20-colour cream/red/blue/black mix used in `movie_1/scene_1`."""

    type: Literal["scene_1_colorsets"] = "scene_1_colorsets"


class SingleColorPalette(_Base):
    """Single hex colour for every layer of every pyramid."""

    type: Literal["single"] = "single"
    color: str = "#8C0303"

    @field_validator("color")
    @classmethod
    def _check_hex(cls, v: str) -> str:
        return _normalise_hex(v)


PaletteSpec = Annotated[
    Union[NamedPalette, GradientPalette, Scene1ColorsetsPalette, SingleColorPalette],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Border colours (parallel to PaletteSpec but produces border colour lists)
# ---------------------------------------------------------------------------


class Scene1BordersPalette(_Base):
    """The 20-border-colour mix used in `movie_1/scene_1`."""

    type: Literal["scene_1_borders"] = "scene_1_borders"


class SingleBorderPalette(_Base):
    """Single hex colour for every border layer."""

    type: Literal["single"] = "single"
    color: str = "#121717"

    @field_validator("color")
    @classmethod
    def _check_hex(cls, v: str) -> str:
        return _normalise_hex(v)


class GradientBorderPalette(_Base):
    """Hex gradient border colour-list, interpolated per layer."""

    type: Literal["gradient"] = "gradient"
    start: str = "#121717"
    end: str = "#EBE6E6"

    @field_validator("start", "end")
    @classmethod
    def _check_hex(cls, v: str) -> str:
        return _normalise_hex(v)


class MatchFillBorder(_Base):
    """Each border layer inherits the same colour as the fill palette at that layer.

    Equivalent to `borders_colors=colors` in the original `movie_1/scene_3*`
    compositions, which is how those scenes get a borderless look: each
    layer's border is flush with its own fill so no dark ring shows.
    """

    type: Literal["match_fill"] = "match_fill"


BorderSpec = Annotated[
    Union[Scene1BordersPalette, SingleBorderPalette, GradientBorderPalette, MatchFillBorder],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Movements
# ---------------------------------------------------------------------------


PhaseStrategy = Literal["by_index", "alternate", "wave", "none"]


class StaticMovement(_Base):
    """No animation; every pyramid stays at rest. Produces a static frame."""

    type: Literal["static"] = "static"
    num_keyframes: int = Field(1, ge=1, le=1)


class XytWalk4DirMovement(_Base):
    """Walk the top of each pyramid around its base via 4 rotated twists.

    Cycle: `[rest, d, rest, rot90(d), rest, rot180(d), rest, rot270(d)]`.
    `twist` is the native |xyt| magnitude (in [0, 1]); big tiles are
    scaled down inside `movements.py` to keep the top inside the base.
    """

    type: Literal["xyt_walk_4dir"] = "xyt_walk_4dir"
    twist: float = Field(0.025, gt=0, le=0.2)
    num_keyframes: int = Field(8, ge=4, le=16)
    phase: PhaseStrategy = "by_index"


class XytOscillateMovement(_Base):
    """Oscillate the top between `+d` and `-d` with rest states between."""

    type: Literal["xyt_oscillate"] = "xyt_oscillate"
    twist: float = Field(0.025, gt=0, le=0.2)
    num_keyframes: int = Field(6, ge=4, le=16)
    phase: PhaseStrategy = "alternate"


class XytFixedCornerMovement(_Base):
    """Each tile's top holds one fixed corner, chosen by its index mod 4.

    Unlike `xyt_walk_4dir` (every tile visits all 4 corners in sequence),
    every tile is locked to a single corner for the whole cycle. The four
    assignments (slot.index % 4) are:

    - 0 -> (-twist, +twist)
    - 1 -> (-twist, -twist)
    - 2 -> (+twist, +twist)
    - 3 -> (+twist, -twist)

    which exactly matches the `scene_3 / scene_3_2 'new'` chuck idiom
    where four pyramids in a 2x2 cluster splay to four different corners.
    Layout slot order must therefore group 4 consecutive slots per chuck.

    Cycle shape at `num_keyframes=2`: `[rest, corner]`. Longer even cycles
    keep alternating rest/corner so the tile visits its assigned corner
    multiple times per loop.
    """

    type: Literal["xyt_fixed_corner"] = "xyt_fixed_corner"
    twist: float = Field(0.04, gt=0, le=0.5)
    num_keyframes: int = Field(2, ge=2, le=8)


class PosVerticalMovement(_Base):
    """Translate each pyramid vertically around its home position."""

    type: Literal["pos_vertical"] = "pos_vertical"
    amplitude: int = Field(90, gt=0, le=400)
    num_keyframes: int = Field(6, ge=4, le=16)
    phase: PhaseStrategy = "wave"
    safe_margin: int = Field(120, ge=0)


class PhaseFieldOrbitMovement(_Base):
    """Shared circular xyt orbit with a per-tile phase field on a grid.

    Each tile's top traces a circle of radius `twist` around the base; the
    phase of that orbit is derived from the tile's `(col, row)` position
    on the root `UniformGridLayout` as
    `phase = pi * (col / wavelength_cols + row / wavelength_rows)`. The
    grid therefore "ripples" diagonally. For irregular / row layouts the
    phase falls back to `slot.index` so the effect degrades gracefully.

    Inspired by `movie_1/scene_6.get_pyms_scene_6`.
    """

    type: Literal["phase_field_orbit"] = "phase_field_orbit"
    twist: float = Field(0.025, gt=0, le=0.2)
    num_keyframes: int = Field(12, ge=4, le=24)
    wavelength_cols: float = Field(4.0, gt=0, le=32.0)
    wavelength_rows: float = Field(8.0, gt=0, le=32.0)
    clockwise: bool = False


class RowSizeBreathingMovement(_Base):
    """Per-tile (w, h) pump with a row-wise phase offset and column alternation.

    Base size stays fixed; `size` keyframes ride a sine wave around the
    home size. The row determines the phase, so rows "breathe" one after
    the other; `col_alternate=True` flips the sign between neighbouring
    columns so even/odd tiles inflate at opposite times. Requires a
    `UniformGridLayout` root for the row/col derivation — falls back to
    `slot.index` for other layouts.

    Inspired by `movie_1/scene_5.get_pyms_scene_5 / get_row`.
    """

    type: Literal["row_size_breathing"] = "row_size_breathing"
    amplitude_w: int = Field(40, gt=0, le=200)
    amplitude_h: int = Field(40, gt=0, le=200)
    num_keyframes: int = Field(8, ge=4, le=16)
    row_phase_offset: float = Field(0.5, ge=0, le=4.0)
    col_alternate: bool = True


class GridMorphMovement(_Base):
    """Morph the whole composition between several grid layouts.

    Every layout in `targets` is built at scene-construction time; each
    layout MUST yield the same number of slots as the root `spec.layout`
    (the home grid) so per-pyramid `pos` and `size` keyframes stay
    aligned. Cycle shape depends on `hold_rest`:

    - `hold_rest=True` (default, "pulse"):
          home -> t0 -> home -> t1 -> home -> t2 -> ...
      Every other keyframe is the home grid, so the composition breathes.
    - `hold_rest=False` ("chain"):
          home -> t0 -> t1 -> t2 -> ... -> home
      The composition flows directly from one target grid to the next.

    Optional `twist` adds a small xyt kick at each target keyframe so
    morphs aren't pure translation. `size` from each target layout is
    applied verbatim so targets can reshape tiles, not only move them.
    """

    type: Literal["grid_morph"] = "grid_morph"
    targets: list["LayoutSpec"] = Field(default_factory=list, min_length=1, max_length=8)
    hold_rest: bool = True
    twist: float = Field(0.0, ge=0, le=0.2)


# Per-tile loop primitives; do not morph layout, do not nest.
LoopMovementSpec = Annotated[
    Union[
        StaticMovement,
        XytWalk4DirMovement,
        XytOscillateMovement,
        XytFixedCornerMovement,
        PosVerticalMovement,
        PhaseFieldOrbitMovement,
        RowSizeBreathingMovement,
    ],
    Field(discriminator="type"),
]


class LoopThenMorphMovement(_Base):
    """Run a per-tile `loop` for `loop_cycles` iterations, morph once, then loop again.

    Concatenates keyframes per pyramid as
    `loop.keyframes * loop_cycles  +  morph.keyframes  +  loop.keyframes * loop_cycles`.
    Home position and size are inherited from `spec.layout`; `morph.targets`
    must keep the slot count in sync with the root layout (same rule as
    `GridMorphMovement`). Inner `loop` is restricted to leaf per-tile
    motion (no `grid_morph`, no nested `loop_then_morph`).
    """

    type: Literal["loop_then_morph"] = "loop_then_morph"
    loop: LoopMovementSpec
    morph: GridMorphMovement
    loop_cycles: int = Field(2, ge=1, le=8)


# Leaf = anything that maps a root layout + palette to keyframes directly.
# Includes GridMorph (it's not a composition: it doesn't nest a MovementSpec).
LeafMovementSpec = Annotated[
    Union[
        StaticMovement,
        XytWalk4DirMovement,
        XytOscillateMovement,
        XytFixedCornerMovement,
        PosVerticalMovement,
        PhaseFieldOrbitMovement,
        RowSizeBreathingMovement,
        GridMorphMovement,
    ],
    Field(discriminator="type"),
]


MovementSpec = Annotated[
    Union[
        StaticMovement,
        XytWalk4DirMovement,
        XytOscillateMovement,
        XytFixedCornerMovement,
        PosVerticalMovement,
        PhaseFieldOrbitMovement,
        RowSizeBreathingMovement,
        GridMorphMovement,
        LoopThenMorphMovement,
    ],
    Field(discriminator="type"),
]


class PhaseSpec(_Base):
    """One segment of an `AnimationSpec.phases` timeline.

    A phase overrides `spec.layout` / `spec.movement` for its slice of
    the cycle. `layout=None` means "inherit the previous phase's layout"
    (or `spec.layout` for phase 0). `movement` is a leaf movement (no
    `LoopThenMorph` nesting at phase level; compose by listing multiple
    phases instead). `repeats` multiplies the keyframe count for this
    phase without re-authoring it.
    """

    type: Literal["phase"] = "phase"
    layout: "LayoutSpec | None" = None
    movement: LeafMovementSpec
    repeats: int = Field(1, ge=1, le=16)


# ---------------------------------------------------------------------------
# Transitions
# ---------------------------------------------------------------------------


class SmoothTransition(_Base):
    """tanh S-curve, clamped: scales slope_param by 1/(t1-t0).

    `slope_param` controls the S-curve steepness. Higher values make the
    motion snappier (most of the change packed around the midpoint) but
    give longer near-zero-velocity plateaus at each keyframe, which read
    as "pauses". Default `3.0` matches the rest of the codebase
    (`movie_2/*`) and keeps plateaus short enough for continuous-feel
    loops. For truly constant-velocity motion (orbits, size breathing)
    use `LinearTransition` instead.
    """

    type: Literal["smooth"] = "smooth"
    transition_time: float = Field(0.75, gt=0, le=30)
    slope_param: float = Field(3.0, gt=0, le=30)


class TanhTransition(_Base):
    """Legacy tanh: adds slope_param/dt inside tanh (see transitions.py)."""

    type: Literal["tanh"] = "tanh"
    transition_time: float = Field(3.0, gt=0, le=30)
    slope_param: float = Field(6.0, gt=0, le=30)


class LinearTransition(_Base):
    """Piecewise-linear ramp between keyframes."""

    type: Literal["linear"] = "linear"
    transition_time: float = Field(1.0, gt=0, le=30)


TransitionSpec = Annotated[
    Union[SmoothTransition, TanhTransition, LinearTransition],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Render / post-process
# ---------------------------------------------------------------------------


RenderTarget = Literal["mp4", "png_sequence", "mp4+png"]


class PostProcessSpec(_Base):
    """Optional ffmpeg post-process filter chain, composed in fixed order.

    Composition order: rotate_cw -> zoom -> crop -> pingpong. Any field
    left at its no-op default is skipped.
    """

    rotate_cw: int = Field(0, ge=0, le=3)  # 0,1,2,3 = 0 / 90 / 180 / 270 degrees CW
    zoom: float = Field(1.0, ge=0.1, le=10.0)
    crop: tuple[int, int] | None = None  # (w, h) after zoom
    pingpong: bool = False


class RenderSpec(_Base):
    target: RenderTarget = "mp4"
    post: PostProcessSpec = Field(default_factory=PostProcessSpec)
    crf: int = Field(18, ge=0, le=51)
    preset: Literal["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower"] = "medium"


# ---------------------------------------------------------------------------
# Root spec
# ---------------------------------------------------------------------------


class AnimationSpec(_Base):
    """Top-level spec an LLM agent submits to `render_scene`.

    Fields drive a 1-object-per-tile `SmoothStatePym` scene:

    - `layout` decides *where* tiles sit and *what size* they are.
    - `palette` / `borders` decide colours per tile layer.
    - `movement` builds per-tile keyframe cycles (pos / xyt / size / scale).
    - `transition` selects the tween function between keyframes.
    - `render` controls encoding + mobile-friendly post-processing.

    The cycle length in sim seconds is derived from the movement +
    transition specs as `movement.num_keyframes *
    transition.transition_time`. Frame count is `fps * cycle_seconds`.
    The achieved `duration_s` is returned in `RenderResult`.
    """

    name: str = Field("scene", min_length=1, max_length=64)
    img_size: tuple[int, int] = (1080, 1920)
    bg_color: str = "#82808A"
    fps: int = Field(60, ge=1, le=240)
    height: int = Field(13, ge=1, le=50)
    scale: float = Field(0.92, gt=0, lt=1)

    layout: LayoutSpec = Field(default_factory=UniformGridLayout)
    palette: PaletteSpec = Field(default_factory=Scene1ColorsetsPalette)
    borders: BorderSpec = Field(default_factory=Scene1BordersPalette)
    movement: MovementSpec = Field(default_factory=XytWalk4DirMovement)
    transition: TransitionSpec = Field(default_factory=SmoothTransition)
    render: RenderSpec = Field(default_factory=RenderSpec)
    phases: list[PhaseSpec] | None = Field(
        default=None,
        description=(
            "Optional multi-phase timeline. When set, overrides `movement`; "
            "`layout` is still used as the phase-0 default. Each phase's "
            "layout MUST yield the same slot count as the root layout."
        ),
    )

    @field_validator("bg_color")
    @classmethod
    def _check_bg(cls, v: str) -> str:
        return _normalise_hex(v)


class RenderResult(_Base):
    """What `render_scene` returns to the agent."""

    output_path: str
    frame_dir: str
    frames: int
    duration_s: float
    img_size: tuple[int, int]
    fps: int
    spec_echo: AnimationSpec


def animation_spec_json_schema() -> dict:
    """Return the JSON Schema for `AnimationSpec`, for `describe_spec`."""
    return AnimationSpec.model_json_schema()
