# `special-r` — Repository Description

## TL;DR

`special-r` is a personal/experimental Python library for generating
2D animations of rotating geometric shapes. It produces animations as
either:

- a sequence of PNG frames (rendered with `pygame` to an off-screen
  `Surface`, later assembled into MP4/GIF with `ffmpeg`), or
- a single SVG/PNG image rendered with `drawSvg` (used by movies 3 & 4
  and by `svg/`), or
- a live `pygame` window for interactive viewing.

The project is essentially a collection of:

1. a small **animation engine** (`Scene` + `BasicRect` family),
2. a **pyramid / nested-rect compositor** (`Pyramid`, `PyramidMoving`,
   `StatePym`),
3. an **SVG primitive layer** (`Element`, `Transformation`, `Motif`)
   used to compose rotational symmetry images,
4. several **movie projects** (`movie_1` … `movie_5`) that consume the
   above to render specific videos,
5. a **vendored in-game graphical console** (`utils/game_console.py`,
   ~1500 LOC — pulled in from a third-party project), and
6. a pile of throwaway experiments in `examples/`, `Simulator.py`,
   `cmd_testing.py`, etc.

There are **no tests**, no `pyproject.toml` / `setup.py`, no
`requirements.txt`, no CI, and only a 2-line `README.md`. The README
describes the project as: *"Lib made to ease creating animation with
rotating shapes."*

---

## Tech stack & external dependencies

Inferred from imports (no manifest exists):

| Dependency        | Used for                                        |
| ----------------- | ----------------------------------------------- |
| `pygame` (+`gfxdraw`, `freetype`) | raster rendering, event loop, fonts |
| `numpy`           | vector math, vertex arrays, rotation matrices   |
| `colour`          | colour interpolation / hex conversion           |
| `drawSvg`         | SVG generation (movie_3, movie_4, `svg/`)       |
| `pyaxidraw`       | pen-plotter output (`svg/svg_draw.py`)          |
| `xmltodict`       | parsing Adobe palette XML (`utils/colorsets`)   |
| `ffmpeg-python`, `ffmpy` | mp4/gif assembly (`utils/gif_generation`) |
| `imageio`, `Pillow` | gif assembly (`utils/gif_utils`)              |
| `matplotlib`      | debugging transition functions                  |
| `scipy.misc.derivative` | used in `mvp_scene.py` (deprecated API)   |
| `planar`          | `Vec2`/`Affine` in `movie_4/short_2*.py`        |

External assets:

- `data/colors.xml` — Adobe palette file
- `data/nikifor.jpg` — reference image (~440 KB)
- `fonts/` — 9 mono / display fonts used by `ConsoleScene` and SVG text

`example_ffmpeg.sh` shows the manual frames→video step:

```sh
ffmpeg -r 60 -i pym%04d.png -vcodec mpeg4 -y -b 15000k pym_3.mp4
```

---

## Top-level layout

```
special-r/
├── README.md                ← 2 lines
├── .gitignore               ← Python boilerplate
├── cmd_testing.py           ← stdlib turtle/cmd shell experiment (orphaned)
├── example_ffmpeg.sh        ← ffmpeg one-liner cheat-sheet
├── data/                    ← colour palette + reference image
├── fonts/                   ← bitmap & vector fonts
└── special_r/               ← actual package (no metadata)
    ├── __init__.py          ← empty
    ├── Shape.py             ← 4 lines, syntax error: `class Motif()` (no body)
    ├── Scene.py             ← pygame animation loop
    ├── BasicRect.py         ← rotating rectangle primitive
    ├── BorderRect.py        ← rect-in-rect (border via two BasicRects)
    ├── PinRect.py           ← BasicRect + pin/unpin physics
    ├── LoopRect.py          ← PinRect that auto-toggles state on rotation
    ├── RectStrange.py       ← older / parallel rotating-rect impl (debug-y)
    ├── CrazySaw.py          ← spring-driven rect with __main__ demo
    ├── Simulator.py         ← brute-force search for "good" pin/unpin moments
    ├── ConsoleScene.py      ← Scene variant with in-game console + Pyramid demo
    ├── bazgroly.py          ← 8-line scratch file ("bazgroły" = scribbles)
    ├── pyramid/             ← nested rectangle stacks (the visual centerpiece)
    ├── svg/                 ← drawSvg wrappers for symmetry/rosette images
    ├── utils/               ← colours, parametric funs, gif/mp4, vendored console
    ├── examples/            ← scattered demo scenes (some imported by movies)
    ├── movie_1/             ← scenes 1–6 + movie_full.py orchestrator
    ├── movie_2/             ← rhombus-fractal scenes + nested objects file
    ├── movie_3/             ← single SVG scene_2.py
    ├── movie_4/             ← short_2/short_3 + numbered scratch files 1.py..6.py
    └── movie_5/             ← only an empty __init__.py
```

