"""Layout generator tests."""
from __future__ import annotations

import pytest

from special_r.mcp.layouts import build_layout
from special_r.mcp.schema import (
    FreeLayout,
    FreeSlot,
    IrregularScene52Layout,
    RowLayout,
    UniformGridLayout,
)


def test_uniform_grid_count_and_bounds():
    spec = UniformGridLayout(rows=3, cols=4, tile_size=(100, 100), margin=50)
    slots = build_layout(spec, img_size=(1920, 1080))
    assert len(slots) == 12
    xs = [s.pos[0] for s in slots]
    ys = [s.pos[1] for s in slots]
    assert min(xs) >= 50
    assert max(xs) <= 1920 - 50
    assert min(ys) >= 50
    assert max(ys) <= 1080 - 50
    assert all(s.size == (100, 100) for s in slots)


def test_uniform_grid_single_cell_centred():
    spec = UniformGridLayout(rows=1, cols=1, tile_size=(100, 100), margin=50)
    slots = build_layout(spec, img_size=(1000, 800))
    assert len(slots) == 1
    assert slots[0].pos == ((1000 - 100) // 2, (800 - 100) // 2)


def test_uniform_grid_indices_are_sequential():
    spec = UniformGridLayout(rows=2, cols=3)
    slots = build_layout(spec, img_size=(1920, 1080))
    assert [s.index for s in slots] == list(range(6))


def test_irregular_scene_5_2_has_20_slots():
    slots = build_layout(IrregularScene52Layout(), img_size=(1920, 1080))
    assert len(slots) == 20
    # size variety: 16 small (195,195), 2 big_vertical (195,395), 2 big_horizontal (395,195)
    sizes = [s.size for s in slots]
    assert sizes.count((195, 195)) == 16
    assert sizes.count((195, 395)) == 2
    assert sizes.count((395, 195)) == 2


def test_row_layout_centres_and_spaces():
    spec = RowLayout(center_y=540, count=5, spacing=200, tile_size=(150, 150))
    slots = build_layout(spec, img_size=(1920, 1080))
    assert len(slots) == 5
    xs = [s.pos[0] for s in slots]
    # equal spacing
    diffs = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
    assert all(d == 200 for d in diffs)
    # centred around image centre
    mid = (xs[0] + xs[-1]) // 2
    assert abs(mid - 1920 // 2) <= 1
    assert all(s.pos[1] == 540 for s in slots)


def test_free_layout_preserves_pos_size_and_index():
    spec = FreeLayout(
        slots=[
            FreeSlot(pos=(100, 200), size=(180, 180)),
            FreeSlot(pos=(400, 200), size=(120, 240)),
            FreeSlot(pos=(700, 600), size=(300, 150)),
        ]
    )
    slots = build_layout(spec, img_size=(1920, 1080))
    assert [s.index for s in slots] == [0, 1, 2]
    assert [s.pos for s in slots] == [(100, 200), (400, 200), (700, 600)]
    assert [s.size for s in slots] == [(180, 180), (120, 240), (300, 150)]


def test_unknown_layout_raises():
    class Bogus:
        pass

    with pytest.raises(ValueError):
        build_layout(Bogus(), img_size=(1920, 1080))  # type: ignore[arg-type]
