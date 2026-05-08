"""MCP (stdio) server exposing the pyramid scene generator to LLM agents.

Tool surface:

    list_layouts()         -> metadata for each LayoutSpec variant
    list_palettes()        -> metadata for each PaletteSpec variant
    list_borders()         -> metadata for each BorderSpec variant
    list_movements()       -> metadata for each MovementSpec variant
    list_transitions()     -> metadata for each TransitionSpec variant
    list_size_presets()    -> canonical tile sizes used across scene_1
    list_post_transforms() -> post-processing transforms supported by encode_mp4
    describe_spec()        -> JSON Schema for the full AnimationSpec
    render_scene(spec)     -> renders PNG frames + MP4, returns output paths
    preview_frame(spec, frame_index)
                           -> renders a single frame, returns the PNG path

Run with `python -m special_r.mcp` (stdio transport). The module-level
`app` is a `FastMCP` instance so the same server can be imported and
mounted by other transports (e.g. HTTP) without changes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from special_r.mcp import catalog
from special_r.mcp.generator import render, render_single_frame
from special_r.mcp.schema import (
    AnimationSpec,
    RenderResult,
    animation_spec_json_schema,
)


app = FastMCP(
    name="special-r",
    instructions=(
        "Pyramid animation renderer. Default canvas is portrait 1080x1920 at "
        "60 fps. Typical flow: call describe_spec() for the full JSON Schema, "
        "use list_layouts/list_palettes/list_movements/list_transitions/"
        "list_patterns to enumerate options, compose an AnimationSpec, "
        "preview a single frame with preview_frame(), then render the full "
        "loop with render_scene(). For 'loop -> morph -> loop' pieces use "
        "either the `loop_then_morph` movement or the top-level "
        "AnimationSpec.phases timeline (see list_patterns, which also "
        "describes the `quartet_orbit` and `chuck_walk` idioms lifted "
        "from movie_1/scene_2 and movie_1/scene_3). Read "
        "docs/MCP_AGENT_GUIDE.md for recipes, decision tables, and hard rules. "
        "Output is written to out/mcp/<name>/ by default; clients may specify "
        "a different out_root."
    ),
)


def _as_spec(spec: dict | AnimationSpec) -> AnimationSpec:
    if isinstance(spec, AnimationSpec):
        return spec
    return AnimationSpec.model_validate(spec)


@app.tool()
def list_layouts() -> list[dict]:
    """Return available layout generators and their parameters."""
    return list(catalog.LAYOUTS)


@app.tool()
def list_palettes() -> list[dict]:
    """Return available palette generators (per-pyramid colour lists)."""
    return list(catalog.PALETTES)


@app.tool()
def list_borders() -> list[dict]:
    """Return available border-colour generators."""
    return list(catalog.BORDERS)


@app.tool()
def list_movements() -> list[dict]:
    """Return available movement keyframe-cycle builders."""
    return list(catalog.MOVEMENTS)


@app.tool()
def list_transitions() -> list[dict]:
    """Return available transition (tween) functions."""
    return list(catalog.TRANSITIONS)


@app.tool()
def list_size_presets() -> list[dict]:
    """Return canonical tile-size presets used in the built-in layouts."""
    return list(catalog.SIZE_PRESETS)


@app.tool()
def list_post_transforms() -> list[dict]:
    """Return post-processing transforms applied by encode_mp4."""
    return list(catalog.POST_TRANSFORMS)


@app.tool()
def list_patterns() -> list[dict]:
    """Return composition patterns for loop+morph timelines.

    Describes the two ways to author a "loop then morph then loop" piece:
    the `loop_then_morph` movement (simpler) and the top-level
    `AnimationSpec.phases` timeline (more flexible).
    """
    return list(catalog.PATTERNS)


@app.tool()
def describe_spec() -> dict:
    """Return the full JSON Schema for AnimationSpec.

    Use this once to learn the shape of the argument to render_scene /
    preview_frame. Every nested union is discriminated by a `type` field.
    """
    return animation_spec_json_schema()


@app.tool()
def render_scene(spec: dict, out_root: str | None = None) -> dict:
    """Render `spec` to PNG frames + MP4 (unless target=png_sequence).

    Returns a RenderResult dict with `output_path`, `frame_dir`, `frames`,
    `duration_s`, `fps`, `img_size`, and the echoed `spec`.
    """
    animation_spec = _as_spec(spec)
    root = Path(out_root) if out_root else None
    result: RenderResult = render(animation_spec, out_root=root)
    return result.model_dump()


@app.tool()
def preview_frame(
    spec: dict,
    frame_index: int = 0,
    out_root: str | None = None,
) -> dict:
    """Render a single frame from `spec` without encoding to MP4.

    Cheap for iteration. Returns `{"path": <abs png path>, "frame_index": i}`.
    """
    animation_spec = _as_spec(spec)
    root = Path(out_root) if out_root else None
    path = render_single_frame(animation_spec, frame_index=frame_index, out_root=root)
    return {"path": str(path), "frame_index": frame_index}


def _all_tools() -> dict[str, Any]:
    """Introspection helper used by tests; returns FastMCP's registered tools."""
    return {t.name: t for t in app._tool_manager._tools.values()}  # type: ignore[attr-defined]


def main() -> None:
    """Entry point for `python -m special_r.mcp` stdio server."""
    app.run()


if __name__ == "__main__":
    main()
