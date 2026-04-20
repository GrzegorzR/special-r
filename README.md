# special-r

A pygame-backed library for building geometric animations with stacked,
rotating, and morphing rectangles (pyramids, rhombus fractals, parametric
curve driven compositions).

See [`docs/DESCRIPTION.md`](docs/DESCRIPTION.md) for a tour of the
codebase and [`docs/REFACTOR_PLAN.md`](docs/REFACTOR_PLAN.md) for the
ongoing cleanup.

## Install

```sh
pip install -e '.[dev,plotter]'
```

- `dev` pulls in `pytest`, `Pillow` (used by the visual baseline test),
  and `ffmpeg-python` (used by `special_r.io.video`).
- `plotter` pulls in `pyaxidraw` for the AxiDraw plotter path.

`ffmpeg` must also be installed on `$PATH` for video assembly.

## Render a movie

```sh
# full movie → out/movie_1/
python scripts/render_movie.py movie_1

# one scene → out/movie_1/scene_3/
python scripts/render_movie.py movie_1 scene_3

# windowed playback, no output
python scripts/render_movie.py movie_1 scene_2 --display
```

Scene names come from the `SCENES` dict in each movie package's
`__init__.py` (e.g. `special_r/movie_1/__init__.py`).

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

Headless rendering needs `SDL_VIDEODRIVER=dummy`; it's also the default
inside `scripts/render_movie.py` when `--display` is not passed.

## Layout

- `special_r/` — maintained package.
  - `core/`, `io/`, `geometry/`, `compositions/`, `palettes/`,
    `utils/`, `svg/` — library code.
  - `movie_1/` — the one movie with scene-factory surface; driven by
    `scripts/render_movie.py`.
- `archive/` — historical scripts (movie_2, movie_3, movie_4, legacy
  examples). Not imported, not tested; kept for reference.
- `scripts/` — `render_movie.py`, `render_smoke.py`, `make_video.sh`.
