"""MCP server exposing pyramid animation primitives for LLM agents.

An LLM agent introspects available layouts/palettes/movements/transitions
via `list_*` tools, composes an `AnimationSpec` JSON, and calls
`render_scene` to obtain an MP4 path. See `server.py` for the tool surface
and `schema.py` for the spec shape.

v1 scope is pyramid-only scenes (generalisation of the
`scripts/render_mobile_loop.py` experiment). Trajectory-based
`PyramidMoving`, `RhombusFractal`, `Tiling`, SVG output, and scene
composition are out of scope.
"""

from special_r.mcp.schema import (
    AnimationSpec,
    LayoutSpec,
    MovementSpec,
    PaletteSpec,
    PostProcessSpec,
    RenderResult,
    RenderSpec,
    TransitionSpec,
)

__all__ = [
    "AnimationSpec",
    "LayoutSpec",
    "MovementSpec",
    "PaletteSpec",
    "PostProcessSpec",
    "RenderResult",
    "RenderSpec",
    "TransitionSpec",
]
