# `special-r` — Refactor Plan (final)

Five phases. Each is shippable on its own and does not break existing
movie scripts until the rename in Phase 3.

> Companion document: [`DESCRIPTION.md`](./DESCRIPTION.md) — issues
> referenced by `[#N]` in this plan are listed there.

## Goals

1. **Reproducible setup** — `pip install -e '.[dev]'` works from a
   clean checkout; `pytest` passes.
2. **Dead/broken code gone** — the files that don't even parse, the
   scratch files, the unused experiments are removed.
3. **One way to do each thing** — collapse the duplicated rotating-rect
   implementations (`BasicRect` + `RectStrange`) and the duplicated
   `Shape` classes (`special_r/Shape.py` + `movie_2/movie_2_objects.py`).
4. **PEP-8 module names** — `BasicRect.py` → `basic_rect.py`, etc.
5. **Centralised paths** — one helper for `fonts/`, `data/`, `out/`;
   no more relative-CWD literals.
6. **Movies render via one CLI**, not a tangle of `if __name__ == '__main__'`.

## Non-goals

- Changing the visual output of any movie.
- Replacing `pygame` / `drawSvg`.
- Adding a GUI/editor, type-checking gate, or CI pipeline (defer).
- Moving the package under `src/`. Flat layout is fine for this size.
- Moving movies out of the package. They stay under `special_r/movie_*/`.

## Decisions locked in

| Question | Decision | Why |
| -------- | -------- | --- |
| Layout | Flat — `special_r/` at repo root | Project is ~30 modules; `src/` adds friction with no payoff. |
| Movies in or out of `special_r/` | In | Keeps `from special_r.movie_1.scene_1 import …` working; lower churn. |
| Module naming | `snake_case.py` (PEP 8) | Standard; one mechanical rename. |
| Class naming | Keep PascalCase | Already correct; only file names change. |
| CI | None for now | Personal repo; `pytest` locally is enough. Re-evaluate after Phase 5. |
| Vendored `game_console.py` | Move to `utils/_vendor/`, exclude from lint | Honest labelling; don't churn external code. |
| Deprecation shim for renames | None | No external callers; commit history is enough. |
| `pyaxidraw` | Optional extra (`[plotter]`) | Hard to install on macOS; only one file uses it. |
| `matplotlib` | `dev` extra only | Used for visual debugging of transition curves. |

## Target layout

```
special-r/
├── pyproject.toml                ← new
├── README.md                     ← expanded after Phase 5
├── .gitignore                    ← + out/, *.mp4, *.gif, *.webp, etc.
├── data/                         ← unchanged
├── fonts/                        ← unchanged, accessed via paths.font_path()
├── docs/
│   ├── DESCRIPTION.md
│   └── REFACTOR_PLAN.md
├── scripts/
│   ├── render_movie.py           ← unified CLI
│   └── make_video.sh             ← was example_ffmpeg.sh
├── tests/
│   ├── test_imports.py
│   ├── test_transitions.py
│   ├── test_basic_rect.py
│   ├── test_pyramid.py
│   └── test_movies_smoke.py
└── special_r/
    ├── __init__.py
    ├── scene.py                  ← was Scene.py
    ├── basic_rect.py             ← merged BasicRect + PinRect + LoopRect
    ├── border_rect.py            ← was BorderRect.py
    ├── crazy_saw.py              ← was CrazySaw.py (after super() fix)
    ├── console_scene.py          ← was ConsoleScene.py
    ├── simulator.py              ← was Simulator.py
    ├── protocol.py               ← Drawable Protocol
    ├── pyramid/
    │   ├── pyramid.py
    │   ├── stock_drawer.py       ← was StockPyramidsDrawer.py
    │   ├── tiling.py             ← was Tiling.py
    │   └── state_pym.py          ← moved from examples/
    ├── shapes/
    │   ├── shape.py              ← was movie_2/movie_2_objects.py:Shape
    │   ├── rhombus.py            ← Rhombus, Triangle, ShapeB
    │   └── rhombus_fractal.py    ← RhombusFractal, HorRhombusFractal
    ├── svg/
    │   ├── element.py            ← was Element.py
    │   ├── transformation.py     ← was Transformation.py
    │   ├── shapes.py
    │   ├── random_bezier.py
    │   └── plotter.py            ← was svg_draw.py (axidraw isolated)
    ├── utils/
    │   ├── colorsets.py          ← bug-fixed (red imported)
    │   ├── parametric.py         ← was parametric_functions.py
    │   ├── transitions.py        ← create_*_transition_fun split out
    │   ├── callable.py           ← was callable_objects.py
    │   ├── video.py              ← merged gif_generation.py + gif_utils.py
    │   ├── paths.py              ← font_path(), data_path(), out_path()
    │   └── _vendor/
    │       ├── __init__.py
    │       ├── README.md         ← upstream URL + version
    │       └── game_console.py
    └── movie_1/ … movie_4/       ← unchanged location, cleaned imports
```

