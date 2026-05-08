# MCP Agent Guide — `special-r` Pyramid Animations

A short, opinionated guide for LLM agents driving the `special-r` MCP
server. Every tool and every keyword below is discoverable at runtime
via `describe_spec` + `list_*`. This doc distills the decisions you
have to make into a handful of tables and three ready-to-render
recipes.

## What you're driving

A scene = a grid of **pyramids** (stacked border rects). Each pyramid
has a home position, a home size, a colour palette, and a cycle of
keyframe states (pos / xyt / scale / size). `SmoothStatePym` tweens
between successive states so the motion loops cleanly.

All configuration comes from a single JSON object — `AnimationSpec` —
passed to `render_scene(spec)` or `preview_frame(spec, frame_index)`.
`describe_spec()` returns its full JSON Schema; unions are all
discriminated by a `type` field.

## Canonical output

Unless the user asks otherwise, produce **portrait 1080x1920 @ 60 fps,
6-12 s loop**. These are the defaults on `AnimationSpec`; you only
need to override fields you want to change.

| Knob | Default | Notes |
| --- | --- | --- |
| `img_size` | `[1080, 1920]` | Portrait. Use `[1920, 1080]` + `render.post.rotate_cw=1` only when the user asks for legacy landscape-sourced pieces. |
| `fps` | `60` | Keep unless the user explicitly requests lower. |
| `height` | `13` | Layers per pyramid. 9-13 works well. |
| `scale` | `0.92` | Per-layer shrink factor. Stay in `0.85..0.95`. |
| `transition.transition_time` | `0.75 s` (smooth) | Total cycle = `num_keyframes * transition_time`. Adjust to hit your target duration. |
| `transition.slope_param` | `3.0` (smooth) | Higher = snappier motion with longer "rest" plateau at each keyframe. See Smoothness tuning below. |

## Two authoring idioms

Use the **simple form** when the piece is one loop with a single
transition; reach for the **timeline** when the loop and/or layout
changes more than once.

| Idiom | Spec field | When to use |
| --- | --- | --- |
| Single loop | `spec.movement = <leaf>` | Pure loop, no layout change. |
| Loop -> morph -> loop | `spec.movement = loop_then_morph` | "Run this loop a couple times, transition to another grid, run the same loop again." |
| Full timeline | `spec.phases = [PhaseSpec, ...]` | Multiple loops, different layouts, arbitrary ordering. |

When `spec.phases` is set it **overrides** `spec.movement`. `spec.layout`
is still used as the phase-0 default (when `phases[0].layout` is null).

### Slot-count rule

Every target layout in a `grid_morph` — and every `phases[i].layout` —
MUST yield the same number of pyramids as the home layout. If you
morph a 6x4 grid you can only morph to layouts that also give 24
slots (e.g. 8x3, 12x2, or a hand-crafted `irregular_scene_5_2`). The
generator raises `ValueError: ... must match` if this is violated.

## Pick a loop

All leaf per-tile movements, in increasing "activity" order:

| Movement | Feel | Best layout |
| --- | --- | --- |
| `static` | Single frame, no motion. | Anything. Useful as a phase "hold". |
| `pos_vertical` | Whole pyramids bob up/down. | `uniform_grid`, `row`. |
| `xyt_oscillate` | Tops wobble diagonally, +d <-> -d. | Any. |
| `xyt_walk_4dir` | Tops step around the base (four cardinal-ish directions). | Any; scene_1 default. |
| `phase_field_orbit` | Tops orbit in a phase-offset ripple across the grid. | `uniform_grid` (required for the ripple). |
| `row_size_breathing` | Tiles pump wider/taller, one row after the next. | `uniform_grid`. |

`grid_morph` is technically a leaf movement but it's a **layout
transition**, not a loop. Never use it alone unless you explicitly want
pulses between layouts; usually it belongs inside `loop_then_morph` or
a `phases` entry.

For two higher-level compositional idioms (quartet orbits and
corner-walk "chucks" tiled across the canvas), see "Composition
idioms from movie_1" below.

Hard rules for leaf loops:

- `xyt_walk_4dir.num_keyframes` must be even (4, 6, 8, ...).
- `xyt_oscillate.num_keyframes` must be even.
- Keep `twist <= 0.05` for any `xyt_*` / orbit movement; bigger values
  push the top outside the base for non-square tiles even after the
  built-in `_scaled_twist` compensation.
