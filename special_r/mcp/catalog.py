"""Static catalogues returned by the `list_*` MCP tools.

Each catalogue entry is intentionally human-readable so an LLM agent
can enumerate options before composing an `AnimationSpec`. Keep these
lists in sync with the Literals in `schema.py`.
"""

from __future__ import annotations

from typing import TypedDict


class CatalogEntry(TypedDict):
    id: str
    description: str
    params: dict


LAYOUTS: list[CatalogEntry] = [
    {
        "id": "uniform_grid",
        "description": "Evenly spaced rows x cols grid of identical tiles inside a margin-padded canvas. Default is portrait 6x4.",
        "params": {
            "rows": "int 1..20 (default 6 for portrait)",
            "cols": "int 1..20 (default 4 for portrait)",
            "tile_size": "[w, h] pixels (default [195, 195])",
            "margin": "int px (default 100)",
        },
    },
    {
        "id": "irregular_scene_5_2",
        "description": "Hand-authored 20-tile layout from movie_1/scene_5_2 (2 big-vertical, 2 big-horizontal, 16 small).",
        "params": {},
    },
    {
        "id": "row",
        "description": "Single horizontal row of identical tiles at a chosen y. Default is 5 tiles at y=960 for portrait canvas.",
        "params": {
            "center_y": "int px (default 960 for portrait)",
            "count": "int 1..20 (default 5)",
            "spacing": "int px (default 260)",
            "tile_size": "[w, h] (default [195, 195])",
        },
    },
    {
        "id": "free",
        "description": "Fully hand-authored list of slots: each entry carries its own pos + size so clusters, mixed sizes, and arbitrary topologies (scene_3_2, scene_4, ...) can be expressed directly in JSON. Slot count is 1..128.",
        "params": {
            "slots": "list[{pos: [x, y], size: [w, h]}] 1..128",
        },
    },
]


PALETTES: list[CatalogEntry] = [
    {
        "id": "scene_1_colorsets",
        "description": "20-palette mix of cream/red/blue/black pairs used by movie_1/scene_1.",
        "params": {},
    },
    {
        "id": "named",
        "description": "Pick one of the pre-authored palettes in special_r.palettes.named.",
        "params": {
            "name": "one of: vienna_wom | vienna_strips | blue_crystal_vienna | schiele_1 | mech_keyboard | nikifor_1 | to_zdjecie | chinskie | colorset_little_sad_boy_aka_lsd",
        },
    },
    {
        "id": "gradient",
        "description": "Per-layer gradient interpolated in Color() space between two hex endpoints.",
        "params": {
            "start": "hex (default #FFFFFF)",
            "end": "hex (default #8C0303)",
            "reverse_per_pyramid": "bool (default false) - flip direction for every other pyramid",
        },
    },
    {
        "id": "single",
        "description": "One hex colour for every layer of every pyramid.",
        "params": {"color": "hex (default #8C0303)"},
    },
]


BORDERS: list[CatalogEntry] = [
    {
        "id": "scene_1_borders",
        "description": "Border colours mirroring movie_1/scene_1 (grey-to-black ramps, pure black, etc.).",
        "params": {},
    },
    {
        "id": "single",
        "description": "Single border hex for all layers.",
        "params": {"color": "hex (default #121717)"},
    },
    {
        "id": "gradient",
        "description": "Per-layer gradient border, interpolated in Color() space.",
        "params": {
            "start": "hex (default #121717)",
            "end": "hex (default #EBE6E6)",
        },
    },
    {
        "id": "match_fill",
        "description": "Each border layer inherits the fill-palette colour at the same layer, so no visible border ring is drawn (matches movie_1/scene_3's borders_colors=c look).",
        "params": {},
    },
]


