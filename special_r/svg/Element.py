"""SVG element wrapper with composable transforms.

`Element` wraps a `drawSvg` node and tracks an SVG transform string
that accumulates as the element is passed through
`Transformation.__call__` (which does `copy.deepcopy(elem)` between
stages).

Historically each `deepcopy` produced a full clone of the inner
`drawSvg` node so every rendered copy could carry its own
`args['transform']` without stomping on siblings. On Python 3.13 that
breaks: `drawSvg<2` `Text.__new__()` requires a positional `text`
argument, and the stdlib `copy` machinery can't reconstruct the node.

Fix: `Element.__deepcopy__` returns a shallow clone that **shares**
the underlying svg node reference, and `Element.draw` wraps the
svg node in a `<g transform="…">` group at render time so each copy
gets its own independent transform without mutating the shared node.
drawSvg's serializer auto-dedupes shared references via `<use>`, so
the output is semantically identical to the pre-3.13 behavior.
"""
from __future__ import annotations

import drawSvg as draw


class Element:
    def __init__(self, svg_elem):
        self.svg_elem = svg_elem
        self.rotation = (0, 0, 0)
        self.translation = (0, 0)
        self.transform = ""
        self.id = str(hash(self))

    def __deepcopy__(self, memo):
        new = Element.__new__(Element)
        new.svg_elem = self.svg_elem
        new.rotation = self.rotation
        new.translation = self.translation
        new.transform = self.transform
        new.id = str(hash(new))
        memo[id(self)] = new
        return new

    def draw(self, surface):
        group = draw.Group(transform=self.transform) if self.transform else draw.Group()
        group.append(self.svg_elem)
        surface.append(group)

    def apply_transform(self, transform_str):
        self.transform = transform_str + self.transform


class ElementContainer:
    def __init__(self, elements):
        self.elements = elements

    def apply_transform(self, transform_str):
        for e in self.elements:
            e.apply_transform(transform_str)

    def draw(self, surface):
        for e in self.elements:
            e.draw(surface)


class Motif(ElementContainer):
    def __init__(self, element, transforms):
        elements = [t(element) for t in transforms]
        super().__init__(elements)