Files that **disappear**:

- `special_r/Shape.py` (`[#1]` — doesn't parse)
- `special_r/bazgroly.py` (`[#3]` — scratch)
- `special_r/RectStrange.py` (`[#6]` — superseded by `BasicRect`)
- `special_r/PinRect.py`, `LoopRect.py` (folded into `basic_rect.py`)
- `special_r/movie_5/` (empty)
- `special_r/examples/` (moved/deleted; see Phase 1)
- `cmd_testing.py` (`[#22]` — orphan turtle shell)
- Numbered `movie_4/{1,2,3,4,5,6}.py` get descriptive names
  (`rotating_glyph.py`, `glyph_grid.py`, …) or are deleted if they
  duplicate `short_*.py`.

---

## Phase 1 — boilerplate + delete dead code

Single PR. No behaviour change for anything that still works.

1.1 Add `pyproject.toml`:
    - `[build-system]` setuptools.
    - `[project]` metadata: name `special-r`, version `0.1.0`,
      Python `>=3.10`, `requires-python` constraint.
    - Runtime deps: `pygame>=2`, `numpy`, `colour`, `drawSvg<2`,
      `Pillow`, `imageio`, `xmltodict`, `ffmpeg-python`, `ffmpy`.
      (Pin lower bounds; let them float upward until something breaks.)
    - Optional extras: `plotter = ["pyaxidraw"]`,
      `dev = ["pytest>=7", "ruff>=0.5", "matplotlib"]`.
    - `[tool.setuptools.packages.find] where = ["."]  include =
      ["special_r*"]`.

1.2 Add `[tool.ruff]` config: line length 100, target-version py310,
    ignore `E741` (math single-letter vars), exclude
    `special_r/utils/_vendor/`.

1.3 Expand `.gitignore`: `out/`, `gif_*/`, `*.mp4`, `*.gif`, `*.webp`,
    `test12*.png`, `test12*.svg`, `pym*.png`, `.pytest_cache/`,
    `.ruff_cache/`.

1.4 Delete: `special_r/Shape.py`, `special_r/bazgroly.py`,
    `cmd_testing.py`, `special_r/movie_5/`. Verify no callers via
    `grep -R 'from special_r.Shape\|special_r.bazgroly\|movie_5'`.

1.5 Move `example_ffmpeg.sh` → `scripts/make_video.sh`. Add a
    one-line shebang/header.

1.6 Add `tests/test_imports.py` that walks every `.py` under
    `special_r/` (excluding `_vendor/`) and asserts each module
    imports without error. Use `importlib`. Expect failures only on
    files Phase 2 will fix; mark those `xfail` for now.

1.7 Verify: `pip install -e '.[dev]' && pytest` is green.

**Exit criteria:** repo installs cleanly, dead files gone, baseline
import test exists.

## Phase 2 — fix core bugs

Each fix is a one-file change with a corresponding test.

2.1 `utils/colorsets.py` (`[#10]`): add `red = Color('red')`. Remove
    unused `gray`. Drop the `asd()` Adobe-XML reader (called nowhere).

2.2 `utils/parametric_functions.py` (`[#11]`): delete `saw_function`
    (broken, no callers). Move `compare_transition_functions` into
    `tests/manual/test_visual.py` (skipped by default).

2.3 `CrazySaw.__init__` (`[#5]`): fix
    `super().__init__(x, y, x, y, w, h, r, color)` →
    `super().__init__(x, y, w, h, xp=x, yp=y, r=r, color=color)`.

2.4 `LoopRect` (`[#4]`): change parent class from `BasicRect` to
    `PinRect` so `pin()`/`unpin()` exist. Remove `print` debug noise.

2.5 `Simulator.sim_2` (`[#7]`): guard the trailing `print` with
    `if best_r is not None`.

2.6 `Scene.animate` (`[#8]`): rename `save_range=(start, end)`
    parameter to make intent explicit; exit when `self.c >= end`.
    Sweep all callers (~15) — every movie scene + `Tiling.animate`.

2.7 Un-xfail the now-fixed entries in `tests/test_imports.py`. Add
    `tests/test_transitions.py` covering `create_transition_fun`,
    `create_smooth_transition_fun`, `create_linear_transition_fun` at
    `t<t0`, `t==t0`, midpoint, `t==t1`, `t>t1`.

**Exit criteria:** every module imports; transition functions tested.

## Phase 3 — paths + protocol + snake_case rename

3.1 Add `special_r/protocol.py`:

    ```python
    from typing import Protocol, runtime_checkable
    import pygame

    @runtime_checkable
    class Drawable(Protocol):
        def update(self, dt: float) -> None: ...
        def draw(self, surface: pygame.Surface) -> None: ...
    ```

    Type-hint `Scene.objects: list[Drawable]`. Don't enforce at
    runtime.

3.2 Add `special_r/utils/paths.py`:

    ```python
    from pathlib import Path
    REPO_ROOT = Path(__file__).resolve().parents[2]
    def font_path(name: str) -> str: return str(REPO_ROOT / "fonts" / name)
    def data_path(name: str) -> str: return str(REPO_ROOT / "data" / name)
    def out_path(*parts: str) -> str: return str(REPO_ROOT / "out" / Path(*parts))
    ```

    Sweep `'fonts/...'`, `'data/...'`, `'out/...'` literals to use
    these helpers.

3.3 `git mv` PascalCase files to snake_case in one commit. No code
    edits in the same commit other than updating import paths. Tools
    to verify nothing slipped:

    ```sh
    grep -RnE 'from special_r\.[A-Z]' special_r/
    grep -RnE 'import special_r\.[A-Z]' special_r/
    ```

3.4 Move `special_r/examples/state_pym.py` → `special_r/pyramid/state_pym.py`
    (`[#14]`). Delete the rest of `examples/` after confirming nothing
    imports it.

3.5 Move `special_r/movie_2/movie_2_objects.py` →
    `special_r/shapes/{shape.py, rhombus.py, rhombus_fractal.py}`,
    splitting on class boundaries. Move
    `movie_2/movie_2_fun.py:line_intersection` →
    `special_r/utils/geometry.py`.

3.6 Move `special_r/utils/game_console.py` →
    `special_r/utils/_vendor/game_console.py`. Add
    `_vendor/__init__.py` and `_vendor/README.md` documenting upstream
    repo + commit hash. Add `_vendor/` to `[tool.ruff] exclude`.

3.7 Run `tests/test_imports.py`; fix import paths until green.

**Exit criteria:** PEP-8 module names everywhere, central path
helpers in use, no relative-CWD literals.

## Phase 4 — collapse duplicates

4.1 Delete `special_r/RectStrange.py` (`[#6]`) after verifying no
    callers and that `BasicRect` covers all of its behaviour. Port
    the debug-arrow drawing into `BasicRect.draw_debug(surface)`
    behind a `self.debug=False` flag if anything will use it; if not,
    drop it.

4.2 Merge `basic_rect.py` + `pin_rect.py` + `loop_rect.py` into a
    single `special_r/basic_rect.py` (~250 LOC). Keep the
    `BasicRect` → `PinRect` → `LoopRect` inheritance chain; just
    co-locate so the physics reads end-to-end. Update import paths.

4.3 Split `utils/parametric.py`: keep parametric curves
    (`circle_clockwise`, `LissajousCurve`, `ParametricSegment`,
    `ParametricCircle`) in `parametric.py`; move `create_*_transition_fun`
    + `concatenate_functions` to `utils/transitions.py`. Update
    imports.

4.4 Merge `utils/gif_generation.py` + `utils/gif_utils.py` →
    `utils/video.py`. Pick one of `ffmpeg`/`ffmpy` and drop the
    other from `pyproject.toml`.

4.5 Move axidraw out of `svg/svg_draw.py` to `svg/plotter.py` and
    have it raise an informative `ImportError` if `pyaxidraw` isn't
    installed. The non-axidraw helpers (`add_roz`, `draw_roz`) stay
    in `svg/draw.py`.

**Exit criteria:** no duplicate `Shape`/`Rect` classes, single video
helper, optional plotter dep.

## Phase 5 — CLI + tests + README

5.1 `scripts/render_movie.py`:

    ```sh
    python scripts/render_movie.py movie_1               # full movie
    python scripts/render_movie.py movie_1 scene_3       # one scene
    python scripts/render_movie.py movie_2 --display     # live window
    ```

    Each `special_r/movie_N/__init__.py` exposes:

    ```python
    SCENES = {'scene_1': get_scene_1_obj, 'scene_2': get_scene_2_obj, …}
    FULL = render_full   # optional, for orchestrators like movie_1
    ```

    The CLI imports the module, calls the factory, and routes to
    `s.save_frames(out)` (default) or `s.display()` (`--display`).

5.2 Replace per-scene `if __name__ == '__main__': scene_X()` blocks
    with one-line delegation to the CLI (or just delete the
    `__main__` blocks — CLI is the new entry point).

5.3 Tests:
    - `tests/test_basic_rect.py` — instantiate, run `update(0.1)` 100×
      with no motion, assert vertices return to start within `1e-6`.
    - `tests/test_pyramid.py` — `Pyramid(height=N).rects` has length
      `N`; each layer is `scale × prev`.
    - `tests/test_movies_smoke.py` — every scene factory: instantiate,
      call `update(0.05)` 10× against an off-screen surface, assert no
      exception. No pixel comparison.

    Use `SDL_VIDEODRIVER=dummy` in `conftest.py` so pygame works
    headlessly.

5.4 Expand `README.md`:
    - One-line install: `pip install -e '.[dev,plotter]'`.
    - Render a movie: `python scripts/render_movie.py movie_1`.
    - Assemble video: `bash scripts/make_video.sh out/movie_1`.
    - Link to `docs/DESCRIPTION.md`.

**Exit criteria:** one command renders any movie; smoke tests pass
headlessly; README shows the workflow.

---

## Cross-cutting cleanups (do as you touch each file)

- Replace `from … import *` (`[#19]`) with explicit imports.
- Drop unused imports (`itertools`, `tanh`, etc.) flagged by `ruff`.
- Drop dead `print` statements (`LoopRect`, `RectStrange`, `Simulator`,
  `RhombusFractal`).
- Replace `'{}/pym{}.png'.format(out, str(c).zfill(4))` with
  `f'{out}/pym{c:04d}.png'`.
- Replace `os.path.exists` + `os.makedirs` two-step with
  `Path(...).mkdir(parents=True, exist_ok=True)`.
- Hard-coded image sizes (1920×1080, 800×800) move to module-level
  constants in the relevant movie module.

## Risks & mitigations

| Risk | Mitigation |
| ---- | ---------- |
| Renaming files breaks notebooks/gists you forgot about. | `git mv` keeps history; the changes are mechanical and easy to revert. |
| Movie output changes after the `Scene.animate` fix (`[#8]`). | Render each movie before and after Phase 2; hash PNGs; diff. A 1-frame difference is acceptable. |
| `pygame` requires a display on macOS. | Tests use `SDL_VIDEODRIVER=dummy`. Local rendering still uses real display. |
| `pyaxidraw` is hard to install. | Optional extra (Phase 4.5). |
| `drawSvg` 1.x vs 2.x API drift. | Pin `<2` for now; migrate later in its own PR. |

## Effort

- Phase 1: ~2 h
- Phase 2: ~3 h
- Phase 3: ~4 h (rename + grep-fix loop dominates)
- Phase 4: ~3 h
- Phase 5: ~3 h

**Total: ~15 hours**, ship-able in 5 increments.

## Out of scope (future ideas)

- A scene-timeline DSL replacing chained `change_pos / change_size /
  change_xyt` calls in `StatePym`.
- Switching the SVG renderer to `cairo` directly (`movie_4/short_2_cairo.py`
  hints at this).
- A higher-level "rotational symmetry" type (`RoseTrans` is a hint).
- Replacing bespoke transition functions with a proper easing library.
- Parallelising frame generation (each frame is independent except
  for cumulative `t`).
