import unittest
from PIL import Image
from capturapantalla.model import Document, Obj


def rect(x0, y0, x1, y1, **kw):
    return Obj(kind="rect", points=[(x0, y0), (x1, y1)], **kw)


def doc():
    return Document(Image.new("RGBA", (200, 100), "white"))


class ModelTests(unittest.TestCase):
    def test_add_returns_index(self):
        d = doc()
        self.assertEqual(d.add(rect(0, 0, 10, 10)), 0)
        self.assertEqual(d.add(rect(0, 0, 10, 10)), 1)

    def test_hit_test_returns_topmost_visible(self):
        d = doc()
        d.add(rect(0, 0, 50, 50))
        d.add(rect(10, 10, 60, 60))
        top = d.add(rect(10, 10, 60, 60))
        self.assertEqual(d.hit_test(20, 20), top)
        d.objects[top].visible = False
        self.assertEqual(d.hit_test(20, 20), 1)

    def test_hit_test_miss_returns_none(self):
        d = doc()
        d.add(rect(0, 0, 10, 10))
        self.assertIsNone(d.hit_test(100, 90))

    def test_translate_moves_points(self):
        d = doc()
        i = d.add(rect(0, 0, 10, 10))
        d.translate(i, 5, 7)
        self.assertEqual(d.objects[i].points, [(5, 7), (15, 17)])

    def test_resize_obj_scales_from_top_left(self):
        d = doc()
        i = d.add(rect(10, 10, 20, 30))
        d.resize_obj(i, 2, 0.5)
        self.assertEqual(d.objects[i].points, [(10, 10), (30, 20)])

    def test_move_layer_reorders(self):
        d = doc()
        a = Obj(kind="rect", points=[(0, 0), (1, 1)], name="a")
        b = Obj(kind="rect", points=[(0, 0), (1, 1)], name="b")
        d.add(a)
        d.add(b)
        d.move_layer(0, 1)
        self.assertEqual([o.name for o in d.objects], ["b", "a"])


if __name__ == "__main__":
    unittest.main()
