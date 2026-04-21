"""AnimationSpec schema tests: validation, JSON Schema emission, defaults."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from special_r.mcp.schema import (
    AnimationSpec,
    GradientPalette,
    IrregularScene52Layout,
    LinearTransition,
    NamedPalette,
    RenderSpec,
    Scene1BordersPalette,
    Scene1ColorsetsPalette,
    SmoothTransition,
    StaticMovement,
    TanhTransition,
    UniformGridLayout,
    XytOscillateMovement,
    XytWalk4DirMovement,
    animation_spec_json_schema,
)


def test_default_spec_validates():
    spec = AnimationSpec()
    assert spec.fps == 60
    assert spec.height == 13
    assert isinstance(spec.layout, UniformGridLayout)
    assert isinstance(spec.palette, Scene1ColorsetsPalette)
    assert isinstance(spec.movement, XytWalk4DirMovement)
    assert isinstance(spec.transition, SmoothTransition)


def test_spec_roundtrip_via_dict():
    original = AnimationSpec(
        name="round_trip",
        layout=IrregularScene52Layout(),
        movement=XytOscillateMovement(twist=0.03, num_keyframes=6, phase="alternate"),
        transition=LinearTransition(transition_time=1.5),
        palette=NamedPalette(name="schiele_1"),
    )
    data = original.model_dump()
    restored = AnimationSpec.model_validate(data)
    assert restored == original


def test_invalid_hex_colour_rejected():
    with pytest.raises(ValidationError):
        AnimationSpec(bg_color="not-a-hex")


def test_twist_out_of_range_rejected():
    with pytest.raises(ValidationError):
        XytWalk4DirMovement(twist=0.5)


def test_static_movement_forces_single_keyframe():
    # num_keyframes must be 1 by schema constraint
    with pytest.raises(ValidationError):
        StaticMovement(num_keyframes=2)


def test_gradient_palette_rejects_short_hex():
    with pytest.raises(ValidationError):
        GradientPalette(start="#fff", end="#8c0303")


def test_gradient_palette_accepts_full_hex_and_normalises_case():
    p = GradientPalette(start="#ffffff", end="#8c0303")
    assert p.start == "#FFFFFF"
    assert p.end == "#8C0303"


def test_discriminated_union_parses_correct_type():
    data = {
        "name": "t",
        "transition": {"type": "tanh", "transition_time": 3.0, "slope_param": 6.0},
    }
    spec = AnimationSpec.model_validate(data)
    assert isinstance(spec.transition, TanhTransition)


def test_render_spec_defaults():
    r = RenderSpec()
    assert r.target == "mp4"
    assert r.post.rotate_cw == 0
    assert r.post.zoom == 1.0
    assert r.post.crop is None
    assert r.post.pingpong is False


def test_json_schema_has_all_top_level_fields():
    schema = animation_spec_json_schema()
    assert schema["title"] == "AnimationSpec"
    props = set(schema["properties"].keys())
    assert {"name", "img_size", "bg_color", "fps", "height", "scale"} <= props
    assert {"layout", "palette", "borders", "movement", "transition", "render"} <= props


def test_borders_scene_1_defaults():
    spec = AnimationSpec()
    assert isinstance(spec.borders, Scene1BordersPalette)