---

## Module-by-module description

### Animation engine

#### `special_r/Scene.py`
- `Scene(objects, img_size, bg_color)` runs a pygame loop, advances each
  object's `update(dt)`, calls `draw(screen)`, and either displays
  on-screen or writes `pym{0000}.png` to `output_dir`.
- `animate(dt, output_dir, fps, save_range)` is the workhorse;
  `save_range` defaults to `(0, 100000)` and the loop relies on
  `self.c > save_range[1]` to exit.
- `SceneBackground` is a thin subclass that `blit`s an image instead
  of a flat colour.
- The duck-typed object protocol is just `update(dt)` + `draw(surface)`.

#### `special_r/BasicRect.py`
- A rectangle that rotates around an external pivot `(xp, yp)` using a
  hand-rolled 3×3 affine matrix. Vertices are stored as `numpy` arrays.
- Supports linear velocity `v`, acceleration `a`, angular velocity
  `vr`, angular acceleration `ar`, gravity direction, and a damping
  factor (`rotation_fraction`).
- Drawn with `pygame.gfxdraw.filled_polygon` + AA outline.

#### `special_r/BorderRect.py`
- Two `BasicRect`s — a slightly smaller "fill" inside a larger
  "border". Used heavily by the pyramid layers.

#### `special_r/PinRect.py`
- Adds `pinned` boolean, `pin()` / `unpin()` semantics, and a sin-based
  pendulum-like restoring torque while pinned.
- Drawing has a pile of dead, commented-out debug primitives.

#### `special_r/LoopRect.py`
- A `PinRect` that flips between pinned/unpinned automatically when
  the rotation angle reaches a target, then mirrors the gravity.
- Has stray `print(...)` calls, no `unpin()`/`pin()` defined locally
  (uses the `BasicRect`-level methods that don't exist there — would
  crash if exercised).

#### `special_r/RectStrange.py`
- An earlier, standalone rotating-rect implementation that predates
  `BasicRect`'s clean version. Keeps debug `print`s, draws velocity
  vectors and pivot circles, and has its own `__main__` demo.

#### `special_r/CrazySaw.py`
- A `BasicRect` that oscillates around an origin using a spring force
  and modulates colour from velocity. Self-contained `__main__` saves
  frames to a hard-coded `gif_3/` directory.

#### `special_r/Simulator.py`
- `SimulatorUnpin` / `SimulatorPin` brute-force search the angle at
  which to unpin a `BasicRect` so that its trajectory passes near a
  target point. Used (manually) to author scripted demos.

#### `special_r/ConsoleScene.py`
- Variant of `Scene` that overlays a vendored `Game-Console` widget
  (toggle with F12) on top of the animation. Comes with two demo
  scenes (`scene_console_simple`, `scene_show_parameters`) and helper
  text-overlay objects (`TextObj`, `TextScale`, `TextXY`).

#### `special_r/Shape.py`
- File contains literally `class Motif()` with no body — would not
  even import. Effectively dead code.

#### `special_r/bazgroly.py`
- 8-line scratch file demonstrating `__call__` on a class. Has a
  top-level `print(p(1))` that runs on import. Should be deleted.

### Pyramid system (`special_r/pyramid/`)

The visual headline of the project. A "pyramid" is a stack of
`BorderRect`s, each scaled and offset relative to the previous, giving
the appearance of a 3-D pyramid in perspective.

- `Pyramid.py:Pyramid` — static stack: position, size, scale, height,
  per-layer colours.
- `Pyramid.py:PyramidMoving` — same but each parameter is replaced with
  a `t → value` callable (`size_fun`, `height_fun`, `scale_fun`,
  `xyt_fun`, …). Mutators like `change_pos`, `change_xyt`,
  `change_height`, `change_colorset` install smooth `tanh`-shaped
  transitions onto these callables so animation choreography reads as
  "go from A to B over T seconds".
- `StockPyramidsDrawer.py` — composer that interleaves layers across
  multiple pyramids when drawing (so layer-0 of all pyramids is drawn
  first, then layer-1, …) for a tiling look.
- `Tiling.py` — places a list of `PyramidMoving`s on a grid and
  animates them via a `StockPyramidsDrawer`.

### State-driven pyramid (`special_r/examples/state_pym.py`)

`StatePym(states, transition_time, height, colors, borders_colors)` is
the higher-level animation primitive used by `movie_1`. `states` is a
dict of cyclic lists for `pos`, `xyt`, `scale`, `size`. Every half
period of a sine wave the pyramid pulls the next entry from each list
and installs smooth transitions to it. This is what gives `movie_1` its
"breathing grid of pyramids" aesthetic.

### SVG layer (`special_r/svg/`)

Thin OO wrapper around `drawSvg`:

