"""Movement builder tests: keyframe counts, loop closure, twist scaling."""
from __future__ import annotations

import pytest

from special_r.mcp.layouts import PyramidSlot, build_layout
from special_r.mcp.movements import _scaled_twist, build_states, num_keyframes
from special_r.mcp.schema import (
    FreeLayout,
    FreeSlot,
    GridMorphMovement,
    IrregularScene52Layout,
    LoopThenMorphMovement,
    PhaseFieldOrbitMovement,
    PosVerticalMovement,
    RowSizeBreathingMovement,
    StaticMovement,
    UniformGridLayout,
    XytFixedCornerMovement,
    XytOscillateMovement,
    XytWalk4DirMovement,
)


def _grid_slots(rows=2, cols=2) -> list[PyramidSlot]:
    return build_layout(UniformGridLayout(rows=rows, cols=cols), img_size=(1920, 1080))


def test_static_returns_single_keyframe():
    slots = _grid_slots()
    states = build_states(StaticMovement(), slots, img_size=(1920, 1080))
    assert len(states) == len(slots)
    for st in states:
        assert len(st["pos"]) == 1
        assert len(st["xyt"]) == 1
        assert st["xyt"][0] == (0.0, 0.0)


def test_xyt_fixed_corner_assigns_distinct_corners_per_chuck():
    # One "chuck" = 4 consecutive slots at an anchor; each gets a distinct corner.
    anchor_x, anchor_y = 500, 500
    slots_spec = FreeLayout(
        slots=[FreeSlot(pos=(anchor_x, anchor_y), size=(200, 200)) for _ in range(4)]
    )
    slots = build_layout(slots_spec, img_size=(1920, 1080))
    spec = XytFixedCornerMovement(twist=0.05, num_keyframes=2)
    states = build_states(spec, slots, img_size=(1920, 1080))

    # rest at keyframe 0, assigned corner at keyframe 1
    corners = [st["xyt"][1] for st in states]
    assert all(st["xyt"][0] == (0.0, 0.0) for st in states)
    # 4 distinct corner signs
    sign_pairs = {(1 if x > 0 else -1, 1 if y > 0 else -1) for (x, y) in corners}
    assert sign_pairs == {(-1, 1), (-1, -1), (1, 1), (1, -1)}


def test_xyt_walk_4dir_produces_n_keyframes_with_rest_at_index_0():
    slots = _grid_slots(rows=1, cols=1)
    spec = XytWalk4DirMovement(twist=0.025, num_keyframes=8, phase="none")
    states = build_states(spec, slots, img_size=(1920, 1080))
    xyt = states[0]["xyt"]
    assert len(xyt) == 8
    assert xyt[0] == (0.0, 0.0)
    # every even index is rest, every odd index is a non-zero twist
    for i, v in enumerate(xyt):
        if i % 2 == 0:
            assert v == (0.0, 0.0)
        else:
            assert v != (0.0, 0.0)


def test_xyt_walk_4dir_scales_twist_for_big_tiles():
    slots = build_layout(IrregularScene52Layout(), img_size=(1920, 1080))
    spec = XytWalk4DirMovement(twist=0.025, num_keyframes=8, phase="none")
    states = build_states(spec, slots, img_size=(1920, 1080))
    for slot, st in zip(slots, states):
        first_twist = st["xyt"][1]  # index 1 holds direction d0
        w, h = slot.size
        # For 195x195 tiles factor=1; for 395x195 factor=195/395 ~ 0.494
        if (w, h) == (195, 195):
            assert first_twist == (0.025, 0.025)
        else:
            assert abs(first_twist[0]) < 0.025 - 1e-9
            assert abs(first_twist[1]) < 0.025 - 1e-9


def test_xyt_walk_4dir_phase_by_index_rotates_cycle():
    slots = _grid_slots(rows=1, cols=3)
    spec = XytWalk4DirMovement(twist=0.025, num_keyframes=8, phase="by_index")
    states = build_states(spec, slots, img_size=(1920, 1080))
    # by_index: offset is (index * 2) % 8  => 0, 2, 4
    # index 0 starts with rest at position 0; index 1 should still start with a rest
    # because step=2 lands on another even index.
    for st in states:
        assert st["xyt"][0] == (0.0, 0.0)