MOVEMENTS: list[CatalogEntry] = [
    {
        "id": "static",
        "description": "No animation. Produces a single frame repeated for the cycle.",
        "params": {"num_keyframes": "must be 1"},
    },
    {
        "id": "xyt_walk_4dir",
        "description": "Top of each pyramid walks around its base via 4 rotated twists with rest states between. Base position is fixed.",
        "params": {
            "twist": "float 0..0.2 (default 0.025) - xyt magnitude before per-tile scaling",
            "num_keyframes": "int 4..16 (default 8, must be even)",
            "phase": "by_index | alternate | wave | none (default by_index)",
        },
    },
    {
        "id": "xyt_oscillate",
        "description": "Top oscillates +d <-> -d along the diagonal with rest states between.",
        "params": {
            "twist": "float 0..0.2 (default 0.025)",
            "num_keyframes": "int 4..16 (default 6)",
            "phase": "by_index | alternate | wave | none (default alternate)",
        },
    },
    {
        "id": "xyt_fixed_corner",
        "description": "Each tile's top holds ONE fixed corner for the whole cycle (assigned by slot.index % 4). Matches the movie_1/scene_3 'chuck' idiom where four pyramids in a cluster splay to four different corners. Pair with a FreeLayout whose slot order groups 4 consecutive slots per chuck. Twist is applied raw (no per-size scaling) so mixed-size clusters keep proportional lean.",
        "params": {
            "twist": "float 0..0.5 (default 0.04, scene_3_2 uses 0.4)",
            "num_keyframes": "int 2..8 (default 2) - [rest, corner] alternation",
        },
    },
    {
        "id": "pos_vertical",
        "description": "Translate each pyramid vertically around its home position (moves the whole stack).",
        "params": {
            "amplitude": "int 1..400 px (default 90)",
            "num_keyframes": "int 4..16 (default 6)",
            "phase": "by_index | alternate | wave | none (default wave)",
            "safe_margin": "int px (default 120) - clamp so pyramids don't clip the image edge",
        },
    },
    {
        "id": "grid_morph",
        "description": "Morph the whole composition between the root layout and 1..8 target layouts. Each target must yield the same slot count as the root layout.",
        "params": {
            "targets": "list[LayoutSpec] 1..8 - layouts to morph through (uniform_grid / irregular_scene_5_2 / row)",
            "hold_rest": "bool (default true) - pulse: home->t0->home->t1->...  vs  chain: home->t0->t1->...",
            "twist": "float 0..0.2 (default 0) - optional xyt kick at each target keyframe",
        },
    },
    {
        "id": "phase_field_orbit",
        "description": "Shared circular xyt orbit with a per-tile phase derived from (col, row) on a UniformGridLayout. Grid ripples diagonally; inspired by movie_1/scene_6.",
        "params": {
            "twist": "float 0..0.2 (default 0.025) - orbit radius",
            "num_keyframes": "int 4..24 (default 12) - samples around the circle",
            "wavelength_cols": "float 0..32 (default 4) - pi-units per column for phase",
            "wavelength_rows": "float 0..32 (default 8) - pi-units per row for phase",
            "clockwise": "bool (default false) - flips orbit direction",
        },
    },
    {
        "id": "row_size_breathing",
        "description": "Per-tile (w, h) pump with row-wise phase offset and optional column sign alternation. Inspired by movie_1/scene_5. Requires uniform_grid for best effect.",
        "params": {
            "amplitude_w": "int 1..200 px (default 40)",
            "amplitude_h": "int 1..200 px (default 40)",
            "num_keyframes": "int 4..16 (default 8)",
            "row_phase_offset": "float 0..4 (default 0.5) - pi-units between rows",
            "col_alternate": "bool (default true) - flip sign between neighbouring cols",
        },
    },
    {
        "id": "loop_then_morph",
        "description": "Run an inner per-tile loop for loop_cycles iterations, morph once via grid_morph, then run the loop again. Keyframes = 2*loop_cycles*inner_n + morph_n.",
        "params": {
            "loop": "LeafMovementSpec (static | xyt_walk_4dir | xyt_oscillate | pos_vertical | phase_field_orbit | row_size_breathing)",
            "morph": "GridMorphMovement - layout transition step",
            "loop_cycles": "int 1..8 (default 2) - loop repeats before and after the morph",
        },
    },
]


TRANSITIONS: list[CatalogEntry] = [
    {
        "id": "smooth",
        "description": "Clamped tanh S-curve; slope scales with 1/(t1-t0). Recommended for small transition_time. Raise slope_param for snappier transitions (more plateau at keyframes); lower for softer motion. Use `linear` for continuous-feel loops such as orbits.",
        "params": {
            "transition_time": "float s (default 0.75)",
            "slope_param": "float (default 3) - 6 is snappy (long plateau), 3 is balanced, 1-2 is very soft",
        },
    },
    {
        "id": "tanh",
        "description": "Legacy tanh (adds slope/dt inside tanh). Use transition_time >= 3 s or transitions collapse to instant.",
        "params": {
            "transition_time": "float s (default 3.0)",
            "slope_param": "float (default 6)",
        },
    },
    {
        "id": "linear",
        "description": "Piecewise-linear ramp between keyframes.",
        "params": {
            "transition_time": "float s (default 1.0)",
        },
    },
]


