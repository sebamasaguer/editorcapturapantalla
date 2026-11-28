import os
import tempfile
import unittest
from PIL import Image
from capturapantalla.model import Document, Obj
from capturapantalla.render import export_png, pil_to_surface


def export(doc):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "o.png")
        export_png(doc, p)
        return Image.open(p).convert("RGBA")


def make():
    return Document(Image.new("RGBA", (100, 80), "white"))


class RenderTests(unittest.TestCase):
    def test_export_png_size_matches_base(self):
        self.assertEqual(export(make()).size, (100, 80))

    def test_export_draws_rect_pixels(self):
        d = make()
        d.add(Obj(kind="rect", points=[(10, 10), (50, 50)], color=(1, 0, 0, 1), width=3))
        im = export(d)
        self.assertEqual(im.getpixel((10, 30))[:3], (255, 0, 0))  # borde
        self.assertEqual(im.getpixel((30, 30))[:3], (255, 255, 255))  # interior vacío

    def test_hidden_object_not_drawn(self):
        d = make()
        d.add(Obj(kind="rect", points=[(10, 10), (50, 50)], color=(1, 0, 0, 1), visible=False))
        self.assertEqual(export(d).getpixel((10, 30))[:3], (255, 255, 255))

    def test_highlight_keeps_underlying_visible(self):
        d = make()
        d.add(Obj(kind="highlight", points=[(10, 40), (90, 40)], color=(1, 1, 0, 0.5), width=20))
        px = export(d).getpixel((50, 40))
        self.assertEqual(px[2] < 255, True)  # amarillo: azul reducido
        self.assertEqual(px[0], 255)

    def test_text_with_unicode_and_newlines_does_not_raise(self):
        d = make()
        d.add(Obj(kind="text", points=[(5, 5)], text="ñandú ✓\nlínea 2", font_size=14))
        im = export(d)
        self.assertTrue(any(p[:3] != (255, 255, 255) for p in im.getdata()))

    def test_empty_text_does_not_raise(self):
        d = make()
        d.add(Obj(kind="text", points=[(5, 5)], text=""))
        export(d)

    def test_arrow_head_is_filled(self):
        d = make()
        d.add(Obj(kind="arrow", points=[(5, 40), (90, 40)], color=(0, 0.6, 0, 1), width=3))
        px = export(d).getpixel((82, 43))  # dentro de la cabeza, fuera del cuerpo
        self.assertNotEqual(px[:3], (255, 255, 255))

    def test_arrow_and_pen_do_not_raise(self):
        d = make()
        d.add(Obj(kind="arrow", points=[(5, 5), (60, 60)]))
        d.add(Obj(kind="pen", points=[(5, 5), (10, 20), (30, 25)]))
        d.add(Obj(kind="pen", points=[(5, 5)]))  # un solo punto
        export(d)

    def test_surface_is_cached_per_image(self):
        a = Image.new("RGBA", (10, 10), "white")
        b = Image.new("RGBA", (10, 10), "black")
        self.assertIs(pil_to_surface(a), pil_to_surface(a))
        self.assertIsNot(pil_to_surface(a), pil_to_surface(b))


if __name__ == "__main__":
    unittest.main()
