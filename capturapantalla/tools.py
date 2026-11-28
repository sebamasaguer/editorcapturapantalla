"""Herramientas de edición (sin dependencia de GTK). Coordenadas de imagen."""
import copy
from dataclasses import dataclass

from .history import AddObj, CropImage, MoveObj, ResizeObj
from .model import Obj

HANDLE_PX = 10.0  # radio de la manija en píxeles de pantalla


@dataclass
class Style:
    color: tuple = (1.0, 0.1, 0.1, 1.0)
    width: float = 4.0
    font_size: float = 28.0


class Tool:
    """Base. `preview` es un Obj (o caja de recorte) que el lienzo dibuja en curso."""

    def __init__(self, doc, history, style, on_change=None):
        self.doc, self.history, self.style = doc, history, style
        self.on_change = on_change or (lambda: None)
        self.preview = None

    def press(self, x, y):
        pass

    def drag(self, x, y):
        pass

    def release(self, x, y):
        pass

    def _commit(self, obj):
        self.preview = None
        self.history.execute(AddObj(obj))
        self.on_change()


class PenTool(Tool):
    def press(self, x, y):
        s = self.style
        self.preview = Obj(kind="pen", points=[(x, y)], color=s.color, width=s.width)

    def drag(self, x, y):
        if self.preview:
            self.preview.points.append((x, y))

    def release(self, x, y):
        if self.preview:
            self._commit(self.preview)


class _TwoPointTool(Tool):
    kind = ""

    def _make(self, p0, p1):
        s = self.style
        return Obj(kind=self.kind, points=[p0, p1], color=s.color, width=s.width)

    def press(self, x, y):
        self._p0 = (x, y)
        self.preview = self._make(self._p0, self._p0)

    def drag(self, x, y):
        if self.preview:
            self.preview = self._make(self._p0, (x, y))

    def release(self, x, y):
        if not self.preview:
            return
        p0, p1 = self._p0, (x, y)
        if abs(p1[0] - p0[0]) < 1 and abs(p1[1] - p0[1]) < 1:
            self.preview = None
            return
        self._commit(self._make(*self._finish(p0, p1)))

    def _finish(self, p0, p1):
        return p0, p1


class ArrowTool(_TwoPointTool):
    kind = "arrow"


class RectTool(_TwoPointTool):
    kind = "rect"

    def _finish(self, p0, p1):
        return (
            (min(p0[0], p1[0]), min(p0[1], p1[1])),
            (max(p0[0], p1[0]), max(p0[1], p1[1])),
        )


class HighlightTool(_TwoPointTool):
    kind = "highlight"

    def _make(self, p0, p1):
        r, g, b, _ = self.style.color
        # El resaltador es una línea ancha y semitransparente.
        return Obj(
            kind="highlight",
            points=[p0, p1],
            color=(r, g, b, 0.4),
            width=max(16.0, self.style.width * 4),
        )


class TextTool(Tool):
    def __init__(self, doc, history, style, ask_text, on_change=None):
        super().__init__(doc, history, style, on_change)
        self.ask_text = ask_text

    def release(self, x, y):
        text = self.ask_text()
        if text is None or not text.strip():
            return
        s = self.style
        self._commit(
            Obj(kind="text", points=[(x, y)], color=s.color, text=text, font_size=s.font_size)
        )


class CropTool(Tool):
    def press(self, x, y):
        self._p0 = (x, y)
        self.preview = (x, y, x, y)

    def drag(self, x, y):
        if self.preview:
            self.preview = (*self._p0, x, y)

    def release(self, x, y):
        if not self.preview:
            return
        box = (*self._p0, x, y)
        self.preview = None
        self.history.execute(CropImage(box))
        self.on_change()


class SelectTool(Tool):
    """Selecciona, mueve y (con la manija inferior derecha) redimensiona."""

    def __init__(self, doc, history, style, on_change=None):
        super().__init__(doc, history, style, on_change)
        self.selected = None
        self.zoom = 1.0  # lo fija el lienzo; la manija mide HANDLE_PX en pantalla
        self._mode = None

    @property
    def handle_radius(self):
        return HANDLE_PX / max(self.zoom, 0.01)

    def select(self, index):
        self.selected = index
        self.on_change()

    def _on_handle(self, x, y):
        if self.selected is None or self.selected >= len(self.doc.objects):
            return False
        bx1, by1 = self.doc.objects[self.selected].bounds()[2:]
        r = self.handle_radius
        return abs(x - bx1) <= r and abs(y - by1) <= r

    def press(self, x, y):
        self._start = (x, y)
        self._total = (0.0, 0.0)
        self._mode = None
        if self._on_handle(x, y):
            self._mode = "resize"
            self._orig = copy.deepcopy(self.doc.objects[self.selected])
            self._scale = (1.0, 1.0)
            return
        hit = self.doc.hit_test(x, y)
        self.selected = hit
        if hit is not None:
            self._mode = "move"
        self.on_change()

    def drag(self, x, y):
        if self._mode == "move":
            dx, dy = x - self._start[0] - self._total[0], y - self._start[1] - self._total[1]
            self.doc.translate(self.selected, dx, dy)
            self._total = (self._total[0] + dx, self._total[1] + dy)
        elif self._mode == "resize":
            bx0, by0, bx1, by1 = self._orig.bounds()
            sx = max(0.05, (x - bx0) / max(bx1 - bx0, 1e-6))
            sy = max(0.05, (y - by0) / max(by1 - by0, 1e-6))
            if self._orig.kind == "text":
                sx = sy
            self._scale = (sx, sy)
            self.doc.objects[self.selected] = copy.deepcopy(self._orig)
            self.doc.resize_obj(self.selected, sx, sy)
        self.on_change()

    def release(self, x, y):
        if self._mode == "move":
            dx, dy = self._total
            self.doc.translate(self.selected, -dx, -dy)  # revierte la vista previa
            if dx or dy:
                self.history.execute(MoveObj(self.selected, dx, dy))
        elif self._mode == "resize":
            self.doc.objects[self.selected] = self._orig
            sx, sy = self._scale
            if (sx, sy) != (1.0, 1.0):
                self.history.execute(ResizeObj(self.selected, sx, sy))
        self._mode = None
        self.on_change()
