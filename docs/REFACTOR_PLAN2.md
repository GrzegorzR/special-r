# special-r Refactor Plan

## Refactor goals

- Preserve existing visual output behavior while making the codebase easier to extend.
- Separate reusable engine code from one-off movie scripts and experiments.
- Standardize APIs for shapes/scenes to reduce implicit coupling.
- Make execution reproducible with explicit dependencies and runnable entry points.
- Add a minimal test baseline for geometry and transition correctness.

## Guiding constraints

- Keep current scene scripts runnable during migration.
- Avoid rewriting all visuals at once; refactor in thin vertical slices.
- Prefer compatibility wrappers over breaking changes in early phases.

## Target architecture

- `special_r/core/`
  - scene loop, object protocol, timing, rendering abstractions
- `special_r/geometry/`
  - primitives (`BasicRect`, borders, pin/unpin variants), transforms, math
- `special_r/compositions/`
  - pyramids, rhombus/fractal systems, higher-level drawable compositions
- `special_r/io/`
  - frame export, ffmpeg wrappers, gif/webp conversion, path/output management
- `special_r/palettes/`
  - color presets and palette utilities
- `special_r/apps/` (or `scripts/`)
  - movie and example runners (thin orchestration layer)

This structure keeps creative scripts lightweight while centralizing stable reusable code.

## Phase 0 - Baseline and safety net (short)

1. Add environment metadata:
   - `pyproject.toml` (or `requirements.txt`) with grouped dependencies:
     - core
     - svg
     - export
     - experimental
2. Add a basic smoke command that renders a very small sample scene (e.g. 10 frames).
3. Capture baseline outputs for 1-2 representative scenes (hash or image diff tolerance).

Deliverable: project can be installed reproducibly and run from a documented command.

## Phase 1 - API normalization for drawables

1. Define a formal drawable contract (runtime protocol):
   - `update(dt: float) -> None`
   - `draw(surface) -> None`
2. Normalize constructor signatures for core shapes (especially rect variants) to remove argument-order ambiguity.
3. Add lightweight compatibility adapters so existing scripts continue to run.
4. Remove wildcard imports in core modules to make dependency flow explicit.

Deliverable: consistent object model used by scene loops and compositions.

## Phase 2 - Scene engine extraction

1. Split `Scene` responsibilities:
   - timing and stepping
   - event handling
   - rendering target selection (window vs offscreen surface)
   - frame persistence
2. Introduce scene configuration object (size, bg, fps, save range, fullscreen flag).
3. Add optional stop conditions (frame budget, duration, callback-based predicate).
4. Keep `ConsoleScene` as an extension layer over the base scene engine.

Deliverable: reusable scene runtime independent from specific movie logic.

## Phase 3 - Composition module cleanup

1. Refactor pyramids/rhombus systems into explicit composition classes with minimal side effects.
2. Move transition logic into dedicated transition helpers with unit-testable pure functions.
3. Reduce per-frame object reallocation where avoidable (especially in pyramid update paths).
4. Document composition parameters and expected ranges.

Deliverable: compositional animation building blocks that are deterministic and testable.

## Phase 4 - I/O and export consolidation

1. Replace ad-hoc path handling with shared output/path utilities.
2. Wrap ffmpeg/image conversion in one unified API with clear error reporting.
3. Separate optional dependencies (`ffmpeg`, `pyaxidraw`, `cairo`) behind feature checks.
4. Add CLI entry points:
   - render scene to frames
   - frames to mp4/gif/webp

Deliverable: reliable rendering pipeline for local and scripted use.

## Phase 5 - Script and example rationalization

1. Classify `movie_*` and `examples` as:
   - maintained demos
   - archived experiments
2. Promote representative scripts into stable example entry points.
3. Move one-off or obsolete scripts to an `archive/` namespace.
4. Add README snippets for the maintained demos.

Deliverable: discoverable, intentional examples instead of a flat script collection.

## Phase 6 - Testing and quality checks

1. Add unit tests for:
   - rotation matrix and transform correctness
   - transition function boundaries/continuity
   - line intersection utility
2. Add integration tests:
   - short render smoke test (headless/offscreen)
   - one export pipeline test (frames -> gif/mp4)
3. Add lint/format tooling and CI workflow.

Deliverable: confidence for future refactors without visual regressions.

## High-impact quick wins (can start immediately)

- Replace mutable default argument in `ConsoleScene.__init__(objects=[])`.
- Fix obvious typos and naming drift (`update_postions_arrays`, `change_borders_colorstes`, etc.).
- Remove unused imports and dead debug code in core modules.
- Introduce centralized constants/config for FPS, image sizes, and output naming.
- Add module-level docstrings for `Scene`, `PyramidMoving`, and rhombus components.

## Risk management

- Risk: Visual regressions during geometry refactor.
  - Mitigation: snapshot-based smoke tests for selected frames.
- Risk: Breaking old scripts due to API normalization.
  - Mitigation: temporary compatibility wrappers and deprecation warnings.
- Risk: Optional-tool failures (`ffmpeg`, hardware-specific plotters).
  - Mitigation: feature flags and explicit runtime checks with helpful messages.

## Suggested implementation order (practical)

1. Phase 0 + quick wins
2. Phase 1 (API normalization)
3. Phase 2 (scene extraction)
4. Phase 4 (I/O consolidation)
5. Phase 3 (composition cleanup)
6. Phase 5 + Phase 6

This order creates stability early, then improves architecture while keeping rendering workflows usable.

