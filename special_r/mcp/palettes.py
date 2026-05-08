"""Palette generators: turn palette specs into per-pyramid colour lists.

Each builder returns a list of length `n_pyramids`, where each entry is
itself a list of hex strings of length `height` (or shorter — `Pyramid`
cycles by `n % len(self.colors)` internally).
"""

from __future__ import annotations

from colour import Color

from special_r.mcp.schema import (
    BorderSpec,
    GradientBorderPalette,
    GradientPalette,
    MatchFillBorder,
    NamedPalette,
    PaletteSpec,
    Scene1BordersPalette,
    Scene1ColorsetsPalette,
    SingleBorderPalette,
    SingleColorPalette,
)
from special_r.movie_1.scene_1 import (
    get_borders_colors as scene_1_border_colors,
    get_colorset as scene_1_colorset,
)
from special_r.palettes.named import (
    blue_crystal_vienna,
    chinskie,
    colors_range_hex,
    colorset_little_sad_boy_aka_lsd,
    mech_keyboard,
    nikifor_1,
    schiele_1,
    to_zdjecie,
    vienna_strips,
    vienna_wom,
)


_NAMED: dict[str, list[str]] = {
    "vienna_wom": vienna_wom,
    "vienna_strips": vienna_strips,
    "blue_crystal_vienna": blue_crystal_vienna,
    "schiele_1": schiele_1,
    "mech_keyboard": mech_keyboard,
    "nikifor_1": nikifor_1,
    "to_zdjecie": to_zdjecie,
    "chinskie": chinskie,
    "colorset_little_sad_boy_aka_lsd": colorset_little_sad_boy_aka_lsd,
}


def _gradient(start: str, end: str, n: int) -> list[str]:
    return colors_range_hex(Color(start), Color(end), n)


def build_palettes(spec: PaletteSpec, n_pyramids: int, height: int) -> list[list[str]]:
    """Return `n_pyramids` colour lists of length `height`."""
    if isinstance(spec, Scene1ColorsetsPalette):
        sets = scene_1_colorset(height)
        return [sets[i % len(sets)] for i in range(n_pyramids)]

    if isinstance(spec, NamedPalette):
        palette = _NAMED[spec.name]
        return [list(palette) for _ in range(n_pyramids)]

    if isinstance(spec, GradientPalette):
        forward = _gradient(spec.start, spec.end, height)
        reverse = list(reversed(forward))
        if spec.reverse_per_pyramid:
            return [forward if i % 2 == 0 else reverse for i in range(n_pyramids)]
        return [list(forward) for _ in range(n_pyramids)]

    if isinstance(spec, SingleColorPalette):
        colours = [spec.color] * height
        return [list(colours) for _ in range(n_pyramids)]

    raise ValueError(f"unknown palette spec: {type(spec).__name__}")


def build_border_palettes(
    spec: BorderSpec,
    n_pyramids: int,
    height: int,
    fill_palettes: list[list[str]] | None = None,
) -> list[list[str]]:
    """Return `n_pyramids` border-colour lists of length `height`.

    `fill_palettes` is only consulted for `MatchFillBorder`; other specs
    ignore it. Callers that may pass a `match_fill` border should supply
    the already-built fill palettes so each border layer can inherit the
    fill layer's colour.
    """
    if isinstance(spec, Scene1BordersPalette):
        sets = scene_1_border_colors(height)
        return [sets[i % len(sets)] for i in range(n_pyramids)]

    if isinstance(spec, SingleBorderPalette):
        colours = [spec.color] * height
        return [list(colours) for _ in range(n_pyramids)]

    if isinstance(spec, GradientBorderPalette):
        forward = _gradient(spec.start, spec.end, height)
        return [list(forward) for _ in range(n_pyramids)]

    if isinstance(spec, MatchFillBorder):
        if fill_palettes is None:
            raise ValueError("match_fill border requires fill_palettes")
        if len(fill_palettes) != n_pyramids:
            raise ValueError(
                f"match_fill border: fill_palettes has {len(fill_palettes)} "
                f"pyramids, expected {n_pyramids}"
            )
        return [list(p) for p in fill_palettes]

    raise ValueError(f"unknown border spec: {type(spec).__name__}")
