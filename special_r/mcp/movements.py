"""Movement builders: per-pyramid keyframe cycles for `SmoothStatePym`.

Each builder returns a list (one dict per pyramid) shaped like:

    {
        "pos":   list[(x, y)]    of length num_keyframes,
        "xyt":   list[(xt, yt)]  of length num_keyframes,
        "scale": list[float]     of length num_keyframes,
        "size":  list[(w, h)]    of length num_keyframes,
    }

`StatePym` cycles through these via `itertools.cycle`, so any valid
cycle loops cleanly after `num_keyframes` state flips.

`phase` controls how per-tile keyframe offsets are distributed so
neighbouring tiles don't all move in sync.
"""

from __future__ import annotations

import math

from special_r.mcp.layouts import PyramidSlot, build_layout
from special_r.mcp.schema import (
    AnimationSpec,
    GridMorphMovement,
    LayoutSpec,
    LoopThenMorphMovement,
    MovementSpec,
    PhaseFieldOrbitMovement,
    PhaseSpec,
    PhaseStrategy,
    PosVerticalMovement,
    RowSizeBreathingMovement,
    StaticMovement,
    UniformGridLayout,
    XytFixedCornerMovement,
    XytOscillateMovement,
    XytWalk4DirMovement,
)


# Sign pattern per slot.index % 4, matching movie_1/scene_3 'new' xyt dict.
_FIXED_CORNER_SIGNS: tuple[tuple[int, int], ...] = (
    (-1, 1),
    (-1, -1),
    (1, 1),
    (1, -1),
)


# Reference tile dimension scene_1 twist values assume.
BASE_TILE = 195


def _scaled_twist(twist: tuple[float, float], size: tuple[int, int]) -> tuple[float, float]:
    """Shrink twist for non-square / oversized tiles so the top stays inside.

    `Pyramid.updates_rects` offsets every layer by `w * s_x` and `w * s_y`
    (both using `self.w`!), so with a big-horizontal tile (w=395, h=195)
    a twist tuned for a 195-tall tile pushes the top past the base. Scale
    by `min(BASE_TILE/w, BASE_TILE/h)` to keep the final top offset
    bounded regardless of size.
    """
    w, h = size
    factor = min(BASE_TILE / w, BASE_TILE / h)
    return (twist[0] * factor, twist[1] * factor)


def _rotate_twist_90(twist: tuple[float, float]) -> tuple[float, float]:
    dx, dy = twist
    return (-dy, dx)