def test_xyt_oscillate_alternates_directions():
    slots = _grid_slots(rows=1, cols=1)
    spec = XytOscillateMovement(twist=0.025, num_keyframes=6, phase="none")
    states = build_states(spec, slots, img_size=(1920, 1080))
    xyt = states[0]["xyt"]
    assert len(xyt) == 6
    # odd-index entries should oscillate between +d and -d
    d = xyt[1]
    neg = (-d[0], -d[1])
    assert xyt[3] == neg
    assert xyt[5] == d


def test_pos_vertical_clamps_to_safe_margin():
    # Tight image so amplitude forces clamping against the safe_margin walls.
    slots = [PyramidSlot(0, (100, 150), (50, 50))]
    spec = PosVerticalMovement(amplitude=400, num_keyframes=6, phase="none", safe_margin=50)
    states = build_states(spec, slots, img_size=(200, 300))
    ys = [y for _, y in states[0]["pos"]]
    assert min(ys) >= 50
    assert max(ys) <= 300 - 50


def test_grid_morph_hold_rest_alternates_home_and_targets():
    home = _grid_slots(rows=2, cols=3)
    target_a = UniformGridLayout(rows=2, cols=3, tile_size=(100, 100), margin=250)
    spec = GridMorphMovement(targets=[target_a], hold_rest=True, twist=0.0)
    states = build_states(spec, home, img_size=(1920, 1080))
    # 1 target * 2 keyframes (home + target) = 2.
    assert num_keyframes(spec) == 2
    pos = states[0]["pos"]
    assert pos[0] == home[0].pos  # home
    assert pos[1] != home[0].pos  # moved to target_a
    assert states[0]["xyt"] == [(0.0, 0.0), (0.0, 0.0)]


def test_grid_morph_chain_goes_home_then_targets_once():
    home = _grid_slots(rows=2, cols=3)
    target_a = UniformGridLayout(rows=2, cols=3, tile_size=(100, 100), margin=250)
    target_b = UniformGridLayout(rows=2, cols=3, tile_size=(100, 100), margin=400)
    spec = GridMorphMovement(targets=[target_a, target_b], hold_rest=False, twist=0.02)
    states = build_states(spec, home, img_size=(1920, 1080))
    # chain: home + N targets = 1 + 2 = 3.
    assert num_keyframes(spec) == 3
    pos = states[0]["pos"]
    assert pos[0] == home[0].pos
    # Target positions differ from home and from each other
    assert pos[1] != home[0].pos
    assert pos[2] != home[0].pos
    assert pos[1] != pos[2]
    # Twist kick shows up on target frames only
    assert states[0]["xyt"][0] == (0.0, 0.0)
    assert states[0]["xyt"][1] != (0.0, 0.0)
    assert states[0]["xyt"][2] != (0.0, 0.0)


def test_grid_morph_rejects_mismatched_slot_counts():
    home = _grid_slots(rows=2, cols=3)  # 6 slots
    bogus_target = UniformGridLayout(rows=3, cols=3)  # 9 slots
    spec = GridMorphMovement(targets=[bogus_target])
    with pytest.raises(ValueError, match="must match"):
        build_states(spec, home, img_size=(1920, 1080))


def test_grid_morph_propagates_target_tile_size():
    home = _grid_slots(rows=2, cols=3)
    target = UniformGridLayout(rows=2, cols=3, tile_size=(300, 150), margin=100)
    spec = GridMorphMovement(targets=[target], hold_rest=True)
    states = build_states(spec, home, img_size=(1920, 1080))
    assert states[0]["size"][0] == (195, 195)  # home tile_size (UniformGridLayout default)
    assert states[0]["size"][1] == (300, 150)  # morph target reshapes the tile


def test_phase_field_orbit_keyframes_per_tile_differ_by_phase():
    root = UniformGridLayout(rows=2, cols=3)
    slots = build_layout(root, img_size=(1080, 1920))
    spec = PhaseFieldOrbitMovement(
        twist=0.03, num_keyframes=12, wavelength_cols=3.0, wavelength_rows=6.0
    )
    states = build_states(spec, slots, img_size=(1080, 1920), root_layout=root)
    # All tiles share the same radius but differ in starting phase.
    xyt0 = states[0]["xyt"]
    xyt1 = states[1]["xyt"]
    assert len(xyt0) == 12
    assert xyt0 != xyt1
    # Radius is |twist| after _scaled_twist (195px tiles => unchanged).
    import math

    for dx, dy in xyt0:
        r = math.hypot(dx, dy)
        assert abs(r - 0.03) < 1e-9


