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

PNG output from `drawSvg` scenes (e.g. `grid_r_order_5`, all of
`movie_4`) also needs a system Cairo library for `CairoSVG`
(`brew install cairo` on macOS, `apt install libcairo2` on Debian).
Without it, SVG output still works but `savePng` raises a runtime
error.

## Assemble an MP4

```sh
bash scripts/make_video.sh out/movie_1 movie_1.mp4
```

Or, programmatically:

```sh
python -m special_r.io.video frames-to-mp4 out/movie_1 movie_1.mp4
```

## MCP pyramid-scene server

`special_r.mcp` exposes the pyramid animation primitives to an LLM
agent over the Model-Context-Protocol (stdio JSON-RPC, built on the
official `mcp` Python SDK). An agent composes an `AnimationSpec` and
gets back an MP4.

**For agents:** start with [`docs/MCP_AGENT_GUIDE.md`](docs/MCP_AGENT_GUIDE.md)
— it has decision tables for loops/layouts, worked JSON recipes for
`phase_field_orbit`, `loop_then_morph`, and the `phases` timeline,
plus the hard rules (slot counts, even `num_keyframes`, twist bounds).

### Run the server

```sh
python -m special_r.mcp                     # stdio MCP server
python -m special_r.mcp describe            # dump the spec's JSON Schema
python -m special_r.mcp catalog             # dump all catalogues
python -m special_r.mcp render path.json    # dev-mode: render a spec to mp4
python -m special_r.mcp preview path.json   # dev-mode: render frame 0 only
```

### Tool surface

| Tool | Purpose |
| ---- | ------- |
| `describe_spec` | Returns the full JSON Schema for `AnimationSpec`. |
| `list_layouts` / `list_palettes` / `list_borders` / `list_movements` / `list_transitions` | Enumerate available variants with parameters. |
| `list_patterns` | Composition idioms: `loop_then_morph` movement and the `phases` timeline. |
| `list_size_presets` / `list_post_transforms` | Tile sizes and ffmpeg post-transforms. |
| `preview_frame(spec, frame_index=0)` | Renders one PNG cheaply for sanity-check. |
| `render_scene(spec)` | Runs the full pipeline → PNG frames + MP4. |

### Example spec

```json
{
  "name": "mobile_loop",
  "img_size": [1920, 1080],
  "fps": 60,
  "height": 13,
  "layout":     { "type": "irregular_scene_5_2" },
  "palette":    { "type": "scene_1_colorsets" },
  "borders":    { "type": "scene_1_borders" },
  "movement":   { "type": "xyt_walk_4dir", "twist": 0.025, "num_keyframes": 8, "phase": "by_index" },
  "transition": { "type": "smooth", "transition_time": 0.75 },
  "render":     {
    "target": "mp4",
    "post": { "rotate_cw": 1, "zoom": 1.25, "crop": [1080, 1920] }
  }
}
```

Saved as `spec.json`, render with:

```sh
python -m special_r.mcp render spec.json
```

Output goes to `out/mcp/mobile_loop/mobile_loop.mp4`.

Typical agent flow: `describe_spec` → `list_*` → compose spec →
`preview_frame` → `render_scene`. Cycle length in seconds is derived
from `movement.num_keyframes * transition.transition_time`; frame
count is `fps * cycle_seconds`. See
[`scripts/render_mobile_loop.py`](scripts/render_mobile_loop.py) for
a Python-side example that builds the same spec programmatically.

v1 scope is pyramid-only scenes; trajectory-based `PyramidMoving`,
`RhombusFractal`, `TilingRects`, heterogeneous scene composition, and
SVG output are out of scope.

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