- `row_size_breathing.amplitude_{w,h}` should stay below `tile_size /
  2` so tiles don't invert.

### Smoothness tuning (important)

The tween between keyframes decides how the motion *feels*. If the
animation looks like it "stops at every keyframe", the S-curve is too
sharp:

| Transition | When to use |
| --- | --- |
| `linear` | **Continuous motion** — `phase_field_orbit`, `row_size_breathing`, any curve you sampled into keyframes. Constant velocity, no plateau at keyframes. |
| `smooth`, `slope_param=3` (default) | Balanced ease-in-out. Good for `xyt_walk_4dir` / `xyt_oscillate` where the rests are part of the rhythm. |
| `smooth`, `slope_param=6` | Snappy motion with a long hold at each keyframe. Use only when you explicitly want a "rest" feel. |

Rule of thumb: **if your movement samples a continuous loop (orbit,
breathing, any sine), use `linear`**. If your movement alternates
rest-and-action keyframes (walks, oscillations), use `smooth` with the
default `slope_param=3`.

Example (set on the spec):

```json
"transition": {"type": "linear", "transition_time": 0.4}
```

## Pick a layout

| Layout | Slot count | When |
| --- | --- | --- |
| `uniform_grid` | `rows * cols` | The workhorse. Required root for phase-field orbit and row-size breathing. |
| `row` | `count` | Single line of tiles; best horizontal on a portrait canvas. |
| `irregular_scene_5_2` | `20` | Hand-authored mix of big + small tiles; drop-in for `movie_1/scene_5_2` vibe. Fixed. |

Portrait-friendly `uniform_grid` shapes: **6x4, 8x3, 5x4, 8x4**. Pick
one and make every morph target / phase layout match its slot count.

## Recipes

### 1. Vertical phase-field orbit on a 6x4 grid

```json
{
  "name": "orbit_ripple",
  "img_size": [1080, 1920],
  "bg_color": "#0E0E14",
  "fps": 60,
  "height": 11,
  "scale": 0.9,
  "layout": {"type": "uniform_grid", "rows": 6, "cols": 4, "tile_size": [195, 195], "margin": 120},
  "palette": {"type": "scene_1_colorsets"},
  "borders": {"type": "scene_1_borders"},
  "movement": {
    "type": "phase_field_orbit",
    "twist": 0.035,
    "num_keyframes": 24,
    "wavelength_cols": 3.0,
    "wavelength_rows": 6.0,
    "clockwise": false
  },
  "transition": {"type": "linear", "transition_time": 0.35},
  "render": {"target": "mp4", "crf": 18, "preset": "medium"}
}
```

Cycle = `24 * 0.35 ≈ 8.4 s` at 60 fps (504 frames). `linear` keeps the
tops moving at constant speed around the circle — no S-curve plateau.

### 2. Row-size breathing, then morph to a transposed grid

Use `loop_then_morph` — it keeps the loop tight and hides the morph
between two runs of the breathing cycle.

```json
{
  "name": "breathe_morph",
  "img_size": [1080, 1920],
  "fps": 60,
  "height": 9,
  "scale": 0.88,
  "layout": {"type": "uniform_grid", "rows": 8, "cols": 3, "tile_size": [180, 180], "margin": 100},
  "palette": {"type": "named", "name": "schiele_1"},
  "borders": {"type": "single", "color": "#0B0B0F"},
  "movement": {
    "type": "loop_then_morph",
    "loop": {
      "type": "row_size_breathing",
      "amplitude_w": 40,
      "amplitude_h": 40,
      "num_keyframes": 10,
      "row_phase_offset": 0.5,
      "col_alternate": true
    },
    "morph": {
      "type": "grid_morph",
      "targets": [
        {"type": "uniform_grid", "rows": 6, "cols": 4, "tile_size": [195, 195], "margin": 120}
      ],
      "hold_rest": false,
      "twist": 0.015
    },
    "loop_cycles": 2
  },
  "transition": {"type": "smooth", "transition_time": 0.5},
  "render": {"target": "mp4"}
}
```

Total keyframes = `2 * 2 * 10 + 2 = 42`. At `transition_time=0.5` that's
21 s; halve the `transition_time` or drop `loop_cycles` to 1 for a
tighter version.

### 3. Full phases timeline

Three loops plus two morphs, all on the same 24-slot footprint:

