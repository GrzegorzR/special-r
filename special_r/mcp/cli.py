"""Dual-mode CLI for the MCP pyramid-scene server.

Modes:

    python -m special_r.mcp                  # default: run stdio MCP server
    python -m special_r.mcp serve            # explicit form
    python -m special_r.mcp render SPEC.json # dev-mode: render spec without MCP
    python -m special_r.mcp preview SPEC.json [--frame N]
    python -m special_r.mcp describe         # dump the AnimationSpec JSON Schema
    python -m special_r.mcp catalog          # dump all catalogues as JSON

Dev-mode commands exist so the same code path can be driven from
shell scripts / CI without an MCP client attached.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from special_r.mcp import catalog as catalog_mod
from special_r.mcp.generator import render, render_single_frame
from special_r.mcp.schema import AnimationSpec, animation_spec_json_schema
from special_r.mcp.server import app


def _load_spec(path: str | Path) -> AnimationSpec:
    data = json.loads(Path(path).read_text())
    return AnimationSpec.model_validate(data)


def _cmd_serve(_args: argparse.Namespace) -> int:
    app.run()
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    spec = _load_spec(args.spec)
    out_root = Path(args.out_root) if args.out_root else None
    result = render(spec, out_root=out_root)
    print(json.dumps(result.model_dump(), indent=2, default=str))
    return 0


def _cmd_preview(args: argparse.Namespace) -> int:
    spec = _load_spec(args.spec)
    out_root = Path(args.out_root) if args.out_root else None
    path = render_single_frame(spec, frame_index=args.frame, out_root=out_root)
    print(json.dumps({"path": str(path), "frame_index": args.frame}, indent=2))
    return 0


def _cmd_describe(_args: argparse.Namespace) -> int:
    print(json.dumps(animation_spec_json_schema(), indent=2))
    return 0


def _cmd_catalog(_args: argparse.Namespace) -> int:
    print(json.dumps(catalog_mod.ALL_CATALOGUES, indent=2))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="special_r.mcp",
        description="MCP pyramid-scene server / dev CLI.",
    )
    sub = parser.add_subparsers(dest="command")

    p_serve = sub.add_parser("serve", help="Run the stdio MCP server (default).")
    p_serve.set_defaults(func=_cmd_serve)

    p_render = sub.add_parser("render", help="Render an animation spec to PNG+MP4.")
    p_render.add_argument("spec", help="Path to an AnimationSpec JSON file.")
    p_render.add_argument("--out-root", default=None, help="Override output root directory.")
    p_render.set_defaults(func=_cmd_render)

    p_preview = sub.add_parser("preview", help="Render a single frame from a spec.")
    p_preview.add_argument("spec", help="Path to an AnimationSpec JSON file.")
    p_preview.add_argument("--frame", type=int, default=0, help="Frame index (default 0).")
    p_preview.add_argument("--out-root", default=None, help="Override output root directory.")
    p_preview.set_defaults(func=_cmd_preview)

    p_describe = sub.add_parser("describe", help="Print AnimationSpec JSON Schema.")
    p_describe.set_defaults(func=_cmd_describe)

    p_catalog = sub.add_parser("catalog", help="Print all catalogues as JSON.")
    p_catalog.set_defaults(func=_cmd_catalog)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        # no subcommand -> default to serve (classic MCP invocation).
        return _cmd_serve(args)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