- `Element` — wraps a single `drawSvg` primitive, accumulates a
  `transform` attribute string.
- `ElementContainer` / `Motif` — collections; `Motif(elem, transforms)`
  applies each transform to a deep copy and groups them together.
- `Transformation`, `Rotation`, `Translation`, `Scale`, `ReflectX`,
  `Glide`, `CustomTransformation`, `TransChain` — each one carries a
  string snippet for the SVG `transform=` attribute.
- `RoseTrans(order_num, x_p, y_p)` — convenience that returns an
  `ElementContainer` of `order_num` rotated copies (rosette pattern).
- `shapes.py` — hand-authored SVG path strings (triangle, blob, lines).
- `random_bezier.py` — random Bézier curve grids and animations.
- `svg_draw.py` — driver for `pyaxidraw` (pen plotter) and a sample
  `draw_roz` rosette generator.
- `examples.py` — `rosseta(out_dir, input_svg)` demo.

### Utilities (`special_r/utils/`)

- `colorsets.py` — named hex palettes plus a few `colour`-based
  range helpers (`white_to_red`, `colors_range_hex`). Has an unused
  `asd()` Adobe-XML reader.
- `parametric_functions.py` — `circle_clockwise`, `LissajousCurve`,
  `ParametricSegment`, plus the all-important transition-function
  factories (`create_transition_fun` — `tanh`, `create_smooth_transition_fun`
  — clamped, `create_linear_transition_fun`) and a `concatenate_functions`
  helper. There is also a `compare_transition_functions` matplotlib
  visual debug.
- `callable_objects.py` — `CallableNumerical(val)` returns a constant
  when called. Used as `CN(266/2)` to satisfy the `_fun(t)` signature.
- `gif_generation.py` — `ffmpeg-python` and `ffmpy` wrappers
  (`gen_mp4`, `mp4_to_gif`, `gif_to_webp`).
