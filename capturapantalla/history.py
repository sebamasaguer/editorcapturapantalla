"""Historial deshacer/rehacer basado en comandos sobre el Document."""
import copy

import PIL.Image


class Command:
    def apply(self, doc) -> bool:
        """Aplica el comando. Devuelve False si no hace nada (no se registra)."""
        raise NotImplementedError

    def revert(self, doc):
        raise NotImplementedError


class AddObj(Command):
    def __init__(self, obj):
        self.obj = obj
        self.index = None

    def apply(self, doc):
        self.index = doc.add(copy.deepcopy(self.obj))
        return True

    def revert(self, doc):
        doc.remove(self.index)


class RemoveObj(Command):
    def __init__(self, index):
        self.index = index
        self.obj = None

    def apply(self, doc):
        if not 0 <= self.index < len(doc.objects):
            return False
        self.obj = doc.remove(self.index)
        return True

    def revert(self, doc):
        doc.objects.insert(self.index, self.obj)


class MoveObj(Command):
    def __init__(self, index, dx, dy):
        self.index, self.dx, self.dy = index, dx, dy

    def apply(self, doc):
        doc.translate(self.index, self.dx, self.dy)
        return True

    def revert(self, doc):
        doc.translate(self.index, -self.dx, -self.dy)


class ResizeObj(Command):
    def __init__(self, index, sx, sy):
        self.index, self.sx, self.sy = index, sx, sy
        self._before = None

    def apply(self, doc):
        self._before = copy.deepcopy(doc.objects[self.index])
        doc.resize_obj(self.index, self.sx, self.sy)
        return True

    def revert(self, doc):
        doc.objects[self.index] = self._before


class SetVisible(Command):
    def __init__(self, index, visible):
        self.index, self.visible = index, visible
        self._prev = None

    def apply(self, doc):
        self._prev = doc.objects[self.index].visible
        doc.objects[self.index].visible = self.visible
        return self._prev != self.visible

    def revert(self, doc):
        doc.objects[self.index].visible = self._prev


class ReorderLayer(Command):
    def __init__(self, index, new_index):
        self.index, self.new_index = index, new_index

    def apply(self, doc):
        if self.index == self.new_index or not (
            0 <= self.new_index < len(doc.objects)
        ):
            return False
        doc.move_layer(self.index, self.new_index)
        return True

    def revert(self, doc):
        doc.move_layer(self.new_index, self.index)


class _ImageCommand(Command):
    """Base para comandos que cambian la imagen y los objetos a la vez."""

    def _snapshot(self, doc):
        self._base = doc.base
        self._objects = copy.deepcopy(doc.objects)

    def revert(self, doc):
        doc.base = self._base
        doc.objects = self._objects


class CropImage(_ImageCommand):
    def __init__(self, box):
        self.box = box

    def apply(self, doc):
        w, h = doc.base.size
        l, t, r, b = self.box
        l, r = sorted((l, r))
        t, b = sorted((t, b))
        l, t = max(0, int(l)), max(0, int(t))
        r, b = min(w, int(r)), min(h, int(b))
        if r - l <= 0 or b - t <= 0:
            return False
        self._snapshot(doc)
        doc.base = doc.base.crop((l, t, r, b))
        for i in range(len(doc.objects)):
            doc.translate(i, -l, -t)
        return True


class ResizeImage(_ImageCommand):
    def __init__(self, width, height):
        self.width, self.height = int(width), int(height)

    def apply(self, doc):
        w, h = doc.base.size
        if self.width <= 0 or self.height <= 0 or (self.width, self.height) == (w, h):
            return False
        self._snapshot(doc)
        sx, sy = self.width / w, self.height / h
        doc.base = doc.base.resize((self.width, self.height), PIL.Image.LANCZOS)
        for o in doc.objects:
            o.points = [(x * sx, y * sy) for x, y in o.points]
            o.width *= (sx + sy) / 2
            o.font_size *= sy
        return True


class History:
    def __init__(self, doc):
        self.doc = doc
        self._undo = []
        self._redo = []

    @property
    def can_undo(self):
        return bool(self._undo)

    @property
    def can_redo(self):
        return bool(self._redo)

    def execute(self, cmd):
        if cmd.apply(self.doc):
            self._undo.append(cmd)
            self._redo.clear()

    def undo(self) -> bool:
        if not self._undo:
            return False
        cmd = self._undo.pop()
        cmd.revert(self.doc)
        self._redo.append(cmd)
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        cmd = self._redo.pop()
        cmd.apply(self.doc)
        self._undo.append(cmd)
        return True
