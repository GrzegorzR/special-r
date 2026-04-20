"""AxiDraw plotter integration. Requires the optional `pyaxidraw` extra.

    pip install -e '.[plotter]'
"""
from __future__ import annotations


def print_svg(svg_file: str) -> None:
    """Send an SVG file to the connected AxiDraw plotter."""
    try:
        from pyaxidraw import axidraw
    except ImportError as exc:
        raise ImportError(
            "pyaxidraw is not installed. Install the 'plotter' extra: "
            "pip install -e '.[plotter]'"
        ) from exc

    ad = axidraw.AxiDraw()
    ad.plot_setup(svg_file)
    ad.plot_run()
