# `special-r` — Refactor Plan (final, merged)

This is the merge of two drafts: the architectural spine and phase
ordering come from `REFACTOR_PLAN2.md` (subpackages, compat wrappers,
visual safety net, quick wins), and the concrete bug list, decisions
table, and code-level fixes come from the original `REFACTOR_PLAN.md`.

> Companion document: [`DESCRIPTION.md`](./DESCRIPTION.md) — issues
> referenced by `[#N]` are listed there.

## Goals

1. **Reproducible setup** — `pip install -e '.[dev]'` works from a
   clean checkout; `pytest` passes.
2. **Visual safety net** — baseline frame snapshots for two
   representative scenes so any geometry/transition refactor is
   detectable, not silent.
3. **Cleaner architecture** — split the package into subpackages
   (`core/`, `geometry/`, `compositions/`, `io/`, `palettes/`) so
   reusable engine code is separated from one-off movie scripts.
4. **Stable migration** — keep current movie scripts runnable through
   every phase via compatibility wrappers; remove the wrappers only
   after callers are updated.
5. **Quick wins shipped first** — fix the obvious bugs (mutable
   default args, typo'd identifiers, dead `print`s) before any
   architectural moves.
6. **Movies render via one CLI**, not a tangle of `if __name__ == '__main__'`.

## Non-goals

- Changing the visual output of any movie. Snapshot tests catch
  drift; intentional visual changes are separate PRs.
- Replacing `pygame` / `drawSvg`.
- Adding a GUI/editor.
- Strict type-checking gate. Type hints on new code, no global mypy.
- CI pipeline. Local `pytest` only until after Phase 6 lands.

## Decisions locked in

| Question | Decision | Why |
| -------- | -------- | --- |
| Top-level layout | Flat — `special_r/` at repo root, no `src/` | ~30 modules; `src/` adds friction with no payoff. |
| Internal layout | Subpackages: `core/`, `geometry/`, `compositions/`, `io/`, `palettes/`, `svg/` | Per `REFACTOR_PLAN2.md` — makes the engine vs. composition vs. I/O split discoverable. |
| Movies in or out of `special_r/` | In: `special_r/movie_1/` … | Keeps existing import paths usable while migration is ongoing. Phase 5 sorts them into maintained vs. archived. |
| Module naming | `snake_case.py` (PEP 8) | Standard; one mechanical rename per file. |
| Class naming | Keep PascalCase | Already correct; only file names change. |
| Migration style | Compat wrappers with `DeprecationWarning` for renames | Lets existing movie scripts run during the migration; wrappers removed in a final cleanup PR. |
| Dead-code deletion | Immediate, no wrapper | Files that don't even parse (`Shape.py`) or have no callers (`bazgroly.py`, `cmd_testing.py`) get deleted outright — there's nothing to deprecate. |
| CI | None for now | Personal repo; revisit after Phase 6. |
| Vendored `game_console.py` | Move to `utils/_vendor/`, exclude from lint | Honest labelling; don't churn external code. |
| `pyaxidraw` | Optional extra (`[plotter]`) | Hard to install on macOS; only one file uses it. |
| `matplotlib` | `dev` extra only | Used for visual debugging of transition curves. |
| Visual baseline | PNG hashes for 2 scenes (`movie_1/scene_1`, `movie_2/scene_2_0`) | Cheap, deterministic, surfaces regressions immediately. |

## Target architecture

```
special-r/
├── pyproject.toml
├── README.md                     ← expanded after Phase 5
├── .gitignore
├── data/                         ← unchanged
├── fonts/                        ← unchanged, accessed via io.paths.font_path()
├── docs/
│   ├── DESCRIPTION.md
│   └── REFACTOR_PLAN.md
├── scripts/
│   ├── render_movie.py           ← unified CLI (Phase 4)
│   ├── render_smoke.py           ← 10-frame sanity render (Phase 0)
│   └── make_video.sh             ← was example_ffmpeg.sh
├── tests/
│   ├── conftest.py               ← SDL_VIDEODRIVER=dummy
│   ├── test_imports.py
│   ├── test_transitions.py
│   ├── test_geometry.py          ← rotation matrix + line_intersection
│   ├── test_pyramid.py
│   ├── test_movies_smoke.py
│   ├── test_visual_baseline.py   ← PNG hash diff
│   └── baselines/                ← committed reference PNGs (small)
└── special_r/
    ├── __init__.py
    ├── core/
    │   ├── scene.py              ← was Scene.py; split into engine + config (Phase 2)
    │   ├── console_scene.py      ← was ConsoleScene.py
    │   ├── protocol.py           ← Drawable Protocol
    │   ├── config.py             ← SceneConfig dataclass (Phase 2)
    │   └── simulator.py          ← was Simulator.py
    ├── geometry/
    │   ├── basic_rect.py         ← merged BasicRect + PinRect + LoopRect (Phase 3)
    │   ├── border_rect.py
    │   ├── crazy_saw.py
    │   ├── shapes.py             ← was movie_2/movie_2_objects.Shape, ShapeB
    │   ├── rhombus.py            ← Rhombus, Triangle
    │   └── math.py               ← rotation matrices, line_intersection
    ├── compositions/
    │   ├── pyramid.py            ← Pyramid + PyramidMoving
    │   ├── stock_drawer.py       ← was StockPyramidsDrawer.py
    │   ├── tiling.py
    │   ├── state_pym.py          ← moved from examples/
    │   └── rhombus_fractal.py    ← RhombusFractal, HorRhombusFractal
    ├── svg/                      ← parallel rendering backend; own subpkg
    │   ├── element.py
    │   ├── transformation.py
    │   ├── shapes.py
    │   ├── random_bezier.py
    │   ├── draw.py               ← was svg_draw.py minus axidraw
    │   └── plotter.py            ← axidraw, optional dep
    ├── io/
    │   ├── paths.py              ← font_path(), data_path(), out_path()
    │   ├── video.py              ← merged gif_generation.py + gif_utils.py
    │   └── frames.py             ← frame-write helper used by Scene
    ├── palettes/
    │   ├── named.py              ← named hex palettes
    │   └── transitions.py        ← was utils/parametric_functions.py:create_*_transition_fun
    ├── utils/
    │   ├── parametric.py         ← curves: circle_clockwise, LissajousCurve, …
    │   ├── callable.py           ← was callable_objects.py
    │   └── _vendor/
    │       ├── __init__.py
    │       ├── README.md         ← upstream URL + version
    │       └── game_console.py
    └── movie_1/ … movie_4/       ← unchanged location, cleaned imports
```

Files that **disappear**:

- `special_r/Shape.py` (`[#1]` — doesn't parse) — already deleted in Phase 0
- `special_r/bazgroly.py` (`[#3]` — scratch) — already deleted
- `cmd_testing.py` (`[#22]` — orphan turtle shell) — already deleted
- `special_r/movie_5/` (empty) — already deleted
- `special_r/RectStrange.py` (`[#6]` — superseded) — Phase 3
- `special_r/PinRect.py`, `LoopRect.py` (folded into `geometry/basic_rect.py`) — Phase 3
- `special_r/examples/` (moved to `compositions/state_pym.py`; rest deleted) — Phase 5
- Numbered `movie_4/{1..6}.py` — Phase 5 (rename or archive)

Compat wrappers kept until the final cleanup PR (after Phase 5):

- `special_r/Scene.py` re-exports from `special_r.core.scene`
- `special_r/BasicRect.py` re-exports from `special_r.geometry.basic_rect`
- `special_r/pyramid/Pyramid.py` re-exports from `special_r.compositions.pyramid`
- … each emits `DeprecationWarning` on import.

---

## Phase 0 — baseline + safety net + quick wins

Stability first. Goal: every existing movie still runs unchanged, and
any future visual change is detectable.

### 0.1 Project metadata (DONE)

- `pyproject.toml`: setuptools build, runtime deps (`pygame`, `numpy`,
  `colour`, `drawSvg<2`, `Pillow`, `imageio`, `xmltodict`,
  `ffmpeg-python`, `ffmpy`), extras `[plotter]`, `[dev]`.
- `[tool.ruff]` config: line length 100, target py310, exclude
  `_vendor/`, ignore `E741`.
- `.gitignore`: `out/`, `gif_*/`, `*.mp4`, `*.gif`, `*.webp`,
  `pym*.png`, `.pytest_cache/`, `.ruff_cache/`.

### 0.2 Dead-code deletion (DONE)

- Deleted: `special_r/Shape.py`, `special_r/bazgroly.py`,
  `cmd_testing.py`, `special_r/movie_5/`.
- Moved: `example_ffmpeg.sh` → `scripts/make_video.sh`.

### 0.3 Baseline import test (DONE)

- `tests/test_imports.py` walks every module under `special_r/`,
  imports each, skips on missing third-party deps. Currently:
  **58 passed, 5 skipped, 1 xfailed** (`movie_2/scene_3` — Phase 0.5).

### 0.4 Smoke render command (DONE)

`scripts/render_smoke.py special_r.movie_1.scene_1:get_scene_1_obj --frames 10 --out out/_smoke`
imports the scene factory, renders N frames to a temp dir, exits
non-zero if no frames are produced. Sets `SDL_VIDEODRIVER=dummy`
automatically so it runs headless. Factory must return a `Scene`-like
object exposing `animate(dt, output_dir, save_range=...)`. Used as a
manual sanity check and as the basis for 0.6 below.

### 0.5 Quick wins (low-risk, high-clarity) (DONE)

Before any structural moves, fix the obvious bugs called out in the
issue list. Each shipped as one commit.

| # | Fix | ✓ |
| - | --- | - |
| Q1 | `ConsoleScene.__init__(objects=[])` → `objects=None` then `[]`. | ✓ |
| Q2 | Typo: `BasicRect.update_postions_arrays` → `update_positions_arrays` (swept BasicRect, RectStrange, CrazySaw). | ✓ |
| Q3 | Typo: `PyramidMoving.change_borders_colorstes` → `change_borders_colorsets` (swept movie_1 callers). | ✓ |
| Q4 | `colorsets.py`: defined `red`; removed unused `gray` and `asd()`. | ✓ |
| Q5 | `parametric_functions.py`: deleted broken `saw_function` (no callers). | ✓ |
| Q6 | `CrazySaw.__init__`: rewrote super call with keyword args so BasicRect slots align. | ✓ |
| Q7 | `LoopRect`: parent swapped to `PinRect`; super kw args; three debug prints removed. | ✓ |
| Q8 | `Simulator.solve` (not sim_2 — survey corrected): initialised `best_r`/`best_t` before loop. | ✓ |
| Q9 | Added `rotate(seq, n)` to `movie_2.scene_2`; removed the xfail entry. | ✓ |
| Q10 | Removed active debug `print` at `RectStrange.py:109` (PinRect/RhombusFractal already commented out). | ✓ |
| Q11 | Replaced `from utils.colorsets import *` with explicit imports across 6 movie scripts. | ✓ |
| Q12 | Added 1-line module docstrings to `Scene.py`, `pyramid/Pyramid.py`, `movie_2/movie_2_objects.py`. | ✓ |

Post-0.5 test state: **59 passed, 5 skipped** (the xfail is gone).

### 0.6 Visual baseline (DONE)

- `tests/baselines/` holds 4 committed reference PNGs: frames 0 and 5
  from `movie_1/scene_1:get_scene_1_obj` and
  `movie_1/scene_3:get_scene_3_obj` (~48 KB total, well under the
  200 KB budget). `movie_2` scenes were swapped for a second `movie_1`
  scene because `movie_2`'s scene functions don't expose a clean
  Scene-returning factory yet — Phase 5 can revisit.
- `tests/test_visual_baseline.py` re-renders those frames with a
  headless pygame surface, compares with the baseline using PIL
  `ImageChops.difference`. Tolerance: per-channel difference ≤ 2
  across RGBA (handles AA jitter).
- `tests/conftest.py` sets `SDL_VIDEODRIVER=dummy` on import so pygame
  runs headless without a display.
- Regenerate after an *intentional* visual change:
  `UPDATE_BASELINES=1 SDL_VIDEODRIVER=dummy .venv/bin/python -m pytest tests/test_visual_baseline.py`.

**Exit criteria:** repo installs, `pytest` green, baseline snapshots
committed, every quick win merged. → **Met.** Phase 0 complete;
next up is Phase 1.

## Phase 1 — API normalization for drawables (DONE)

1.1 ✓ Added `special_r/core/` subpackage and `special_r/core/protocol.py`
with a `runtime_checkable` `Drawable` Protocol
(`update(dt) -> None`, `draw(surface) -> None`).

1.2 ✓ Canonical rect constructor order is now
`(x, y, w, h, *, xp=0, yp=0, r=0., vr=0., color=...)` — the `*`
makes `xp/yp/r/vr` keyword-only across `BasicRect`, `PinRect`,
`BorderRect`, `RectStrange`, and `LoopRect`. Prior outliers
(`RectStrange`, `LoopRect`) had `(x, y, xp, yp, w, h, r, ...)` — the
shape that caused Q6 and Q7 positional-swap bugs. `RectStrange` had
no external callers (only its `__main__` demo); `LoopRect`'s one
caller in `examples/scene6.py` was updated in the same commit.

1.3 ✓ `Scene.objects` typed as `list[Drawable]` via `TYPE_CHECKING`
import so `Scene.py` keeps no runtime dependency on `core`.

1.4 Skipped — no DeprecationWarning-wrapped compat shims. Rationale:
(a) BasicRect/PinRect/BorderRect kept the same param names and
defaults, only forcing keyword-only — positional callers now fail
with a clear `TypeError`, which is the desired outcome for the
Q6/Q7-class bug. (b) RectStrange/LoopRect had no surviving movie-
script callers; the only caller was updated in the same commit.
Revisit if a later refactor reshapes a constructor with live movie
callers.

**Exit criteria:** consistent constructor surface; `pytest` green;
visual baselines unchanged; no movie script breaks. → **Met.**

## Phase 2 — scene engine extraction (DONE)

2.1 ✓ `special_r/core/scene_config.py` — `SceneConfig` dataclass;
`Scene.step(dt, surface)` — one update+draw cycle;
`Scene.run(config, target=None, stop=None)` — the driver loop.
`Scene.animate()` kept as a back-compat wrapper so all 36 existing
callers keep working.

2.2 ✓ `special_r/core/targets.py` — `RenderTarget` ABC, `WindowTarget`,
`OffscreenTarget` (with `initial_num` numbering preserved),
`FrameTarget` (in-memory capture for tests). `Scene.run` accepts
the target; default selection matches legacy output_dir semantics.

2.3 ✓ `special_r/core/stop.py` — `StopCondition`, `FrameBudget(n)`,
`Duration(seconds)`, `Predicate(fn)`. `Scene.run` takes optional
`stop=`; default `FrameBudget(save_range[1])` preserves behavior.

2.4 ✓ `ConsoleScene` now subclasses `Scene`: shares `__init__`,
`update_bg`, and `step()`; overrides `step()` to layer the console
overlay. Keeps its own `animate()` for fullscreen/clock-throttle/
exit-flag behavior (not worth collapsing into base `run()` yet).

Visual baselines (`tests/test_visual_baseline.py`) byte-identical
across all four phases.

## Phase 4 — I/O and export consolidation (DONE)

(Phase 4 landed before Phase 3 — per merged `REFACTOR_PLAN2.md`
ordering; stability before architecture.)

4.1 ✓ `special_r/io/paths.py` — `REPO_ROOT`, `font_path()`,
`data_path()`, `out_path()`. Swept the 5 `fonts/...` literals in
`ConsoleScene`; swept the 2 live-path `out/...` literals in
`movie_1.scene_1` and `movie_1.utils`. Remaining `out/...` literals
live in `__main__` demo blocks scheduled for rewrite in Phase 5
(sweeping them twice was wasteful). No `data/...` literals exist.

4.2 ✓ `special_r/io/video.py` — single module merging the old
`gif_generation.py` + `gif_utils.py`. Surface:
`frames_to_mp4(dir, out, fps=60, bitrate='15M')`,
`mp4_to_gif(in, out, fps=15, scale=250)`, `gif_to_webp(in, out)`.
ffmpeg-python-only (`ffmpy` + `imageio` dropped from pyproject).
Includes argparse subcommands so `python -m special_r.io.video
frames-to-mp4 DIR OUT` works (covers Phase 4.5's video CLI).

4.3 ✓ `special_r/io/plotter.py` — `print_svg()` with a guarded import
of `pyaxidraw`. `special_r.svg.svg_draw` now imports clean on
machines without the plotter extra (one fewer xskip in the smoke
test).

4.4 ✓ `special_r/io/frames.py` — `write_frame(surface, dir, index,
name='pym')`. `OffscreenTarget` and `ConsoleScene.animate` both route
through it; filenames are byte-identical.

4.5 ✓ `python -m special_r.io.video` CLI works (4.2). The
`scripts/render_movie.py` CLI remains deferred to Phase 5 (script
rationalization is where that whole surface lands).

**Exit criteria met:** single video/frames helper module;
optional-dep-guarded plotter import; `io/paths.py` centralises the
repo-relative path literals that code actually goes through.
Visual baselines byte-identical; 70 passed / 4 skipped.

**Exit criteria:** no relative-CWD path literals; one video helper
module; CLI renders any scene.

## Phase 3 — composition cleanup (DONE)

3.1 ✓ `movie_2/movie_2_objects.py` split by concern:
`geometry/shapes.py` (Shape, ShapeB, Triangle),
`geometry/rhombus.py` (Rhombus),
`compositions/rhombus_fractal.py` (RhombusFractal, HorRhombusFractal).
`movie_2/movie_2_fun.line_intersection` → `geometry/math.py`. Both
originals stay as compat shims.

3.2 ✓ `pyramid/*` moved to `compositions/`: Pyramid,
StockPyramidsDrawer, Tiling, plus the demo modules renamed to
`pyramid_examples.py` and `pyramid_movie.py` to namespace within
the shared compositions/ subpackage. `pyramid/{Pyramid,
StockPyramidsDrawer,Tiling}.py` stay as compat shims.

3.3 ✓ `examples/state_pym.py` → `compositions/state_pym.py`. Shim
at old path. "Delete the rest of `examples/`" deferred to Phase 5
(script rationalization handles that class of cleanup wholesale).

3.4 ✓ `special_r/RectStrange.py` deleted — no in-package callers.

3.5 ✓ `BasicRect.py` + `PinRect.py` + `LoopRect.py` merged into
`geometry/basic_rect.py` (~170 lines, reads end-to-end). Compat
shims at all three old paths.

3.6 ✓ `PyramidMoving.update` now caches a shape signature
(`height, scale, w, h, x_t, y_t, x, y`) and reuses the existing
rects list when the signature is unchanged, mutating only
`main_rect.color`/`border.color` in place. When shape changes, it
falls back to the full rebuild. Byte-identical output; saves ~3N
allocations per frame on colour-transition scenes.

3.7 ✓ `utils/colorsets.py` → `palettes/named.py`.
`create_*_transition_fun` → `palettes/transitions.py`. Remaining
parametric curves → `utils/parametric.py`. Old module paths kept as
compat shims.

3.8 ✓ `utils/game_console.py` → `utils/_vendor/game_console.py`
with an upstream pointer in `_vendor/README.md`.

**Exit criteria met:** geometry/, compositions/, palettes/ subpackages
populated. Compat shims at every renamed path keep all existing
import sites working. RectStrange gone; BasicRect/PinRect/LoopRect
co-located; no duplicate `Shape` classes. Visual baselines byte-
identical across all 8 subphases; 83 passed / 4 skipped.

## Phase 5 — script and example rationalization (DONE)

5.1 Classification shipped as archive moves (5.2) — no separate
header-comment sweep; the package layout itself now encodes the
maintained/archived split.

5.2 **DONE.** Moved wholesale to `archive/` at the repo root:
- `archive/movie_3/` (1 drawSvg script)
- `archive/movie_4/` (6 numbered scripts + short_2/short_2_cairo/short_3)
- `archive/movie_2/` (6 scenes + movie_2.py + mvp_scene + music_sync_test + movie_2_1/, plus dead movie_2_objects/movie_2_fun shims)
- `archive/examples/` (example_3, main4, movie_2_examples, scene5, scene6, unpin_example)

Kept in place: `special_r/examples/state_pym.py` (still imported by
movie_1 scenes 1, 3, 5 and movie_1/utils.py).

5.3 **DONE.** `special_r/movie_1/__init__.py` exposes:
```python
SCENES = {'scene_1': get_scene_1_obj, …}  # 9 entries
MOVIE_ORDER = ('scene_1', 'scene_6', 'scene_2', 'scene_3',
               'scene_3_2', 'scene_3_3', 'scene_5', 'scene_5_2')
```
(MOVIE_ORDER preserves the original movie_full.py ordering — scene_4
is in SCENES but not in the movie.)

`scripts/render_movie.py` drives the registry:
```sh
python scripts/render_movie.py movie_1              # full movie → out/movie_1/
python scripts/render_movie.py movie_1 scene_3      # one scene → out/movie_1/scene_3/
python scripts/render_movie.py movie_1 scene_2 --display
```
Full-movie mode calls `utils.make_movie` if present (preserving the
cross-scene colorset transitions).

5.4 **DONE.** Every movie_1 scene's `__main__` block is now
`raise SystemExit("Run via: python scripts/render_movie.py movie_1 scene_N [--display]")`.
Deleted `movie_full.py` entirely — orchestration is now the CLI
default when no scene is given.

5.5 **DONE.** README.md expanded to cover install (with extras), the
render_movie CLI, mp4 assembly (both bash helper and io.video
module), headless testing, and the special_r/ vs archive/ layout.
Fixed `scripts/make_video.sh` to actually consume its documented
`<frames_dir> <output.mp4>` arguments (was running two hardcoded
ffmpeg invocations).

**Exit criteria met:** every remaining module in `special_r/movie_*/`
is part of the maintained SCENES surface; archive/ holds the rest.
Tests: 63 passed / 1 warning.

### 5.6 — declare the pygame / SVG split (DONE)

Phase 5.2–5.5 originally treated `movie_2/3/4` as archive-only. That
decision was revisited: the maintained surface is *two rendering
universes* driven by two sibling CLIs. The code for the second
universe exists, works, and deserves a home next to `movie_1`.

Restore:
- `archive/movie_2/` → `special_r/movie_2/` (pygame-backed rhombus
  scenes, same `Scene` engine as `movie_1`).
- `archive/movie_3/` → `special_r/movie_3/` (drawSvg artwork).
- `archive/movie_4/` → `special_r/movie_4/` (drawSvg animations and
  one-shot compositions).

Rename for importability:
- `special_r/movie_4/{1..6}.py` → `special_r/movie_4/scene_{1..6}.py`.
  The numeric-stem files are not valid Python modules and were skipped
  by `test_imports.py`; the rename drops that skip exception.

Registries (new `__init__.py` per package):
- `special_r/movie_2/__init__.py` exposes `SCENES: dict[str, Callable]`.
  Values are **self-rendering entries** (zero-arg, write frames to
  their internal hardcoded `out/movie_2/...` directory). Contract
  differs from `movie_1`: `movie_1.SCENES` values are *factories*
  returning a `Scene` (so the CLI controls the output dir). Both
  conventions are valid; `scripts/render_movie.py` handles both by
  calling the entry and, if it returns a `Scene`, rendering it to
  `out/<movie>/<scene>/`; if it returns `None`, trusting the entry
  drove its own rendering.
- `special_r/movie_3/__init__.py` and `special_r/movie_4/__init__.py`
  expose `SCENES: dict[str, Callable[[Path], None]]`. Values are
  **SVG entries**: functions that take an output directory / file
  path and emit SVG/PNG. Driven by `scripts/render_svg.py`.

CLIs:
- `scripts/render_movie.py` — unchanged surface for `movie_1`;
  extended to also accept `movie_2`. Detects factory-vs-self-rendering
  entries at runtime.
- `scripts/render_svg.py` — new; dispatches to `movie_3.SCENES` /
  `movie_4.SCENES`, passing an output path derived from
  `io.paths.out_path()`. Makes the SVG universe runnable via the same
  `movie_name [scene_name]` interface.

`__main__` blocks in every restored scene file replaced with
`raise SystemExit("Run via: python scripts/render_{movie,svg}.py …")`.

README updated with the pygame vs SVG section and both CLI examples.

**Out of scope for 5.6 (deferred to Phase 7):** unifying the two
CLIs, making geometry backend-agnostic so a single `movie` package
could render to either pygame or SVG. 5.6 intentionally ships the
split as-is; Phase 7 is the consolidation.

**Exit criteria met:** `special_r/movie_2/`, `movie_3/`, `movie_4/`
importable; both CLIs run end-to-end for at least one scene per
movie; `pytest` still green.

**Followup (landed post-5.6):** `special_r/svg/Element.py` rewritten
with a shallow-cloning `__deepcopy__` and a `<g transform="…">`
wrapper in `draw()`. Fixes the Python 3.13 / `drawSvg<2` `TypeError:
Text.__new__()` crash without touching `Transformation.py` callsites:
`copy.deepcopy(elem)` on an `Element` now shares the inner svg node
and drawSvg's serializer auto-dedupes shared references via `<use>`.
Verified end-to-end: `scripts/render_svg.py movie_3 order_2` produces
`out/order_2_2.svg`; `grid_r_order_5` produces a 33 KB SVG (PNG half
of that entry still needs a system Cairo library — unrelated infra
dependency, documented in README).

## Phase 6 — tests and quality checks

6.1 Geometry tests:
- `test_geometry.py`: rotation matrix is its own inverse at `-r`;
  `line_intersection` boundary cases (parallel lines raise; identical
  endpoints).

6.2 Transition tests:
- `test_transitions.py`: `create_transition_fun`,
  `create_smooth_transition_fun`, `create_linear_transition_fun` at
  `t<t0`, `t==t0`, midpoint, `t==t1`, `t>t1`.

6.3 Composition tests:
- `test_pyramid.py`: `Pyramid(height=N).rects` has length `N`; each
  layer is `scale × prev`.

6.4 Integration tests:
- `test_movies_smoke.py`: every scene factory instantiates and runs
  10 update/draw cycles against an off-screen surface.
- `test_visual_baseline.py`: re-render the Phase-0.6 baseline frames,
  assert no drift.
- `test_export_pipeline.py`: render 3 frames, run them through
  `io.video.frames_to_mp4`, assert mp4 exists and is non-empty.

6.5 Lint/format: `ruff check` clean; `ruff format --check` clean.
Add a one-line `make check` recipe.

6.6 Compat-wrapper sunset: remove the `special_r/Scene.py` etc. shims
introduced in earlier phases. Bump version to `0.2.0`.

**Status (2026-04-21): DONE for the non-Scene shims.** Swept every
in-tree caller (30+ files across `movie_1/`, `movie_2/`,
`compositions/`, root `CrazySaw.py` / `Simulator.py` / `BorderRect.py`)
off the following shims and deleted the modules:

- `special_r/BasicRect.py`, `special_r/PinRect.py`,
  `special_r/LoopRect.py` → `special_r.geometry.basic_rect`.
- `special_r/pyramid/Pyramid.py`, `...StockPyramidsDrawer.py`,
  `...Tiling.py` → `special_r.compositions.*` (plus the whole
  `special_r/pyramid/` package is gone).
- `special_r/examples/state_pym.py` →
  `special_r.compositions.state_pym` (and the `special_r/examples/`
  package is gone).
- `special_r/utils/colorsets.py` → `special_r.palettes.named`.
- `special_r/utils/parametric_functions.py` → split between
  `special_r.palettes.transitions` (for `create_*_transition_fun`)
  and `special_r.utils.parametric` (for the curves + helpers).

Verified: all 126 tests pass (4 skipped), and `movie_1/scene_2`'s
first 5 frames hash byte-identical to the pre-sunset baseline.

Still live as back-compat: `special_r/Scene.py` (actually canonical —
never moved to `core/`) and root-level `BasicRect`/`BorderRect`/
`CrazySaw`/`Simulator`/`ConsoleScene` modules. Those will follow in
a separate geometry/core relocation pass before the `0.2.0` bump.

6.7 Re-evaluate CI. If `pytest` + `ruff` + `pip install` work
headlessly on Linux, add a 30-line GitHub Actions workflow.

**Exit criteria:** `pytest` green; `ruff check` clean; compat shims
removed; clean install reproduces every movie's first 10 frames.

## Phase 7 — Canvas abstraction: unify pygame and SVG backends

Phase 5.6 declared two rendering universes with two CLIs. That's the
honest shipping state: pygame movies use `Scene`+`Surface`+`.draw()`
calls into `pygame.gfxdraw`; SVG movies build `drawSvg.Drawing`
objects via `Element`/`Motif`/`Transformation`. No shared render
target.

Phase 7 collapses that split behind a `Canvas` protocol so every
drawable is backend-agnostic and a single CLI can target either.

### 7.1 Canvas protocol

`special_r/core/canvas.py`:

```python
class Canvas(Protocol):
    def fill_polygon(self, points: list[tuple[float, float]], color) -> None: ...
    def stroke_polygon(self, points, color, width: float) -> None: ...
    def fill_rect(self, x, y, w, h, color) -> None: ...
    def stroke_rect(self, x, y, w, h, color, width: float) -> None: ...
    def circle(self, x, y, r, fill=None, stroke=None) -> None: ...
    def text(self, x, y, text, size, color) -> None: ...
    def push_transform(self, matrix_2x3) -> None: ...
    def pop_transform(self) -> None: ...
    def set_background(self, color) -> None: ...
```

Tiny surface, covers what `BasicRect`/`BorderRect`/`Pyramid`/
`RhombusFractal`/`Shape` actually need. Shape classes today know
`pygame.gfxdraw.filled_polygon` etc.; the migration is
mechanical: `self.canvas.fill_polygon(pts, color)`.

### 7.2 Concrete canvases

`special_r/core/canvas_pygame.py`:
- `PygameCanvas(surface)` wraps a `pygame.Surface`; delegates to
  `pygame.gfxdraw` for filled polygons / AA outlines; tracks a
  transform stack for `push_transform` / `pop_transform`.

`special_r/core/canvas_svg.py`:
- `SvgCanvas(drawing)` wraps a `drawSvg.Drawing`; translates
  polygons into `draw.Lines(..., close=True)`; transforms become
  nested `<g transform="matrix(…)">` groups.

### 7.3 Migrate drawables

Touched files (~10):
- `geometry/basic_rect.py` (merged BasicRect/PinRect/LoopRect)
- `geometry/border_rect.py`
- `geometry/shapes.py` (Shape, ShapeB, Triangle)
- `geometry/rhombus.py`
- `geometry/crazy_saw.py`
- `compositions/pyramid.py` (Pyramid / PyramidMoving)
- `compositions/stock_drawer.py`
- `compositions/rhombus_fractal.py`
- `compositions/state_pym.py`
- `core/scene.py` (`Scene.step` routes through a `Canvas` instead of
  a raw `Surface`).

Each drawable's signature changes from `draw(surface)` to
`draw(canvas)`. `Drawable` protocol in `core/protocol.py` updated
to match.

### 7.4 Scene runs against a Canvas

`Scene.run(config, canvas, stop=...)`:
- `WindowTarget` → `PygameCanvas(pygame.display.set_mode(...))`
- `OffscreenTarget` → `PygameCanvas(pygame.Surface(...))`
- SVG target → `SvgCanvas(drawSvg.Drawing(...))` with per-frame save

The frame loop doesn't know or care which backend is active.

### 7.5 Unified CLI

- `scripts/render_movie.py` gains `--target {pygame-window, pygame-png, svg}`.
- `scripts/render_svg.py` retires (thin shim for one release that
  forwards to `render_movie.py --target svg`, then deleted).
- `movie_3`/`movie_4` retain their one-shot `main(out_dir)` shape in
  Phase 7. Their per-frame loops are updated to build an
  `SvgCanvas(drawing)` and dispatch `Element.draw(canvas)` instead of
  `surface.append`, but they stay outside the `Scene.run` lifecycle.
  Phase 8 lifts them into `Scene` factories.

### 7.6 Effort and risk

- Effort: ~8 h. Ten files touched; mechanical `.draw(surface)` →
  `.draw(canvas)` + `.fill_polygon(...)` substitution + one new
  protocol + two concrete canvases.
- Risk: visual parity between `pygame.gfxdraw` AA polygons and
  drawSvg's `Lines` with stroke+fill — they won't be pixel-identical.
  Visual baselines stay on the pygame backend; SVG output is accepted
  as a parallel medium, not a regression.

**Exit criteria:** `movie_1`/`movie_2` drive their frame loop through
`Scene.run(canvas)` against both `PygameCanvas` and `SvgCanvas`;
`movie_3`/`movie_4` drive their own per-frame loop but build their
drawings through `SvgCanvas`; one CLI with `--target
{pygame-window, pygame-png, svg}`; `scripts/render_svg.py` is a thin
compat shim that forwards to `render_movie.py --target svg` (fully
retired in Phase 8).

### Why Phase 7 is deferred, not up-front

Phase 5.6 ships working movies today at the cost of two CLIs. Phase 7
is pure consolidation — it buys one CLI and backend-swappable
geometry, but doesn't unlock any new movies. Right sequencing:
stabilize, then unify.

## Phase 8 — SVG Scene-lift: movie_3/4 on the Scene lifecycle

Phase 7 delivers the `Canvas` abstraction and one CLI, but leaves
`movie_3`/`movie_4` with a per-frame `for i in range(iters)` loop
inside each scene body. That's the last rendering-universe split:
no shared `update(dt)` tick, no `Scene.run` driver, SCENES entries
are zero-arg self-rendering callables. Phase 8 retires that split by
lifting SVG scenes into the same `Scene` factory shape that
`movie_1` already uses.

### 8.1 SVG Scene factories

Each scene in `movie_3`/`movie_4` becomes a
`scene_X() -> Scene` factory matching the `movie_1` convention.
Per-scene state (`iters`, rotation angle, running frame index) moves
into the `Scene`'s `__init__`; the old per-frame body becomes:

- `update(dt)` — advance the phase (rotation angle, element
  position); mutate `Element` / `Motif` state.
- `draw(canvas)` — build the frame through `SvgCanvas` calls
  (`canvas.set_background(...)`, `Element.draw(canvas)`,
  `Motif.draw(canvas)`).

The per-scene `main(out_dir)` body is deleted once the factory is in
place.

### 8.2 SVG render target

Add an `SvgFrameTarget` (or a `RenderTarget` variant in
`special_r/core/targets.py`) that, per `present(canvas, frame_n)`,
writes the current drawing as
`out/<movie>/<scene>/<nnnn>.svg` and optionally `<nnnn>.png`
(when a system Cairo is available). `Scene.run` stays
backend-agnostic; the target decides whether to persist a frame and
how. `OffscreenTarget` (pygame PNG) and `SvgFrameTarget` (drawSvg
SVG+PNG) are the two concrete per-frame targets; `WindowTarget`
stays pygame-only.

### 8.3 Registry cleanup

- `movie_3`/`movie_4` `SCENES` dicts change from zero-arg callables
  to `Scene`-returning factories.
- Drop the `SELF_RENDERING = True` flag from
  `special_r/movie_2/__init__.py` and the `if SELF_RENDERING` branch
  in `scripts/render_movie.py` — all registered scenes now return a
  `Scene`.
- `movie_2`'s self-rendering scenes are also Scene-lifted here if
  that hasn't already happened in Phase 7; they already use
  `Scene.animate` internally, so the refactor is smaller: unwrap
  `Scene.animate` into the factory return + let the CLI's
  `Scene.run` loop drive it.

### 8.4 Retire the compat surface

- Delete `scripts/render_svg.py` (compat shim introduced in Phase
  7).
- Delete the old `main(out_dir)` bodies from `movie_3`/`movie_4`
  scene files.
- README "two rendering universes" table collapses to a single
  "Render a movie" section; `--target` is the only backend knob.

### 8.5 Risks and mitigations

- **Visual drift.** The order in which Elements append to a
  `draw.Drawing` can change when you lift the loop into
  `update(dt)` + `draw(canvas)`. Mitigate with a first-frame /
  last-frame SVG byte-diff on one reference scene per movie
  (`movie_3/order_2`, `movie_4/scene_1`) captured before the lift,
  asserted byte-identical after.
- **Frame-index semantics.** Some `movie_4` scenes use
  `t = phase * i` where `i` is the Python loop index. Picking
  `dt` fixed vs `Scene.t` must preserve that math — assert the first
  three frames are byte-identical pre/post. If it diverges, pass the
  integer frame counter through `Scene.c` instead of a float time.
- **`Scene.animate` hardcoded paths.** `movie_2`'s scenes today
  write to hardcoded `out/movie_2/...` paths via `Scene.animate`.
  Phase 8 routes everything through `Scene.run(canvas, target)` so
  those scenes must stop owning their output path. Carrying the
  deferred Phase 5.6 cleanup here is the cleanest landing.

### 8.6 Effort

- Effort: ~6–8 h. Mechanical lift for ~20 scenes across
  `movie_3`/`movie_4`; one new `SvgFrameTarget`; registry and CLI
  branch removal. The two real design decisions are the
  `SvgFrameTarget` shape and frame-index semantics (see 8.5).

**Exit criteria:** all four movies' SCENES entries are
`Scene`-returning factories; `Scene.run(canvas, target)` is the
single entry point for every movie; `SELF_RENDERING` flag removed;
`scripts/render_svg.py` deleted; README has one "how to render"
section. `pytest` green; first/last-frame byte-diff clean against
the reference scenes captured in 8.5.

---

## Implementation order

Per `REFACTOR_PLAN2.md`:

```
Phase 0 (incl. quick wins) → Phase 1 → Phase 2 → Phase 4 → Phase 3 → Phase 5 (incl. 5.6) → Phase 6 → Phase 7 → Phase 8
```

Stability and safety net first; architectural refactors land on a
foundation that catches regressions; movie cleanup before test
consolidation; backend unification last so it targets a stable
surface.

## Risks & mitigations

| Risk | Mitigation |
| ---- | ---------- |
| Visual regression during geometry/transition refactor. | Phase 0.6 baseline + `test_visual_baseline.py`. |
| Renaming files breaks notebooks/gists you forgot about. | Compat wrappers at old paths through Phase 5; sunset in Phase 6. |
| `Scene.animate` exit-condition fix changes frame counts by ±1. | Snapshot diff catches; widen baseline to 3 frames if needed. |
| `pygame` requires a display on macOS. | Tests use `SDL_VIDEODRIVER=dummy` via `conftest.py`. |
| `pyaxidraw` is hard to install. | Optional extra (Phase 4.3). |
| `drawSvg` 1.x vs 2.x API drift. | Pin `<2` in `pyproject.toml`; migrate in its own PR. |
| Quick-win typo renames sweep wrong callers. | Each quick win is one commit; `git diff` is reviewable; `tests/test_imports.py` catches gross breakage. |

## Effort

- Phase 0: ~5 h (most done; remaining: smoke render, quick wins, baselines)
- Phase 1: ~3 h
- Phase 2: ~5 h
- Phase 4: ~4 h
- Phase 3: ~6 h
- Phase 5: ~3 h (5.1–5.5) + ~2 h (5.6 split restore)
- Phase 6: ~4 h
- Phase 7: ~6 h (Canvas abstraction + CLI unification)
- Phase 8: ~6–8 h (SVG Scene-lift + retire per-frame main shapes)

**Total: ~44 hours**, 9 increments.

## Out of scope (future ideas)

- A scene-timeline DSL replacing chained `change_pos / change_size /
  change_xyt` calls in `StatePym`.
- Switching the SVG renderer to `cairo` directly (`movie_4/short_2_cairo.py`
  hints at this).
- A higher-level "rotational symmetry" type (`RoseTrans` is a hint).
- Replacing bespoke transition functions with a proper easing library.
- Parallelising frame generation (each frame is independent except
  for cumulative `t`).
