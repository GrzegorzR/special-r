"""MCP server smoke tests: tool registration and tool bodies."""
from __future__ import annotations

import inspect

from special_r.mcp import catalog
from special_r.mcp.server import (
    _all_tools,
    describe_spec,
    list_layouts,
    list_movements,
    list_palettes,
    list_patterns,
    list_transitions,
    preview_frame,
    render_scene,
)


EXPECTED_TOOLS = {
    "list_layouts",
    "list_palettes",
    "list_borders",
    "list_movements",
    "list_transitions",
    "list_size_presets",
    "list_post_transforms",
    "list_patterns",
    "describe_spec",
    "render_scene",
    "preview_frame",
}


def test_all_expected_tools_registered():
    tools = _all_tools()
    assert EXPECTED_TOOLS <= set(tools.keys())


def test_list_tools_return_nonempty_catalogues():
    assert list_layouts() == catalog.LAYOUTS
    assert list_palettes() == catalog.PALETTES
    assert list_movements() == catalog.MOVEMENTS
    assert list_transitions() == catalog.TRANSITIONS
    assert list_patterns() == catalog.PATTERNS


def test_describe_spec_returns_json_schema():
    schema = describe_spec()
    assert schema["title"] == "AnimationSpec"
    assert "properties" in schema


def test_render_and_preview_signatures_take_dict_spec():
    sig_render = inspect.signature(render_scene)
    sig_preview = inspect.signature(preview_frame)
    # First argument is `spec` in both cases.
    assert next(iter(sig_render.parameters)) == "spec"
    assert next(iter(sig_preview.parameters)) == "spec"
