"""Render a handful of MCP specs so the agent-facing API exercises all
the primitive variants: grid vs irregular vs row; walk vs oscillate
vs pos_vertical; named palette vs gradient vs scene_1 colorsets.

Each sample is encoded to out/mcp/<name>/<name>.mp4 at 60 fps.
"""
from __future__ import annotations

from special_r.mcp.generator import render
from special_r.mcp.schema import (
    AnimationSpec,
    GradientPalette,
    GridMorphMovement,
    IrregularScene52Layout,
    LinearTransition,
    LoopThenMorphMovement,
    NamedPalette,
    PhaseFieldOrbitMovement,
    PhaseSpec,
    PosVerticalMovement,
    PostProcessSpec,
    RenderSpec,
    RowLayout,
    RowSizeBreathingMovement,
    Scene1BordersPalette,
    Scene1ColorsetsPalette,
    SingleBorderPalette,
    SmoothTransition,
    UniformGridLayout,
    XytOscillateMovement,
    XytWalk4DirMovement,
)


def sample_grid_walk() -> AnimationSpec:
    """4x6 uniform grid, scene_1 palette, walking twist. Landscape 16:9."""
    return AnimationSpec(
        name="sample_grid_walk",
        img_size=(1920, 1080),
        bg_color="#1F1F24",
        fps=60,
        height=13,
        scale=0.92,
        layout=UniformGridLayout(rows=4, cols=6, tile_size=(195, 195), margin=120),
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        movement=XytWalk4DirMovement(twist=0.025, num_keyframes=8, phase="by_index"),
        transition=SmoothTransition(transition_time=0.75),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_row_oscillate() -> AnimationSpec:
    """Single horizontal row, vienna_wom gradient-style palette, oscillating twist."""
    return AnimationSpec(
        name="sample_row_oscillate",
        img_size=(1920, 1080),
        bg_color="#0B0B10",
        fps=60,
        height=11,
        scale=0.9,
        layout=RowLayout(center_y=540, count=7, spacing=260, tile_size=(195, 195)),
        palette=NamedPalette(name="vienna_wom"),
        borders=SingleBorderPalette(color="#121717"),
        movement=XytOscillateMovement(twist=0.035, num_keyframes=6, phase="alternate"),
        transition=SmoothTransition(transition_time=0.5),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_irregular_pingpong() -> AnimationSpec:
    """scene_5_2 layout, gradient palette, walking twist, mobile-portrait ping-pong."""
    return AnimationSpec(
        name="sample_irregular_pingpong",
        img_size=(1920, 1080),
        bg_color="#82808A",
        fps=60,
        height=13,
        scale=0.92,
        layout=IrregularScene52Layout(),
        palette=GradientPalette(start="#FFFFFF", end="#4B0A0A", reverse_per_pyramid=True),
        borders=Scene1BordersPalette(),
        movement=XytWalk4DirMovement(twist=0.025, num_keyframes=8, phase="wave"),
        transition=SmoothTransition(transition_time=0.6),
        render=RenderSpec(
            target="mp4",
            post=PostProcessSpec(rotate_cw=1, zoom=1.25, crop=(1080, 1920), pingpong=True),
        ),
    )


def sample_grid_vertical() -> AnimationSpec:
    """Sparser 3x5 grid where each tile bobs up and down."""
    return AnimationSpec(
        name="sample_grid_vertical",
        img_size=(1920, 1080),
        bg_color="#102030",
        fps=60,
        height=11,
        scale=0.88,
        layout=UniformGridLayout(rows=3, cols=5, tile_size=(195, 195), margin=150),
        palette=NamedPalette(name="schiele_1"),
        borders=SingleBorderPalette(color="#0B1520"),
        movement=PosVerticalMovement(amplitude=90, num_keyframes=6, phase="wave"),
        transition=SmoothTransition(transition_time=0.6),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_grid_morph() -> AnimationSpec:
    """Morph between four grid layouts: 4x6 -> 3x8 -> 2x12 -> 6x4 -> back (chain)."""
    return AnimationSpec(
        name="sample_grid_morph",
        img_size=(1920, 1080),
        bg_color="#14141C",
        fps=60,
        height=11,
        scale=0.9,
        layout=UniformGridLayout(rows=4, cols=6, tile_size=(195, 195), margin=120),
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        movement=GridMorphMovement(
            targets=[
                UniformGridLayout(rows=3, cols=8, tile_size=(160, 160), margin=120),
                UniformGridLayout(rows=2, cols=12, tile_size=(120, 120), margin=120),
                UniformGridLayout(rows=6, cols=4, tile_size=(195, 195), margin=120),
            ],
            hold_rest=False,
            twist=0.015,
        ),
        transition=SmoothTransition(transition_time=1.0),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_morph_breathe() -> AnimationSpec:
    """24-tile grid that 'breathes': pulses between wide-spread and tight-pack (hold_rest)."""
    return AnimationSpec(
        name="sample_morph_breathe",
        img_size=(1920, 1080),
        bg_color="#0A1016",
        fps=60,
        height=11,
        scale=0.9,
        layout=UniformGridLayout(rows=4, cols=6, tile_size=(180, 180), margin=120),
        palette=NamedPalette(name="blue_crystal_vienna"),
        borders=SingleBorderPalette(color="#081018"),
        movement=GridMorphMovement(
            targets=[
                # Tight inner cluster: same slot count, dense centre.
                UniformGridLayout(rows=4, cols=6, tile_size=(180, 180), margin=350),
                # Wide spread: small margin forces tiles to the edges.
                UniformGridLayout(rows=4, cols=6, tile_size=(150, 150), margin=60),
            ],
            hold_rest=True,
            twist=0.0,
        ),
        transition=SmoothTransition(transition_time=0.9),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_morph_size_shift() -> AnimationSpec:
    """Fixed positions, tiles reshape: square -> tall -> wide -> square (pulse)."""
    return AnimationSpec(
        name="sample_morph_size_shift",
        img_size=(1920, 1080),
        bg_color="#1A1017",
        fps=60,
        height=11,
        scale=0.9,
        layout=UniformGridLayout(rows=3, cols=5, tile_size=(200, 200), margin=200),
        palette=NamedPalette(name="mech_keyboard"),
        borders=SingleBorderPalette(color="#1A0A12"),
        movement=GridMorphMovement(
            targets=[
                UniformGridLayout(rows=3, cols=5, tile_size=(140, 280), margin=200),
                UniformGridLayout(rows=3, cols=5, tile_size=(280, 140), margin=200),
            ],
            hold_rest=True,
            twist=0.02,
        ),
        transition=SmoothTransition(transition_time=0.9),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_morph_row_to_row() -> AnimationSpec:
    """7-tile row slides from top -> middle -> bottom -> middle (chain, no twist)."""
    return AnimationSpec(
        name="sample_morph_row_to_row",
        img_size=(1920, 1080),
        bg_color="#07070B",
        fps=60,
        height=9,
        scale=0.88,
        layout=RowLayout(center_y=200, count=7, spacing=260, tile_size=(195, 195)),
        palette=NamedPalette(name="to_zdjecie"),
        borders=SingleBorderPalette(color="#000000"),
        movement=GridMorphMovement(
            targets=[
                RowLayout(center_y=540, count=7, spacing=260, tile_size=(195, 195)),
                RowLayout(center_y=880, count=7, spacing=260, tile_size=(195, 195)),
                RowLayout(center_y=540, count=7, spacing=260, tile_size=(195, 195)),
            ],
            hold_rest=False,
            twist=0.025,
        ),
        transition=SmoothTransition(transition_time=0.8),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_morph_portrait_pingpong() -> AnimationSpec:
    """Portrait mobile: 4x6 <-> 6x4 breathing, rotated + ping-pong for a seamless mobile loop."""
    return AnimationSpec(
        name="sample_morph_portrait_pingpong",
        img_size=(1920, 1080),
        bg_color="#82808A",
        fps=60,
        height=13,
        scale=0.92,
        layout=UniformGridLayout(rows=4, cols=6, tile_size=(195, 195), margin=120),
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        movement=GridMorphMovement(
            targets=[
                UniformGridLayout(rows=6, cols=4, tile_size=(195, 195), margin=120),
            ],
            hold_rest=True,
            twist=0.02,
        ),
        transition=SmoothTransition(transition_time=1.0),
        render=RenderSpec(
            target="mp4",
            post=PostProcessSpec(rotate_cw=1, zoom=1.15, crop=(1080, 1920), pingpong=True),
        ),
    )


def sample_vertical_col_oscillate() -> AnimationSpec:
    """Portrait counterpart of `sample_row_oscillate`: a single vertical column
    of tiles with oscillating tops and alternating phase.

    Uses `SmoothTransition` (default `slope_param=3`) on purpose — the
    small S-curve plateau between +d and -d is what gives the
    rest → twist → rest rhythm that makes the original row sample tick.
    """
    return AnimationSpec(
        name="sample_vertical_col_oscillate",
        img_size=(1080, 1920),
        bg_color="#0B0B10",
        fps=60,
        height=11,
        scale=0.9,
        # cols=1 centres the column horizontally; 8 tiles span the portrait canvas vertically.
        layout=UniformGridLayout(rows=8, cols=1, tile_size=(195, 195), margin=160),
        palette=NamedPalette(name="vienna_wom"),
        borders=SingleBorderPalette(color="#121717"),
        movement=XytOscillateMovement(twist=0.035, num_keyframes=6, phase="alternate"),
        transition=SmoothTransition(transition_time=0.5),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_vertical_phase_orbit() -> AnimationSpec:
    """Portrait 6x4 grid, phase-field orbit — diagonal ripple of tile tops.

    Uses a `LinearTransition` so the top traces a smooth circle: with 24
    samples around the orbit plus constant-velocity tweens the chord is
    visually indistinguishable from an arc, and there is no S-curve
    plateau between keyframes.
    """
    return AnimationSpec(
        name="sample_vertical_phase_orbit",
        img_size=(1080, 1920),
        bg_color="#0E0E14",
        fps=60,
        height=11,
        scale=0.9,
        layout=UniformGridLayout(rows=6, cols=4, tile_size=(195, 195), margin=120),
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        movement=PhaseFieldOrbitMovement(
            twist=0.035,
            num_keyframes=24,
            wavelength_cols=3.0,
            wavelength_rows=6.0,
            clockwise=False,
        ),
        transition=LinearTransition(transition_time=0.35),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_vertical_row_breathe() -> AnimationSpec:
    """Portrait 8x3 grid, row-synced size breathing — bands pump in sequence.

    Linear tween to match the underlying sinusoid with constant speed,
    no plateau at the sample points.
    """
    return AnimationSpec(
        name="sample_vertical_row_breathe",
        img_size=(1080, 1920),
        bg_color="#111015",
        fps=60,
        height=9,
        scale=0.88,
        layout=UniformGridLayout(rows=8, cols=3, tile_size=(180, 180), margin=100),
        palette=NamedPalette(name="schiele_1"),
        borders=SingleBorderPalette(color="#0B0B0F"),
        movement=RowSizeBreathingMovement(
            amplitude_w=40,
            amplitude_h=40,
            num_keyframes=16,
            row_phase_offset=0.5,
            col_alternate=True,
        ),
        transition=LinearTransition(transition_time=0.4),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_vertical_loop_morph() -> AnimationSpec:
    """Portrait loop-then-morph: 6x4 xyt walk -> morph to 8x3 -> walk again.

    Keeps `SmoothTransition` because `xyt_walk_4dir` intentionally
    interleaves rest frames; the softened default `slope_param=3` keeps
    the rests visible without long plateaus.
    """
    return AnimationSpec(
        name="sample_vertical_loop_morph",
        img_size=(1080, 1920),
        bg_color="#0A0F16",
        fps=60,
        height=11,
        scale=0.9,
        layout=UniformGridLayout(rows=6, cols=4, tile_size=(195, 195), margin=120),
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        movement=LoopThenMorphMovement(
            loop=XytWalk4DirMovement(twist=0.03, num_keyframes=8, phase="by_index"),
            morph=GridMorphMovement(
                targets=[UniformGridLayout(rows=8, cols=3, tile_size=(180, 180), margin=100)],
                hold_rest=False,
                twist=0.02,
            ),
            loop_cycles=2,
        ),
        transition=SmoothTransition(transition_time=0.5),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_vertical_phases_timeline() -> AnimationSpec:
    """Portrait phases: orbit on 6x4 -> morph to 8x3 -> row-breathe there -> morph back.

    Linear tween for the whole timeline: the orbit and breathing phases
    benefit from constant speed, and the morph phases still look fine
    because they're only 2 keyframes long.
    """
    home = UniformGridLayout(rows=6, cols=4, tile_size=(195, 195), margin=120)
    other = UniformGridLayout(rows=8, cols=3, tile_size=(180, 180), margin=100)
    return AnimationSpec(
        name="sample_vertical_phases_timeline",
        img_size=(1080, 1920),
        bg_color="#0C0A12",
        fps=60,
        height=11,
        scale=0.9,
        layout=home,
        palette=Scene1ColorsetsPalette(),
        borders=Scene1BordersPalette(),
        transition=LinearTransition(transition_time=0.4),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
        phases=[
            PhaseSpec(
                layout=home,
                movement=PhaseFieldOrbitMovement(
                    twist=0.03,
                    num_keyframes=16,
                    wavelength_cols=3.0,
                    wavelength_rows=6.0,
                ),
                repeats=2,
            ),
            PhaseSpec(
                movement=GridMorphMovement(targets=[other], hold_rest=False, twist=0.015),
                repeats=1,
            ),
            PhaseSpec(
                layout=other,
                movement=RowSizeBreathingMovement(
                    amplitude_w=35,
                    amplitude_h=35,
                    num_keyframes=14,
                    row_phase_offset=0.5,
                    col_alternate=True,
                ),
                repeats=2,
            ),
            PhaseSpec(
                movement=GridMorphMovement(targets=[home], hold_rest=False, twist=0.015),
                repeats=1,
            ),
        ],
    )


def sample_quartet_orbit() -> AnimationSpec:
    """Portrait 'quartet orbit' inspired by movie_1/scene_2.

    Four pyramids on a 2x2 uniform grid trace a shared circular xyt
    orbit. With `wavelength_cols=2, wavelength_rows=2` the four slots
    land on four evenly spaced phases, so the tops interlock the same
    way scene_2's four `ParametricCircle` pyramids do (two clockwise,
    two counter, offset by pi).

    `LinearTransition` keeps the orbit constant-speed between samples.
    """
    return AnimationSpec(
        name="sample_quartet_orbit",
        img_size=(1080, 1920),
        bg_color="#0B1020",
        fps=60,
        height=13,
        scale=0.92,
        layout=UniformGridLayout(rows=2, cols=2, tile_size=(350, 350), margin=180),
        palette=NamedPalette(name="blue_crystal_vienna"),
        borders=SingleBorderPalette(color="#081018"),
        movement=PhaseFieldOrbitMovement(
            twist=0.04,
            num_keyframes=24,
            wavelength_cols=2.0,
            wavelength_rows=2.0,
            clockwise=False,
        ),
        transition=LinearTransition(transition_time=0.35),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


def sample_chuck_tiled() -> AnimationSpec:
    """Portrait 'corner-walk chuck' field inspired by movie_1/scene_3_3.

    A dense 8x4 uniform grid of small tiles with `xyt_walk_4dir` +
    `phase="wave"`: each tile's top steps through the four cardinal
    twists and the wave phase strategy spreads neighbouring tops
    across four rotations, so the overall field reads as many
    interlocked 2x2 'chucks'.

    Kept on `SmoothTransition` (default `slope_param=3`) on purpose —
    the rest frames between corners are the rhythm of the idiom.
    """
    return AnimationSpec(
        name="sample_chuck_tiled",
        img_size=(1080, 1920),
        bg_color="#181822",
        fps=60,
        height=11,
        scale=0.9,
        layout=UniformGridLayout(rows=8, cols=4, tile_size=(160, 160), margin=100),
        palette=NamedPalette(name="chinskie"),
        borders=SingleBorderPalette(color="#0B0B0F"),
        movement=XytWalk4DirMovement(twist=0.045, num_keyframes=8, phase="wave"),
        transition=SmoothTransition(transition_time=0.5),
        render=RenderSpec(target="mp4", post=PostProcessSpec()),
    )


SAMPLES = [
    sample_grid_walk,
    sample_row_oscillate,
    sample_irregular_pingpong,
    sample_grid_vertical,
    sample_grid_morph,
    sample_morph_breathe,
    sample_morph_size_shift,
    sample_morph_row_to_row,
    sample_morph_portrait_pingpong,
    sample_vertical_col_oscillate,
    sample_vertical_phase_orbit,
    sample_vertical_row_breathe,
    sample_vertical_loop_morph,
    sample_vertical_phases_timeline,
    sample_quartet_orbit,
    sample_chuck_tiled,
]


def main(argv: list[str] | None = None) -> None:
    import sys

    args = argv if argv is not None else sys.argv[1:]
    by_name = {f.__name__: f for f in SAMPLES}

    if args:
        selected = []
        for a in args:
            # accept either the full function name or the short "suffix".
            if a in by_name:
                selected.append(by_name[a])
            else:
                matches = [f for name, f in by_name.items() if name.endswith(a)]
                if not matches:
                    raise SystemExit(f"unknown sample: {a!r}")
                selected.extend(matches)
    else:
        selected = list(SAMPLES)

    for factory in selected:
        spec = factory()
        print(f"\n>> rendering {spec.name!r}")
        result = render(spec)
        print(
            f"   {result.frames} frames / {result.duration_s:.2f}s "
            f"-> {result.output_path}"
        )


if __name__ == "__main__":
    main()
