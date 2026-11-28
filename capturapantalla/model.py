"""Modelo del documento: imagen base + lista ordenada de objetos."""
from dataclasses import dataclass, field

import PIL.Image


@dataclass
class Obj:
    kind: str  # "text" | "pen" | "highlight" | "arrow" | "rect"
    points: list = field(default_factory=list)
    color: tuple = (1.0, 0.0, 0.0, 1.0)
    width: float = 3.0
    text: str = ""
    font_size: float = 24.0
    visible: bool = True
    name: str = ""

    def bounds(self):
        """(x0, y0, x1, y1) del objeto en coordenadas de imagen."""
        if self.kind == "text":
            x, y = self.points[0]
            lines = self.text.split("\n") or [""]
            w = self.font_size * max(len(l) for l in lines) * 0.6
            h = self.font_size * len(lines)
            return (x, y, x + max(w, self.font_size), y + h)
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        pad = self.width / 2
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


class Document:
    def __init__(self, base: PIL.Image.Image):
        self.base = base
        self.objects: list[Obj] = []

    def add(self, obj: Obj) -> int:
        self.objects.append(obj)
        return len(self.objects) - 1

    def remove(self, index: int) -> Obj:
        return self.objects.pop(index)

    def move_layer(self, index: int, new_index: int):
        self.objects.insert(new_index, self.objects.pop(index))

    def translate(self, index: int, dx: float, dy: float):
        o = self.objects[index]
        o.points = [(x + dx, y + dy) for x, y in o.points]

    def resize_obj(self, index: int, sx: float, sy: float):
        o = self.objects[index]
        x0 = min(p[0] for p in o.points)
        y0 = min(p[1] for p in o.points)
        o.points = [(x0 + (x - x0) * sx, y0 + (y - y0) * sy) for x, y in o.points]
        if o.kind == "text":
            o.font_size *= sy

    def hit_test(self, x: float, y: float):
        for i in range(len(self.objects) - 1, -1, -1):
            o = self.objects[i]
            if not o.visible:
                continue
            x0, y0, x1, y1 = o.bounds()
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None