```json
{
  "name": "phases_trip",
  "img_size": [1080, 1920],
  "fps": 60,
  "height": 11,
  "scale": 0.9,
  "layout": {"type": "uniform_grid", "rows": 6, "cols": 4, "tile_size": [195, 195], "margin": 120},
  "palette": {"type": "scene_1_colorsets"},
  "borders": {"type": "scene_1_borders"},
  "transition": {"type": "smooth", "transition_time": 0.5},
  "render": {"target": "mp4"},
  "phases": [
    {
      "layout": {"type": "uniform_grid", "rows": 6, "cols": 4, "tile_size": [195, 195], "margin": 120},
      "movement": {
        "type": "phase_field_orbit",
        "twist": 0.03,
        "num_keyframes": 12,
        "wavelength_cols": 3.0,
        "wavelength_rows": 6.0
      },
      "repeats": 2
    },
    {
      "movement": {
        "type": "grid_morph",
        "targets": [
          {"type": "uniform_grid", "rows": 8, "cols": 3, "tile_size": [180, 180], "margin": 100}
        ],
        "hold_rest": false,
        "twist": 0.015
      },
      "repeats": 1
    },
    {
      "layout": {"type": "uniform_grid", "rows": 8, "cols": 3, "tile_size": [180, 180], "margin": 100},
      "movement": {
        "type": "row_size_breathing",
        "amplitude_w": 35,
        "amplitude_h": 35,
        "num_keyframes": 10,
        "row_phase_offset": 0.5,
        "col_alternate": true
      },
      "repeats": 2
    },
    {
      "movement": {
        "type": "grid_morph",
        "targets": [
          {"type": "uniform_grid", "rows": 6, "cols": 4, "tile_size": [195, 195], "margin": 120}
        ],
        "hold_rest": false,
        "twist": 0.015
      },
      "repeats": 1
    }
  ]
}
```

## Composition idioms from `movie_1`

Beyond single-loop or loop-then-morph pieces, two idioms from the
original `movie_1` scenes are worth keeping in the compositional
toolbox. They sit on top of the primitives above — no new `type` is
required.

### Quartet orbit (inspired by `movie_1/scene_2`)

Four pyramids arranged in a 2x2 bloc around a shared centre, with each
tile's top tracing a circular orbit and the **phases interlocked**:
diagonal neighbours in phase, cardinal neighbours in anti-phase. The
original scene uses four `ParametricCircle` trajectories with flipped
`direction` + `phase`; in MCP the same effect falls out of
`phase_field_orbit` on a 2x2 `uniform_grid` when wavelengths are tuned
so the four tiles land on four evenly-spaced phases.

Tuning rule: for a `rows x cols` uniform grid, set
`wavelength_cols = cols` and `wavelength_rows = rows` to get phase =
`pi*(col/cols + row/rows)`. On a 2x2 grid this yields phases
`{0, pi/2, pi/2, pi}` — the canonical quartet dance.

```json
{
  "name": "quartet_orbit",
  "img_size": [1080, 1920],
  "bg_color": "#0B1020",
  "fps": 60,
  "height": 13,
  "scale": 0.92,
  "layout": {"type": "uniform_grid", "rows": 2, "cols": 2, "tile_size": [350, 350], "margin": 180},
  "palette": {"type": "named", "name": "blue_crystal_vienna"},
  "borders": {"type": "single", "color": "#081018"},
  "movement": {
    "type": "phase_field_orbit",
    "twist": 0.04,
    "num_keyframes": 24,
    "wavelength_cols": 2.0,
    "wavelength_rows": 2.0,
    "clockwise": false
  },
  "transition": {"type": "linear", "transition_time": 0.35}
}
```

Scaling up: a 4x4 or 6x4 grid with the same tuning gives a grid of
quartets that breathe together diagonally. Keep `transition=linear`
so the orbits stay constant-speed.

### Corner-walk "chuck" (inspired by `movie_1/scene_3`)

The scene_3 "chuck" is four pyramids at nearly the same anchor whose
tops trace a **mirrored rectangular path** around the shared base
centre: each of the four tops visits its own corner before returning
home. scene_3_2 and scene_3_3 tile this chuck across the canvas to
get a dense field of interlocked top-walks.

The closest first-class primitive is `xyt_walk_4dir` on a small
uniform grid: the four cardinal twists approximate the "visit a
corner then rest" rhythm, and `phase="wave"` spreads the four tiles
across four different rotations — one top on each side at any given
moment. Raise `twist` a touch (0.04-0.05) so the corners read
clearly.