- `gif_utils.py` — `Pillow`-based gif builder.
- `game_console.py` — **vendored** ~1500-line in-game console
  (https://github.com/xdoko01/Game-Console). Used only by
  `ConsoleScene`. Tabs-indented, four-space everywhere else — a clear
  external drop-in.

### Movies

Each `movie_*/` folder is a self-contained "render this video" project.

- **`movie_1/`** — the most polished. Six scenes of grid-of-pyramids
  morphing between layouts, plus `utils.py` (`PyramidsScene`,
  `TranslationScene`, `make_movie`, `animate_transition`) and
  `movie_full.py` orchestrator that renders all scenes and the
  cross-fade transitions between them. Frames are written to
  `out/movie_1/...`.
- **`movie_2/`** — rhombus-fractal scenes (`movie_2.py`,
  `scene_1/2/3.py`, `mvp_scene.py`). Built on a separate `Shape` class
  hierarchy in `movie_2/movie_2_objects.py` (NOT the `Shape.py` in
  `special_r/`). `RhombusFractal` recursively decomposes a rhombus
  into 4 small rhombuses + 4 trapezoids + 4 triangles.
- **`movie_3/`** — only `scene_2.py`, a `drawSvg` rosette of letter
  "R" / "F" rendered at multiple rotational orders.
- **`movie_4/`** — six numbered scratch files (`1.py`…`6.py`) plus
  `short_2.py`, `short_2_cairo.py`, `short_3.py`. Mostly experiments
  with rotating SVG glyphs around two pivot points
  (`ElementDoubleRotation`).
- **`movie_5/`** — only an empty `__init__.py`.

### Examples (`special_r/examples/`)

Short demos: `example_3.py`, `main4.py`, `movie_2_examples.py`,
`scene5.py`, `scene6.py`, `state_pym.py`, `unpin_example.py`.
`state_pym.py` is **not** an example — `movie_1` imports `StatePym`
from it. Everything else is throwaway.

---

## Object protocol used by `Scene`

Anything passed to `Scene(objects=…)` is expected to expose:

```python
class Drawable:
    def update(self, dt: float) -> None: ...
    def draw(self, surface: pygame.Surface) -> None: ...
```

Composite objects (`Pyramid`, `RhombusFractal`, `StockPyramidsDrawer`,
`BorderRect`, `TextObj`, …) all conform; they internally hold a list
of children and forward both calls.

## Authoring pattern used by movies

A typical `movie_1` scene looks like:

1. Define per-pyramid `states` dicts (`pos`, `xyt`, `scale`, `size`)
   for every "keyframe".
2. Build a `StatePym` per pyramid; each one cycles through its states
   on a sine schedule.
3. Wrap them in a `Scene` (or `PyramidsScene`) and call
   `s.animate(dt, out_dir, save_range=(0, frames))`.
4. `make_movie([s1, s2, s3, …], out_dir)` chains scenes together,
   computing `animate_transition` between adjacent scenes by walking
   each scene to its end state, snapshotting position/colour, then
   building intermediate `StatePym`s that morph end→start of the next
   scene.

## Known issues found while reading

(Captured here so the refactor plan can target them concretely.)

| #  | File                                  | Issue |
| -- | ------------------------------------- | ----- |
| 1  | `special_r/Shape.py`                  | `class Motif()` with no body — file does not parse. Dead/broken. |
| 2  | `special_r/__init__.py`               | Empty; package has no public surface. |
| 3  | `special_r/bazgroly.py`               | Scratch file with a top-level `print` side-effect. |
| 4  | `special_r/LoopRect.py`               | Calls `self.unpin()` / `self.pin()` but inherits from `BasicRect`, which lacks those — would `AttributeError` at runtime. Also has `print` debug noise. |
| 5  | `special_r/CrazySaw.py`               | `super().__init__(x, y, x, y, w, h, r, color)` — passes one extra positional argument. `BasicRect.__init__` only takes `(x, y, w, h, xp=…, yp=…, …)`. |
| 6  | `special_r/RectStrange.py`            | Overlaps with `BasicRect`+`PinRect`; left in as a parallel implementation with debug drawing. |
| 7  | `special_r/Simulator.py:sim_2`        | Local var `best_r` referenced in trailing `print` may be unbound if no candidate is found. |
| 8  | `special_r/Scene.py`                  | `output_dir` branch references `unpin_n` (legacy) and uses `self.c % 100` for progress; `save_range` semantics are confusing (also used as upper-bound exit). |
| 9  | `special_r/ConsoleScene.py`           | Hard-codes `'fonts/JackInput.ttf'` etc. relative to CWD. Forces `pygame.FULLSCREEN`. Imports `tanh`, `cos`, `sin`, `pi`, `itertools` that go unused. |
| 10 | `special_r/utils/colorsets.py`        | References `red` (undefined; only `white`, `green` are imported). `white_to_red` would raise `NameError`. |
| 11 | `special_r/utils/parametric_functions.py:saw_function` | Uses `signal` without importing it. Missing `return`. |
| 12 | `special_r/utils/gif_generation.py`   | Imports both `ffmpeg` and `ffmpy` — pick one. |
| 13 | `special_r/utils/game_console.py`     | ~1500-line vendored copy with mixed tabs/spaces. |
| 14 | `special_r/movie_1/utils.py`          | Imports `StatePym` from `special_r.examples.state_pym` (cross-package coupling into `examples/`). |
| 15 | `special_r/movie_4/*.py` (`1.py`..`6.py`) | Numerically named scratch scripts; can't be imported as modules and convey no intent in the name. |
| 16 | `special_r/movie_2/movie_2_objects.py:Shape.scale` | The first `scale_mat` only scales `y` by `ys`; it ignores the `xs` argument, which is then applied separately. Two near-identical matrix multiplications could be one. |
| 17 | `special_r/movie_2/scene_3.py`        | Calls `from special_r.movie_2.scene_2 import rotate`, then `random.seed(1)` at import time, then defines `Scene3` whose `__init__` ignores `f_s, f_t, f_r`. Top-level `os.remove` glob runs at module import in some scripts. |
| 18 | Multiple files                        | Hard-coded output paths like `'out/movie_2/scene_3_0'`, `'gif_3/'`, `'out/movie_1/test_123'` — no central output convention. |
| 19 | Multiple files                        | Wildcard `from … import *` used by movie scripts (`from special_r.utils.colorsets import *`). |
| 20 | `special_r/movie_3/scene_2.py`        | References `f_svg` defined locally as `draw.Text('R', 60, 0, 0)` — the global `ch = 'F'` then `'R'` are unused. |
| 21 | `special_r/movie_4/short_2.py`        | Imports `from planar import Vec2, Affine` — adds a dependency for a single short movie. |
| 22 | `cmd_testing.py` / `example_ffmpeg.sh`| Top-level scratch files in repo root, unrelated to the package. |
| 23 | Repo                                  | No `pyproject.toml`/`setup.py`, no pinned deps, no test suite, no CI. |
| 24 | Repo                                  | `data/nikifor.jpg` (~440 KB) checked into git but seemingly unused in code. |
| 25 | Repo root                             | `__pycache__` is correctly ignored, but generated `out/`, `gif_*`, `test12aa.*` outputs aren't in `.gitignore`. |

## Conventions worth preserving

- The duck-typed `update(dt)` / `draw(surface)` protocol is simple and
  composable — keep it.
- The `t → value` callable approach in `PyramidMoving` (and the
  `change_*` mutators that wrap a `tanh` transition) is the most
  reusable idea in the codebase. Generalising it further would unlock
  most other shapes.
- Movie scenes follow a `get_<name>_obj()` factory pattern that
  returns an animatable scene object — keep this for orchestration.
