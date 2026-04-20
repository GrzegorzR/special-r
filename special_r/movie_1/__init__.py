"""movie_1 scene registry.

`SCENES` maps scene names to zero-arg factories returning a `Scene`
(or subclass). Used by `scripts/render_movie.py`.

`MOVIE_ORDER` is the sequence used when rendering the full movie
(may omit scenes and reorder).
"""
from special_r.movie_1.scene_1 import get_scene_1_obj
from special_r.movie_1.scene_2 import get_scene_2_obj
from special_r.movie_1.scene_3 import (
    get_scene_3_2_obj,
    get_scene_3_3_obj,
    get_scene_3_obj,
)
from special_r.movie_1.scene_4 import get_scene_4_obj
from special_r.movie_1.scene_5 import get_scene_5_2_obj, get_scene_5_obj
from special_r.movie_1.scene_6 import get_scene_6_obj

SCENES = {
    "scene_1": get_scene_1_obj,
    "scene_2": get_scene_2_obj,
    "scene_3": get_scene_3_obj,
    "scene_3_2": get_scene_3_2_obj,
    "scene_3_3": get_scene_3_3_obj,
    "scene_4": get_scene_4_obj,
    "scene_5": get_scene_5_obj,
    "scene_5_2": get_scene_5_2_obj,
    "scene_6": get_scene_6_obj,
}

MOVIE_ORDER = (
    "scene_1",
    "scene_6",
    "scene_2",
    "scene_3",
    "scene_3_2",
    "scene_3_3",
    "scene_5",
    "scene_5_2",
)
