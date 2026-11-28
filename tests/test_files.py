import os
import tempfile
import time
import unittest
from PIL import Image
from capturapantalla.files import load_image, suggest_save_path, latest_capture, ensure_png_path


def png(path):
    Image.new("RGB", (4, 4), "red").save(path)


class FilesTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_load_missing_raises_valueerror(self):
        with self.assertRaises(ValueError):
            load_image(os.path.join(self.d, "no.png"))

    def test_load_non_image_raises_valueerror(self):
        p = os.path.join(self.d, "a.png")
        open(p, "w").write("hola")
        with self.assertRaises(ValueError):
            load_image(p)

    def test_load_returns_rgba(self):
        p = os.path.join(self.d, "a.png")
        png(p)
        self.assertEqual(load_image(p).mode, "RGBA")

    def test_suggest_never_returns_existing_path(self):
        p = os.path.join(self.d, "foto.png")
        png(p)
        s1 = suggest_save_path(p)
        self.assertEqual(os.path.basename(s1), "foto-editada.png")
        png(s1)
        s2 = suggest_save_path(p)
        self.assertEqual(os.path.basename(s2), "foto-editada-2.png")

    def test_suggest_jpeg_becomes_png(self):
        p = os.path.join(self.d, "foto.jpg")
        self.assertEqual(os.path.basename(suggest_save_path(p)), "foto-editada.png")

    def test_latest_capture_picks_newest(self):
        a, b = os.path.join(self.d, "a.png"), os.path.join(self.d, "b.png")
        png(a)
        png(b)
        os.utime(a, (time.time() - 100, time.time() - 100))
        open(os.path.join(self.d, "notas.txt"), "w").write("x")
        self.assertEqual(latest_capture(self.d), b)

    def test_latest_capture_empty_or_missing_dir_returns_none(self):
        self.assertIsNone(latest_capture(self.d))
        self.assertIsNone(latest_capture(os.path.join(self.d, "nada")))

    def test_ensure_png_path(self):
        self.assertEqual(ensure_png_path("/x/a"), "/x/a.png")
        self.assertEqual(ensure_png_path("/x/a.PNG"), "/x/a.PNG")
        self.assertEqual(ensure_png_path("/x/a.jpg"), "/x/a.png")
        self.assertEqual(ensure_png_path("/x/a.v2"), "/x/a.v2.png")

    def test_default_folders_ignore_generic_pictures(self):
        home = os.path.join(self.d, "home")
        os.makedirs(os.path.join(home, "Imágenes"))
        png(os.path.join(home, "Imágenes", "foto.png"))
        old = os.environ.get("HOME")
        os.environ["HOME"] = home
        try:
            self.assertIsNone(latest_capture())
            os.makedirs(os.path.join(home, "Imágenes", "Capturas de pantalla"))
            c = os.path.join(home, "Imágenes", "Capturas de pantalla", "c.png")
            png(c)
            self.assertEqual(latest_capture(), c)
        finally:
            os.environ["HOME"] = old


if __name__ == "__main__":
    unittest.main()
