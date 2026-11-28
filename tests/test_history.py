import unittest
from PIL import Image
from capturapantalla.model import Document, Obj
from capturapantalla.history import (History, AddObj, CropImage, ResizeImage, ResizeObj)


def make():
    d = Document(Image.new("RGBA", (200, 100), "white"))
    return d, History(d)


def rect(x0=10, y0=10, x1=20, y1=20):
    return Obj(kind="rect", points=[(x0, y0), (x1, y1)])


class HistoryTests(unittest.TestCase):
    def test_undo_redo_add(self):
        d, h = make()
        h.execute(AddObj(rect()))
        self.assertEqual(len(d.objects), 1)
        self.assertTrue(h.undo())
        self.assertEqual(len(d.objects), 0)
        self.assertTrue(h.redo())
        self.assertEqual(len(d.objects), 1)

    def test_undo_on_empty_returns_false(self):
        _, h = make()
        self.assertFalse(h.undo())
        self.assertFalse(h.redo())

    def test_new_execute_clears_redo(self):
        _, h = make()
        h.execute(AddObj(rect()))
        h.undo()
        self.assertTrue(h.can_redo)
        h.execute(AddObj(rect()))
        self.assertFalse(h.can_redo)

    def test_crop_shifts_objects_and_undo_restores_base(self):
        d, h = make()
        h.execute(AddObj(rect(50, 40, 60, 50)))
        h.execute(CropImage((30, 20, 130, 80)))
        self.assertEqual(d.base.size, (100, 60))
        self.assertEqual(d.objects[0].points, [(20, 20), (30, 30)])
        h.undo()
        self.assertEqual(d.base.size, (200, 100))
        self.assertEqual(d.objects[0].points, [(50, 40), (60, 50)])

    def test_crop_zero_area_is_ignored(self):
        d, h = make()
        h.execute(CropImage((10, 10, 10, 50)))
        self.assertEqual(d.base.size, (200, 100))
        self.assertFalse(h.can_undo)

    def test_crop_clamps_to_image(self):
        d, h = make()
        h.execute(CropImage((-50, -50, 100, 500)))
        self.assertEqual(d.base.size, (100, 100))

    def test_crop_fully_outside_is_ignored(self):
        d, h = make()
        h.execute(CropImage((300, 300, 400, 400)))
        self.assertEqual(d.base.size, (200, 100))
        self.assertFalse(h.can_undo)

    def test_resize_image_scales_objects(self):
        d, h = make()
        h.execute(AddObj(rect(10, 10, 20, 20)))
        h.execute(ResizeImage(400, 200))
        self.assertEqual(d.base.size, (400, 200))
        self.assertEqual(d.objects[0].points, [(20, 20), (40, 40)])
        h.undo()
        self.assertEqual(d.base.size, (200, 100))
        self.assertEqual(d.objects[0].points, [(10, 10), (20, 20)])

    def test_redo_after_crop_undo_places_objects_correctly(self):
        d = Document(Image.new("RGBA", (200, 200), "white"))
        h = History(d)
        h.execute(AddObj(rect(100, 100, 150, 150)))
        h.execute(CropImage((50, 50, 200, 200)))
        h.undo(); h.undo(); h.redo(); h.redo()
        self.assertEqual(d.objects[0].points, [(50, 50), (100, 100)])

    def test_redo_after_resize_undo_places_objects_correctly(self):
        d = Document(Image.new("RGBA", (200, 200), "white"))
        h = History(d)
        h.execute(AddObj(rect(10, 10, 20, 20)))
        h.execute(ResizeImage(100, 100))
        h.undo(); h.undo(); h.redo(); h.redo()
        self.assertEqual(d.objects[0].points, [(5, 5), (10, 10)])

    def test_resize_obj_undo_redo_undo_is_stable(self):
        d, h = make()
        h.execute(AddObj(rect(10, 10, 20, 20)))
        h.execute(ResizeObj(0, 2, 2))
        h.undo(); h.redo(); h.undo()
        self.assertEqual(d.objects[0].points, [(10, 10), (20, 20)])
        h.redo()
        self.assertEqual(d.objects[0].points, [(10, 10), (30, 30)])


if __name__ == "__main__":
    unittest.main()