SIZE_PRESETS: list[CatalogEntry] = [
    {"id": "small", "description": "195 x 195 square tile.", "params": {"size": [195, 195]}},
    {
        "id": "big_vertical",
        "description": "195 x 395 tall tile (2x taller than small).",
        "params": {"size": [195, 395]},
    },
    {
        "id": "big_horizontal",
        "description": "395 x 195 wide tile (2x wider than small).",
        "params": {"size": [395, 195]},
    },
]


POST_TRANSFORMS: list[CatalogEntry] = [
    {
        "id": "rotate_cw",
        "description": "Rotate video clockwise by 90 degrees per step (0..3). Useful for portrait mobile output.",
        "params": {"rotate_cw": "int 0..3 (default 0)"},
    },
    {
        "id": "zoom",
        "description": "Scale the rotated frame up (>1) or down (<1); combine with crop to control final size.",
        "params": {"zoom": "float 0.1..10 (default 1.0)"},
    },
    {
        "id": "crop",
        "description": "Centre-crop to the given dimensions after zoom.",
        "params": {"crop": "[w, h] or null (default null)"},
    },
    {
        "id": "pingpong",
        "description": "Concatenate forward+reverse streams for a ping-pong loop. Doubles duration.",
        "params": {"pingpong": "bool (default false)"},
    },
]


PATTERNS: list[CatalogEntry] = [
    {
        "id": "loop_then_morph",
        "description": "Simple composition: one inner per-tile loop repeated, a single layout morph, then the same loop again. Use MovementSpec type 'loop_then_morph'. Good for single-beat 'loop -> transition -> loop' pieces.",
        "params": {
            "loop": "any leaf per-tile movement (xyt_walk_4dir / xyt_oscillate / phase_field_orbit / row_size_breathing / pos_vertical / static)",
            "morph": "grid_morph with a target layout of the same slot count as the home layout",
            "loop_cycles": "int 1..8 (default 2) - same on both sides of the morph",
        },
    },
    {
        "id": "phases",
        "description": "Top-level multi-phase timeline on AnimationSpec.phases. Each phase picks its own layout + movement + repeats; generator concatenates them into one cycle. All phases must yield the same slot count as the home layout (phase 0 / spec.layout). Use for 'loop -> morph -> different loop -> morph back' pieces.",
        "params": {
            "phases": "list[PhaseSpec] - ordered segments",
            "phase.layout": "optional LayoutSpec; null means inherit previous phase's layout",
            "phase.movement": "LeafMovementSpec (no nested loop_then_morph)",
            "phase.repeats": "int 1..16 (default 1)",
        },
    },
    {
        "id": "quartet_orbit",
        "description": "Four pyramids in a 2x2 bloc orbit in phase-locked quartets (diagonal neighbours in phase, cardinal neighbours in anti-phase). Inspired by movie_1/scene_2's ParametricCircle dance. Built from phase_field_orbit on a uniform_grid: set wavelength_cols=cols and wavelength_rows=rows to spread slots evenly around the circle. Use LinearTransition so orbits stay constant-speed.",
        "params": {
            "layout": "uniform_grid, rows=2 cols=2 (or any rows x cols for a field of quartets)",
            "movement": "phase_field_orbit with wavelength_cols=cols, wavelength_rows=rows, twist ~= 0.04, num_keyframes 16-24",
            "transition": "linear, transition_time 0.3..0.4",
        },
    },
    {
        "id": "chuck_walk",
        "description": "Dense field of four-way top-walks: many small tiles whose tops rotate through the four cardinal twists with interlocked phases, approximating the tiled 'chuck' idiom of movie_1/scene_3 (and scene_3_2 / scene_3_3). Built from xyt_walk_4dir on a dense uniform_grid. Use phase='wave' for a 4-phase quartet, phase='alternate' for a 2-phase diagonal split.",
        "params": {
            "layout": "uniform_grid, many rows x cols, small tile_size (150..180 px)",
            "movement": "xyt_walk_4dir with twist ~= 0.04-0.05, num_keyframes 8, phase='wave' or 'alternate'",
            "transition": "smooth, transition_time 0.4..0.6 (the rest frames are part of the rhythm)",
        },
    },
]


ALL_CATALOGUES: dict[str, list[CatalogEntry]] = {
    "layouts": LAYOUTS,
    "palettes": PALETTES,
    "borders": BORDERS,
    "movements": MOVEMENTS,
    "transitions": TRANSITIONS,
    "size_presets": SIZE_PRESETS,
    "post_transforms": POST_TRANSFORMS,
    "patterns": PATTERNS,
}
