---
name: pyramid-animations
description: Compose and render looping pyramid animations for the `special-r` project without needing the MCP server. Use when the user asks to generate, render, preview, or design a pyramid / geometric animation, or mentions AnimationSpec, the MCP renderer, quartet_orbit, chuck_walk, or movie_1-style scenes. Produces an AnimationSpec JSON and drives `python -m special_r.mcp` to render MP4 + PNG frames.
---

# Pyramid animations (MCP-free equivalent)

This skill is the file-based equivalent of the `special-r` MCP server
at `special_r/mcp/server.py`. It does the same job — pick layouts /
palettes / movements / transitions, compose an `AnimationSpec`,
preview a frame, render the loop — but uses the CLI
`python -m special_r.mcp <subcommand>` instead of stdio MCP tools.

Repo assumption: run commands from the project root with the repo's
`.venv` on PATH (or just call the interpreter inside it). All output
goes to `out/mcp/<spec.name>/` unless `--out-root` is set.

## Read the full guide first

Before composing a spec, read [docs/MCP_AGENT_GUIDE.md](../../../docs/MCP_AGENT_GUIDE.md).
It is the canonical reference and covers everything this skill points
at: the decision tables for movements / layouts / transitions, the
hard rules (e.g. `xyt_walk_4dir.num_keyframes` must be even), the
recipes, the composition idioms from `movie_1`, and the common errors.
This SKILL.md only lists the CLI mechanics and the discovery flow —
**do not try to reinvent specs from the catalogue alone**, always
cross-check them against MCP_AGENT_GUIDE.

## MCP tool → CLI mapping

| MCP tool               | CLI equivalent                                                    |
| ---------------------- | ----------------------------------------------------------------- |
| `describe_spec()`      | `python -m special_r.mcp describe`                                |
| `list_layouts()` etc.  | `python -m special_r.mcp catalog \| jq '.layouts'`                |
| `list_patterns()`      | `python -m special_r.mcp catalog \| jq '.patterns'`               |
| `preview_frame(spec)`  | `python -m special_r.mcp preview spec.json [--frame N]`           |
| `render_scene(spec)`   | `python -m special_r.mcp render spec.json`                        |

All eight catalogues (`layouts`, `palettes`, `borders`, `movements`,
`transitions`, `size_presets`, `post_transforms`, `patterns`) live
under the single `catalog` subcommand. Select one with `jq`.

All commands write clean JSON on stdout (the pygame banner is
suppressed via `PYGAME_HIDE_SUPPORT_PROMPT=1` inside `__main__.py`),
so everything pipes cleanly.

## Workflow

Copy this checklist when the user asks for an animation:

```
- [ ] 1. Read MCP_AGENT_GUIDE.md (skim decision tables + recipes)
- [ ] 2. Enumerate catalogues: `python -m special_r.mcp catalog`
- [ ] 3. Pick layout + movement + transition + palette
- [ ] 4. Compose AnimationSpec JSON (save to /tmp/<name>.json)
- [ ] 5. Dry-run validate: `python -m special_r.mcp describe` — match types
- [ ] 6. Preview frame 0: `python -m special_r.mcp preview /tmp/<name>.json`
- [ ] 7. If OK, render: `python -m special_r.mcp render /tmp/<name>.json`
- [ ] 8. Report output paths to the user
```

Steps 5 and 6 are cheap (<2s); skip them only when re-rendering an
already-validated spec.

## AnimationSpec skeleton

Every spec has the same shape. Fill in the unions and keep defaults
portrait (1080x1920 @ 60 fps):

```json
{
  "name": "my_scene",
  "img_size": [1080, 1920],
  "bg_color": "#181822",
  "fps": 60,
  "height": 13,
  "scale": 0.92,
  "layout":     { "type": "uniform_grid", "rows": 6, "cols": 4, "tile_size": [195, 195], "margin": 100 },
  "palette":    { "type": "named", "name": "blue_crystal_vienna" },
  "borders":    { "type": "single", "color": "#081018" },
  "movement":   { "type": "xyt_walk_4dir", "twist": 0.04, "num_keyframes": 8, "phase": "wave" },
  "transition": { "type": "smooth", "transition_time": 0.5 },
  "render":     { "target": "mp4", "post": {} }
}
```

Every nested object is a discriminated union keyed on `type` — get
the full schema from `describe` if a field is unclear. The schema is
the source of truth.

## Cheapest path for "just make something"

When the user is vague ("generate a cool pyramid scene"), default to
one of the two `movie_1`-derived idioms documented in the guide —
they're the most reliably good-looking:

- **quartet_orbit** — 2x2 `uniform_grid` + `phase_field_orbit` with
  `wavelength_cols=cols, wavelength_rows=rows` + `linear` transition.
  See [docs/MCP_AGENT_GUIDE.md](../../../docs/MCP_AGENT_GUIDE.md#composition-idioms-from-movie_1).
- **chuck_walk** — dense 8x4 `uniform_grid` (tile_size ~160) +
  `xyt_walk_4dir` with `phase="wave"` + `smooth` transition.

Runnable reference specs for both live in
`scripts/render_mcp_samples.py` as `sample_quartet_orbit` and
`sample_chuck_tiled`. Invoke via `python scripts/render_mcp_samples.py
sample_quartet_orbit` when the user wants a one-liner.

## Rendering output

After `render` succeeds the JSON on stdout includes:

- `output_path` — absolute path to the MP4.
- `frame_dir`  — PNG frames (kept, also used for re-encoding).
- `frames`, `duration_s`, `fps`, `img_size` — the echoed spec.

Default destination: `out/mcp/<spec.name>/`. Override with
`--out-root <dir>` when writing to a specific location.

A typical render takes 10-40s for a 2s loop at 60 fps on portrait
canvas; don't leave it in the foreground forever — if a render blocks
>2 min, interrupt and check frame count in `frame_dir/`.

## Common failure modes

| Symptom                                        | Fix                                                                 |
| ---------------------------------------------- | ------------------------------------------------------------------- |
| `ValidationError: discriminator 'type' ...`    | missing/unknown `type` on a union — run `describe` to confirm id    |
| `xyt_walk_4dir.num_keyframes must be even`     | round up to next even int (hard rule in MCP_AGENT_GUIDE)            |
| tiles clipping outside canvas                  | reduce `height`, `scale`, or `twist`; increase `margin`             |
| visible stutter between keyframes              | use `transition.type = "linear"` (continuous motion needs it)       |
| slots != pyramid count in `phases` timeline    | every phase's layout must produce the same slot count               |

Full error catalogue: [docs/MCP_AGENT_GUIDE.md#common-errors-and-fixes](../../../docs/MCP_AGENT_GUIDE.md#common-errors-and-fixes).

## When to use what

- User says "generate / render / animate ...": this skill.
- User says "run the MCP server" / configures an MCP client: hand
  them `python -m special_r.mcp` (same process, stdio transport).
- User wants a pygame-based, hand-authored `movie_1` scene rendered:
  use `scripts/render_movie.py movie_1 --scenes scene_2` — that's a
  different universe (see `scripts/render_movie_1_all.py` for the
  full `movie_1` batch).

## Additional resources

- [docs/MCP_AGENT_GUIDE.md](../../../docs/MCP_AGENT_GUIDE.md) — the deep reference.
- `special_r/mcp/schema.py` — Pydantic models; ultimate source of truth for every field.
- `scripts/render_mcp_samples.py` — 16 worked-example spec factories.