def test_phase_field_orbit_closes_loop():
    root = UniformGridLayout(rows=1, cols=1)
    slots = build_layout(root, img_size=(1080, 1920))
    spec = PhaseFieldOrbitMovement(twist=0.02, num_keyframes=8)
    states = build_states(spec, slots, img_size=(1080, 1920), root_layout=root)
    # first keyframe and the implicit next cycle start should align (same phase)
    first = states[0]["xyt"][0]
    expected_last = states[0]["xyt"][-1]
    assert first != expected_last  # 7/8 turn isn't back to 0
    # but 8 keyframes span exactly one orbit
    import math

    angles = [math.atan2(y, x) for x, y in states[0]["xyt"]]
    # consecutive deltas should all be ~ 2pi/8
    deltas = [(angles[i + 1] - angles[i]) % (2 * math.pi) for i in range(len(angles) - 1)]
    for d in deltas:
        assert abs(d - 2 * math.pi / 8) < 1e-6


def test_row_size_breathing_is_centered_on_home_size():
    root = UniformGridLayout(rows=2, cols=3)
    slots = build_layout(root, img_size=(1080, 1920))
    spec = RowSizeBreathingMovement(
        amplitude_w=30, amplitude_h=30, num_keyframes=8, row_phase_offset=0.5, col_alternate=False
    )
    states = build_states(spec, slots, img_size=(1080, 1920), root_layout=root)
    # sum over a full cycle should be close to num_keyframes * home_size (sine sums to zero)
    for slot, st in zip(slots, states):
        home_w, home_h = slot.size
        total_w = sum(w for w, _ in st["size"])
        total_h = sum(h for _, h in st["size"])
        # allow up to ~2 px rounding tolerance per frame
        assert abs(total_w - home_w * len(st["size"])) <= len(st["size"])
        assert abs(total_h - home_h * len(st["size"])) <= len(st["size"])
        # pos should stay at home, xyt should be zero
        for p in st["pos"]:
            assert p == slot.pos
        for v in st["xyt"]:
            assert v == (0.0, 0.0)


def test_row_size_breathing_row_phase_differentiates_rows():
    root = UniformGridLayout(rows=3, cols=2)
    slots = build_layout(root, img_size=(1080, 1920))
    spec = RowSizeBreathingMovement(
        amplitude_w=40, amplitude_h=40, num_keyframes=8, row_phase_offset=0.5, col_alternate=False
    )
    states = build_states(spec, slots, img_size=(1080, 1920), root_layout=root)
    # slot 0 (row 0) and slot 2 (row 1) should have different first-size entries
    assert states[0]["size"][0] != states[2]["size"][0]


def test_loop_then_morph_keyframe_count_matches_formula():
    home_layout = UniformGridLayout(rows=2, cols=3)
    target_layout = UniformGridLayout(rows=2, cols=3, tile_size=(100, 100), margin=250)

    inner = XytWalk4DirMovement(twist=0.02, num_keyframes=8, phase="none")
    morph = GridMorphMovement(targets=[target_layout], hold_rest=True)
    spec = LoopThenMorphMovement(loop=inner, morph=morph, loop_cycles=2)

    assert num_keyframes(spec) == 2 * 2 * 8 + 2  # 34

    slots = build_layout(home_layout, img_size=(1080, 1920))
    states = build_states(spec, slots, img_size=(1080, 1920), root_layout=home_layout)
    for st in states:
        assert len(st["pos"]) == 34
        assert len(st["xyt"]) == 34
        assert len(st["size"]) == 34


def test_scaled_twist_shrinks_for_large_tiles():
    assert _scaled_twist((0.025, 0.025), (195, 195)) == (0.025, 0.025)
    shrunk = _scaled_twist((0.025, 0.025), (395, 195))
    assert abs(shrunk[0] - 0.025 * (195 / 395)) < 1e-9
    assert abs(shrunk[1] - 0.025 * (195 / 395)) < 1e-9
