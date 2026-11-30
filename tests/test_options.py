import unittest

from capturapantalla.options import TOOL_ICONS, TOOL_LABELS, TOOL_NAMES, visible_options


class VisibleOptionsTest(unittest.TestCase):
    def test_select_and_crop_have_no_options(self):
        self.assertEqual(visible_options("select"), frozenset())
        self.assertEqual(visible_options("crop"), frozenset())

    def test_text_has_color_and_font(self):
        self.assertEqual(visible_options("text"), frozenset({"color", "font"}))

    def test_drawing_tools_have_color_and_width(self):
        for name in ("highlight", "pen", "arrow", "rect"):
            with self.subTest(tool=name):
                self.assertEqual(visible_options(name), frozenset({"color", "width"}))

    def test_every_tool_has_icon_and_label(self):
        self.assertEqual(TOOL_NAMES, ("select", "text", "highlight", "pen", "arrow", "rect", "crop"))
        for name in TOOL_NAMES:
            with self.subTest(tool=name):
                self.assertTrue(TOOL_ICONS[name])
                self.assertTrue(TOOL_LABELS[name].strip())

    def test_unknown_tool_has_no_options(self):
        self.assertEqual(visible_options("zzz"), frozenset())


if __name__ == "__main__":
    unittest.main()