```json
{
  "name": "chuck_walk_portrait",
  "img_size": [1080, 1920],
  "bg_color": "#181822",
  "fps": 60,
  "height": 11,
  "scale": 0.9,
  "layout": {"type": "uniform_grid", "rows": 8, "cols": 4, "tile_size": [160, 160], "margin": 100},
  "palette": {"type": "named", "name": "chinskie"},
  "borders": {"type": "single", "color": "#0B0B0F"},
  "movement": {
    "type": "xyt_walk_4dir",
    "twist": 0.045,
    "num_keyframes": 8,
    "phase": "wave"
  },
  "transition": {"type": "smooth", "transition_time": 0.5}
}
```

Notes:

- Small `tile_size` (150-180 px) with many rows is what gives the
  dense "tiled chucks" feel of scene_3_3 on a portrait canvas.
- Use `phase="wave"` for the quartet feel; `phase="alternate"` gives a
  diagonal-split look closer to scene_3_2.
- Keep `SmoothTransition` (default `slope_param=3`) so the rest
  frames between corners are visible — that rest-action-rest rhythm
  is the whole point of the idiom.

### Chained idioms

Both idioms compose with `loop_then_morph` / `phases` exactly like
the leaf movements in the "Pick a loop" table. A good 2-beat piece:
quartet-orbit 2x2 -> morph to 4x4 -> corner-walk chuck -> morph back.

## Hard rules (re-listed, please re-check)

1. `img_size` defaults portrait. Only override when the user explicitly
   asks for landscape or when rendering legacy landscape specs.
2. Slot counts must match across `grid_morph.targets` AND across every
   `PhaseSpec.layout` — the home layout is the reference.
3. `num_keyframes` must be even for `xyt_walk_4dir` and `xyt_oscillate`.
4. `twist <= 0.05` for all xyt-like movements (`xyt_walk_4dir`,
   `xyt_oscillate`, `phase_field_orbit`, and the optional `twist` on
   `grid_morph`).
5. `phase_field_orbit` and `row_size_breathing` need a
   `uniform_grid` root layout (or phase layout) to derive per-tile row
   and column. They fall back to `slot.index` on `row` /
   `irregular_scene_5_2`, which degrades the intended pattern.
6. `loop_then_morph.loop` is a LEAF loop movement. Do not nest
   `grid_morph` or another `loop_then_morph` in it.
7. `PhaseSpec.movement` is a leaf movement (including `grid_morph`),
   NOT a composition. To chain loops, emit more phases.
8. Use `linear` transition for continuous-motion movements
   (`phase_field_orbit`, `row_size_breathing`). Use `smooth` with default
   `slope_param=3` for rest-interleaved movements (`xyt_walk_4dir`,
   `xyt_oscillate`). Avoid `slope_param >= 6` unless you explicitly
   want a visible "hold" at every keyframe.

## Common errors and fixes

- `ValueError: grid_morph target yields N slots but home layout has M`
  -> the `targets` entry has the wrong `rows * cols` (or `count`). Pick
  a layout whose slot count equals the home layout's.
- `ValueError: phase i layout yields N slots but home layout has M`
  -> same rule, applied to `phases[i].layout`.
- `xyt_walk_4dir requires an even num_keyframes`
  -> set `num_keyframes` to 4, 6, 8, ...
- Loop looks mushy / no visible motion
  -> `transition_time` is too long relative to the twist amplitude.
  Drop `transition_time` to 0.35..0.6 s or raise `twist`.
- Motion "stops at every keyframe" (staccato orbits, choppy breathing)
  -> you're using `smooth` with a high `slope_param` on a continuous
  loop. Switch the transition to `linear` (or drop `slope_param` to
  2-3) and, if needed, bump `num_keyframes` to 16-24 for tighter arcs.
- Frame count blows up for `phases`
  -> remember total keyframes = sum of `num_keyframes(phase.movement) *
  phase.repeats`. Shrink `repeats` or reduce per-phase `num_keyframes`.

## Exploration checklist (what to call first)

Before composing a new spec, prime yourself with:

1. `describe_spec()` — canonical JSON Schema.
2. `list_layouts()` / `list_movements()` / `list_transitions()` —
   concrete options with parameters and defaults.
3. `list_patterns()` — the `loop_then_morph` movement and the
   `phases` timeline idioms.
4. `preview_frame(spec, frame_index=0)` — quick PNG sanity check
   before the full `render_scene(spec)` pass.