def _phase_offset(index: int, num_keyframes: int, strategy: PhaseStrategy, step: int = 2) -> int:
    """Integer offset into a keyframe cycle for pyramid `index`."""
    if strategy == "none":
        return 0
    if strategy == "alternate":
        return (index % 2) * (num_keyframes // 2)
    if strategy == "wave":
        return (index * 3) % num_keyframes
    # by_index: step through one rest-to-rest pair per index
    return (index * step) % num_keyframes


def _rotate(seq: list, offset: int) -> list:
    if not seq:
        return seq
    off = offset % len(seq)
    return seq[off:] + seq[:off]


def _static(spec: StaticMovement, slots: list[PyramidSlot]) -> list[dict]:
    out: list[dict] = []
    for slot in slots:
        pos = slot.pos
        size = slot.size
        out.append(
            {
                "pos": [pos],
                "xyt": [(0.0, 0.0)],
                "scale": [None],  # filled in by generator with the spec's scale
                "size": [size],
            }
        )
    return out


def _xyt_walk_4dir(spec: XytWalk4DirMovement, slots: list[PyramidSlot]) -> list[dict]:
    n = spec.num_keyframes
    if n % 2:
        raise ValueError("xyt_walk_4dir requires an even num_keyframes")
    # interleave rest states with 4 rotated twists; pad rests if num_keyframes > 8
    seed_twist = (spec.twist, spec.twist)
    out: list[dict] = []
    for slot in slots:
        scaled = _scaled_twist(seed_twist, slot.size)
        d0 = scaled
        d1 = _rotate_twist_90(d0)
        d2 = _rotate_twist_90(d1)
        d3 = _rotate_twist_90(d2)

        base_xyt = [(0.0, 0.0), d0, (0.0, 0.0), d1, (0.0, 0.0), d2, (0.0, 0.0), d3]
        if n < len(base_xyt):
            # Drop trailing rotations but keep the leading rest so cycle starts rested.
            base_xyt = base_xyt[:n]
        elif n > len(base_xyt):
            pad = [(0.0, 0.0)] * (n - len(base_xyt))
            base_xyt = base_xyt + pad

        offset = _phase_offset(slot.index, n, spec.phase)
        out.append(
            {
                "pos": [slot.pos] * n,
                "xyt": _rotate(base_xyt, offset),
                "scale": [None] * n,
                "size": [slot.size] * n,
            }
        )
    return out


def _xyt_oscillate(spec: XytOscillateMovement, slots: list[PyramidSlot]) -> list[dict]:
    n = spec.num_keyframes
    out: list[dict] = []
    for slot in slots:
        scaled = _scaled_twist((spec.twist, spec.twist), slot.size)
        # rest, +d, rest, -d, ... padded to n
        base = []
        positive = True
        while len(base) < n:
            base.append((0.0, 0.0))
            if len(base) < n:
                base.append(scaled if positive else (-scaled[0], -scaled[1]))
                positive = not positive
        offset = _phase_offset(slot.index, n, spec.phase)
        out.append(
            {
                "pos": [slot.pos] * n,
                "xyt": _rotate(base, offset),
                "scale": [None] * n,
                "size": [slot.size] * n,
            }
        )
    return out


def _xyt_fixed_corner(
    spec: XytFixedCornerMovement, slots: list[PyramidSlot]
) -> list[dict]:
    n = spec.num_keyframes
    out: list[dict] = []
    for slot in slots:
        sx, sy = _FIXED_CORNER_SIGNS[slot.index % 4]
        # Raw twist (no _scaled_twist): lean stays proportional to tile width
        # across mixed-size clusters — matches scene_3_2's chuck idiom where
        # center (size=200) and outer (size=100) clusters both use twist=0.4.
        corner = (sx * spec.twist, sy * spec.twist)
        cycle: list[tuple[float, float]] = []
        for k in range(n):
            cycle.append((0.0, 0.0) if k % 2 == 0 else corner)
        out.append(
            {
                "pos": [slot.pos] * n,
                "xyt": cycle,
                "scale": [None] * n,
                "size": [slot.size] * n,
            }
        )
    return out


def _pos_vertical(
    spec: PosVerticalMovement, slots: list[PyramidSlot], img_size: tuple[int, int]
) -> list[dict]:
    n = spec.num_keyframes
    _, h_img = img_size
    margin = spec.safe_margin

    def clamp(y: float) -> float:
        return max(margin, min(h_img - margin, y))

    out: list[dict] = []
    for slot in slots:
        hx, hy = slot.pos
        up_y = int(clamp(hy - spec.amplitude))
        down_y = int(clamp(hy + spec.amplitude))
        home = (hx, hy)
        base_pos = [home, (hx, up_y), home, (hx, down_y)]
        # pad to n with rests at home
        while len(base_pos) < n:
            base_pos.append(home)
        base_pos = base_pos[:n]

        offset = _phase_offset(slot.index, n, spec.phase)
        out.append(
            {
                "pos": _rotate(base_pos, offset),
                "xyt": [(0.0, 0.0)] * n,
                "scale": [None] * n,
                "size": [slot.size] * n,
            }
        )
    return out


def _grid_rowcol(
    index: int, root_layout: LayoutSpec | None
) -> tuple[int, int] | None:
    """Return (col, row) if `root_layout` is a UniformGridLayout, else None."""
    if isinstance(root_layout, UniformGridLayout):
        cols = root_layout.cols
        return (index % cols, index // cols)
    return None


def _phase_field_orbit(
    spec: PhaseFieldOrbitMovement,
    slots: list[PyramidSlot],
    root_layout: LayoutSpec | None,
) -> list[dict]:
    n = spec.num_keyframes
    sign_y = -1.0 if spec.clockwise else 1.0
    out: list[dict] = []
    for slot in slots:
        scaled = _scaled_twist((spec.twist, spec.twist), slot.size)
        r_x, r_y = scaled

        rc = _grid_rowcol(slot.index, root_layout)
        if rc is not None:
            col, row = rc
            phase = math.pi * (
                col / spec.wavelength_cols + row / spec.wavelength_rows
            )
        else:
            # Fallback: walk phase along the slot index.
            phase = math.pi * slot.index / spec.wavelength_cols

        xyt_cycle: list[tuple[float, float]] = []
        for k in range(n):
            theta = 2.0 * math.pi * k / n + phase
            dx = r_x * math.cos(theta)
            dy = r_y * math.sin(theta) * sign_y
            xyt_cycle.append((dx, dy))

        out.append(
            {
                "pos": [slot.pos] * n,
                "xyt": xyt_cycle,
                "scale": [None] * n,
                "size": [slot.size] * n,
            }
        )
    return out


def _row_size_breathing(
    spec: RowSizeBreathingMovement,
    slots: list[PyramidSlot],
    root_layout: LayoutSpec | None,
) -> list[dict]:
    n = spec.num_keyframes
    out: list[dict] = []
    for slot in slots:
        home_w, home_h = slot.size
        rc = _grid_rowcol(slot.index, root_layout)
        if rc is not None:
            col, row = rc
        else:
            col, row = (slot.index, 0)

        row_phase = math.pi * spec.row_phase_offset * row
        col_sign = -1.0 if (spec.col_alternate and (col % 2 == 1)) else 1.0

        size_cycle: list[tuple[int, int]] = []
        for k in range(n):
            theta = 2.0 * math.pi * k / n + row_phase
            s = math.sin(theta) * col_sign
            w = int(round(home_w + spec.amplitude_w * s))
            h = int(round(home_h + spec.amplitude_h * s))
            size_cycle.append((max(1, w), max(1, h)))

        out.append(
            {
                "pos": [slot.pos] * n,
                "xyt": [(0.0, 0.0)] * n,
                "scale": [None] * n,
                "size": size_cycle,
            }
        )
    return out


def _grid_morph(
    spec: GridMorphMovement, slots: list[PyramidSlot], img_size: tuple[int, int]
) -> list[dict]:
    """Build pos/size keyframes by cycling through a list of target layouts.

    The root layout's slots are the "home" state; each target layout is
    built once here and must yield the same number of slots. Target
    layouts are slotted in parallel: target_i's k-th slot drives the
    k-th pyramid's k-th keyframe.
    """
    home_count = len(slots)
    target_slot_lists: list[list[PyramidSlot]] = []
    for target_layout in spec.targets:
        target_slots = build_layout(target_layout, img_size)
        if len(target_slots) != home_count:
            raise ValueError(
                f"grid_morph target yields {len(target_slots)} slots but home layout "
                f"has {home_count}; all layouts must match"
            )
        target_slot_lists.append(target_slots)

    out: list[dict] = []
    for i, slot in enumerate(slots):
        home_pos = slot.pos
        home_size = slot.size
        twist_kick = _scaled_twist((spec.twist, spec.twist), home_size) if spec.twist > 0 else (0.0, 0.0)

        pos_cycle: list[tuple[int, int]] = []
        size_cycle: list[tuple[int, int]] = []
        xyt_cycle: list[tuple[float, float]] = []

        if spec.hold_rest:
            # pulse: home, t0, home, t1, home, t2, ...
            for targets in target_slot_lists:
                pos_cycle.append(home_pos)
                size_cycle.append(home_size)
                xyt_cycle.append((0.0, 0.0))
                pos_cycle.append(targets[i].pos)
                size_cycle.append(targets[i].size)
                xyt_cycle.append(twist_kick)
        else:
            # chain: home, t0, t1, ..., tn
            pos_cycle.append(home_pos)
            size_cycle.append(home_size)
            xyt_cycle.append((0.0, 0.0))
            for targets in target_slot_lists:
                pos_cycle.append(targets[i].pos)
                size_cycle.append(targets[i].size)
                xyt_cycle.append(twist_kick)

        n = len(pos_cycle)
        out.append(
            {
                "pos": pos_cycle,
                "xyt": xyt_cycle,
                "scale": [None] * n,
                "size": size_cycle,
            }
        )
    return out


def _concat_states(parts: list[list[dict]]) -> list[dict]:
    """Concat per-pyramid keyframes across several state-lists.

    All parts must have the same length (number of pyramids). Each
    pyramid's pos/xyt/scale/size lists are extended in order.
    """
    if not parts:
        return []
    n_pyms = len(parts[0])
    for p in parts[1:]:
        if len(p) != n_pyms:
            raise ValueError(
                f"state-list length mismatch during concat: {len(p)} vs {n_pyms}"
            )
    out: list[dict] = []
    for i in range(n_pyms):
        pos: list = []
        xyt: list = []
        scale: list = []
        size: list = []
        for part in parts:
            pos.extend(part[i]["pos"])
            xyt.extend(part[i]["xyt"])
            scale.extend(part[i]["scale"])
            size.extend(part[i]["size"])
        out.append({"pos": pos, "xyt": xyt, "scale": scale, "size": size})
    return out


def _loop_then_morph(
    spec: LoopThenMorphMovement,
    slots: list[PyramidSlot],
    img_size: tuple[int, int],
    root_layout: LayoutSpec | None,
) -> list[dict]:
    inner = build_states(spec.loop, slots, img_size, root_layout)
    morph = build_states(spec.morph, slots, img_size, root_layout)
    parts: list[list[dict]] = []
    parts.extend([inner] * spec.loop_cycles)
    parts.append(morph)
    parts.extend([inner] * spec.loop_cycles)
    return _concat_states(parts)


def build_states(
    spec: MovementSpec,
    slots: list[PyramidSlot],
    img_size: tuple[int, int],
    root_layout: LayoutSpec | None = None,
) -> list[dict]:
    """Dispatch to the concrete movement builder.

    `root_layout` is the layout that produced `slots`; required for
    movements that derive per-tile (row, col) (phase-field orbit and
    row-size breathing).
    """
    if isinstance(spec, StaticMovement):
        return _static(spec, slots)
    if isinstance(spec, XytWalk4DirMovement):
        return _xyt_walk_4dir(spec, slots)
    if isinstance(spec, XytOscillateMovement):
        return _xyt_oscillate(spec, slots)
    if isinstance(spec, XytFixedCornerMovement):
        return _xyt_fixed_corner(spec, slots)
    if isinstance(spec, PosVerticalMovement):
        return _pos_vertical(spec, slots, img_size)
    if isinstance(spec, PhaseFieldOrbitMovement):
        return _phase_field_orbit(spec, slots, root_layout)
    if isinstance(spec, RowSizeBreathingMovement):
        return _row_size_breathing(spec, slots, root_layout)
    if isinstance(spec, GridMorphMovement):
        return _grid_morph(spec, slots, img_size)
    if isinstance(spec, LoopThenMorphMovement):
        return _loop_then_morph(spec, slots, img_size, root_layout)
    raise ValueError(f"unknown movement spec: {type(spec).__name__}")


def num_keyframes(spec: MovementSpec) -> int:
    """Return the cycle length (number of keyframes) for a movement spec."""
    if isinstance(spec, GridMorphMovement):
        # hold_rest: 2 keyframes per target (home + target), otherwise 1 home + N targets.
        if spec.hold_rest:
            return 2 * len(spec.targets)
        return 1 + len(spec.targets)
    if isinstance(spec, LoopThenMorphMovement):
        inner_n = num_keyframes(spec.loop)
        morph_n = num_keyframes(spec.morph)
        return 2 * spec.loop_cycles * inner_n + morph_n
    return spec.num_keyframes


def build_timeline(
    spec: AnimationSpec,
) -> tuple[list[PyramidSlot], list[dict], int]:
    """Build a concatenated keyframe timeline for `spec.phases`.

    Returns `(home_slots, states_list, total_keyframes)`:

    - `home_slots` is the layout of phase 0 (the "home" layout). These
      drive palette building and initial pyramid state.
    - `states_list` is one keyframe cycle (length `total_keyframes`)
      concatenating each phase's keyframes respecting `repeats`.
    - `total_keyframes` is the cycle length in keyframes.

    Raises `ValueError` if any phase's layout yields a different slot
    count than the home layout.
    """
    if not spec.phases:
        raise ValueError("build_timeline called without phases set")

    # Phase 0 layout: explicit phase layout > spec.layout.
    first_layout: LayoutSpec = spec.phases[0].layout or spec.layout
    home_slots = build_layout(first_layout, spec.img_size)
    home_count = len(home_slots)

    parts: list[list[dict]] = []
    total_keyframes = 0

    current_layout: LayoutSpec = first_layout
    for i, phase in enumerate(spec.phases):
        phase_layout: LayoutSpec = phase.layout if phase.layout is not None else current_layout
        phase_slots = build_layout(phase_layout, spec.img_size)
        if len(phase_slots) != home_count:
            raise ValueError(
                f"phase {i} layout yields {len(phase_slots)} slots but home "
                f"layout has {home_count}; all phases must match"
            )
        phase_states = build_states(phase.movement, phase_slots, spec.img_size, phase_layout)
        per_phase_n = num_keyframes(phase.movement)
        for _ in range(phase.repeats):
            parts.append(phase_states)
            total_keyframes += per_phase_n
        current_layout = phase_layout

    states_list = _concat_states(parts)
    return home_slots, states_list, total_keyframes
