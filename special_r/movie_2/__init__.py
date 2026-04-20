"""movie_2 scene registry (pygame-backed rhombus scenes).

`SCENES` maps scene names to **self-rendering** zero-arg callables.
Unlike `movie_1` — whose `SCENES` values are factories returning a
`Scene` — `movie_2` entries do their own I/O (each writes to a
hardcoded `out/movie_2/…` directory and runs `s.animate()` internally).

`scripts/render_movie.py` handles both calling conventions; see
`docs/REFACTOR_PLAN.md` Phase 5.6 for the rationale.
"""
SELF_RENDERING = True
"""movie_2 entries run their own animation loop on invocation (return None).
See scripts/render_movie.py."""

from special_r.movie_2.movie_2 import scene_size_with_scale
from special_r.movie_2.music_sync_test import fun as music_sync
from special_r.movie_2.scene_1 import scene_1
from special_r.movie_2.scene_2 import big_scale_down_test as scene_2
from special_r.movie_2.scene_3 import scene_3_0, scene_3_1, scene_3_2

SCENES: dict = {
    "scene_1": scene_1,
    "scene_2": scene_2,
    "scene_3_0": scene_3_0,
    "scene_3_1": scene_3_1,
    "scene_3_2": scene_3_2,
    "scene_size_with_scale": scene_size_with_scale,
    "music_sync": music_sync,
}
