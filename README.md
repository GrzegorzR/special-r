# special-r

A Python library for procedural geometric animation: rotating and
morphing rectangles, stacked pyramids, rhombus fractals, and SVG
rose-pattern compositions.

See [`docs/DESCRIPTION.md`](docs/DESCRIPTION.md) for a tour of the
codebase and [`docs/REFACTOR_PLAN.md`](docs/REFACTOR_PLAN.md) for the
ongoing cleanup (current state: Phase 5.6 shipping — Phase 7 Canvas
abstraction planned).

## Two rendering universes

`special-r` ships two render backends today, each with its own CLI:

| Backend | Driven by | Movies | Output |
| ------- | --------- | ------ | ------ |
| `pygame` + `pygame.gfxdraw` | `scripts/render_movie.py` | `movie_1`, `movie_2` | PNG frame sequences |
| `drawSvg`                   | `scripts/render_svg.py`   | `movie_3`, `movie_4` | SVG / PNG artwork |

Phase 7 will unify both behind a `Canvas` protocol and retire the
split. Until then the two CLIs are sibling entry points with
identical `movie [scene]` shape.

## Install

```sh
pip install -e '.[dev,plotter]'
```

- `dev` pulls in `pytest`, `Pillow` (used by the visual baseline
  test), and `matplotlib`.
- `plotter` pulls in `pyaxidraw` for the AxiDraw plotter path.

`ffmpeg` must also be installed on `$PATH` for video assembly.

Optional third-party packages used by a few scenes but not in
`pyproject.toml`: `scipy` (`movie_2/mvp_scene.py`, `movie_4/scene_6`),
`planar` (`movie_4/short_2.py`, `short_3.py`), `cairo`
(`movie_4/short_2_cairo.py`). Scenes that need them are excluded from
their movie's `SCENES` registry.

## Render a pygame movie

```sh
# factory-style: CLI owns the output path
python scripts/render_movie.py movie_1                       # full movie → out/movie_1/
python scripts/render_movie.py movie_1 scene_3               # one scene → out/movie_1/scene_3/
python scripts/render_movie.py movie_1 scene_2 --display     # windowed playback

# self-rendering: each scene writes to its own hardcoded out/movie_2/…
python scripts/render_movie.py movie_2 scene_1               # one scene → out/movie_2/scene_1/
python scripts/render_movie.py movie_2                       # every scene in registry order
```

Scene names come from the `SCENES` dict in the movie package's
`__init__.py`. `movie_1` entries are zero-arg factories returning a
`Scene`; `movie_2` entries are zero-arg self-rendering callables that
invoke `Scene.animate` internally. The CLI detects both conventions
(see `SELF_RENDERING` flag in `special_r/movie_2/__init__.py`).

`--display` requires `movie_1`-style factories and a real SDL display
(no headless).

## Render an SVG movie

```sh
python scripts/render_svg.py movie_3 order_2                 # one scene
python scripts/render_svg.py movie_3                         # all scenes in movie_3
python scripts/render_svg.py movie_4 scene_1                 # one scene in movie_4
```

Output locations are hardcoded inside each wrapper (typically
`out/movie_<n>/<scene>/`).

### Known issue: drawSvg on Python 3.13

The SVG scenes built on `special_r.svg.Transformation` rely on
`copy.deepcopy` over `drawSvg<2` `Text` nodes. On Python 3.13 this
fails with `TypeError: Text.__new__() missing 1 required positional
argument: 'text'` because `drawSvg` 1.x's node classes have a
positional `__new__` signature that the stdlib `copy` module can't
reconstruct. The CLI, registries, and module imports are all green;
the failure is in the underlying SVG build pipeline and is outside
the scope of Phase 5.6. Workarounds (not yet applied): run on Python
3.12, or patch `svg/Transformation.py` to avoid `deepcopy` (planned
for Phase 7 when the Canvas abstraction replaces it).

## Assemble an MP4

```sh
bash scripts/make_video.sh out/movie_1 movie_1.mp4
```

Or, programmatically:

```sh
python -m special_r.io.video frames-to-mp4 out/movie_1 movie_1.mp4
```

## Tests

```sh
SDL_VIDEODRIVER=dummy pytest -q
```

Headless rendering needs `SDL_VIDEODRIVER=dummy`; the render CLIs set
it automatically when `--display` is not passed.

## Layout

- `special_r/` — maintained package.
  - `core/`, `io/`, `geometry/`, `compositions/`, `palettes/`,
    `utils/`, `svg/` — library code.
  - `movie_1/` — pygame factory-style scenes, driven by
    `scripts/render_movie.py`.
  - `movie_2/` — pygame self-rendering scenes, driven by
    `scripts/render_movie.py`.
  - `movie_3/`, `movie_4/` — drawSvg scenes, driven by
    `scripts/render_svg.py`.
- `scripts/` — `render_movie.py`, `render_svg.py`, `render_smoke.py`,
  `make_video.sh`.
- `docs/` — project description and refactor plan.
