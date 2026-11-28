import unittest
from PIL import Image
from capturapantalla.model import Document, Obj
from capturapantalla.history import History
from capturapantalla.tools import (
    Style, PenTool, HighlightTool, ArrowTool, RectTool, TextTool, SelectTool, CropTool,
)


def make():
    d = Document(Image.new("RGBA", (200, 100), "white"))
    return d, History(d), Style()


def drag(tool, *pts):
    tool.press(*pts[0])
    for p in pts[1:-1]:
        tool.drag(*p)
    tool.drag(*pts[-1])
    tool.release(*pts[-1])


class ToolTests(unittest.TestCase):
    def test_pen_creates_object_with_points(self):
        d, h, s = make()
        drag(PenTool(d, h, s), (1, 1), (5, 5), (9, 2))
        self.assertEqual(len(d.objects), 1)
        self.assertEqual(d.objects[0].kind, "pen")
        self.assertGreaterEqual(len(d.objects[0].points), 3)

    def test_highlight_is_semitransparent(self):
        d, h, s = make()
        drag(HighlightTool(d, h, s), (10, 10), (80, 10))
        self.assertEqual(d.objects[0].kind, "highlight")
        self.assertLess(d.objects[0].color[3], 1.0)

    def test_arrow_keeps_direction(self):
        d, h, s = make()
        drag(ArrowTool(d, h, s), (50, 50), (10, 10))
        self.assertEqual(d.objects[0].points, [(50, 50), (10, 10)])

    def test_rect_tool_normalizes_negative_drag(self):
        d, h, s = make()
        drag(RectTool(d, h, s), (50, 40), (10, 10))
        self.assertEqual(d.objects[0].points, [(10, 10), (50, 40)])

    def test_click_without_drag_creates_no_rect(self):
        d, h, s = make()
        t = RectTool(d, h, s)
        t.press(5, 5)
        t.release(5, 5)
        self.assertEqual(d.objects, [])

    def test_select_tool_moves_object_and_undo(self):
        d, h, s = make()
        drag(RectTool(d, h, s), (10, 10), (50, 50))
        sel = SelectTool(d, h, s)
        drag(sel, (30, 10), (40, 15), (50, 20))
        self.assertEqual(d.objects[0].points, [(30, 20), (70, 60)])
        h.undo()
        self.assertEqual(d.objects[0].points, [(10, 10), (50, 50)])

    def test_select_tool_resizes_with_handle(self):
        d, h, s = make()
        drag(RectTool(d, h, s), (10, 10), (50, 50))
        sel = SelectTool(d, h, s)
        sel.press(30, 10)
        sel.release(30, 10)  # selecciona
        bx1, by1 = d.objects[0].bounds()[2:]
        drag(sel, (bx1, by1), (bx1 + 40, by1))
        x1, y1 = d.objects[0].points[1]
        self.assertGreater(x1, 80)
        self.assertEqual(y1, 50)
        h.undo()
        self.assertEqual(d.objects[0].points[1], (50, 50))

    def test_handle_grab_area_scales_with_zoom(self):
        d, h, s = make()
        drag(RectTool(d, h, s), (10, 10), (50, 50))
        sel = SelectTool(d, h, s)
        sel.press(30, 10); sel.release(30, 10)
        bx1, by1 = d.objects[0].bounds()[2:]
        sel.zoom = 1.0
        drag(sel, (bx1 + 30, by1), (bx1 + 60, by1))  # lejos de la manija a zoom 1
        self.assertEqual(d.objects[0].points[1], (50, 50))
        sel2 = SelectTool(d, h, s)
        sel2.selected = 0
        sel2.zoom = 0.2  # manija de ~50 px de imagen
        drag(sel2, (bx1 + 30, by1), (bx1 + 60, by1))
        self.assertGreater(d.objects[0].points[1][0], 50)

    def test_select_on_empty_area_deselects(self):
        d, h, s = make()
        drag(RectTool(d, h, s), (10, 10), (50, 50))
        sel = SelectTool(d, h, s)
        sel.press(30, 10)
        sel.release(30, 10)
        self.assertEqual(sel.selected, 0)
        sel.press(150, 90)
        sel.release(150, 90)
        self.assertIsNone(sel.selected)

    def test_text_tool_adds_text(self):
        d, h, s = make()
        t = TextTool(d, h, s, ask_text=lambda: "hola ñandú")
        t.press(5, 5)
        t.release(5, 5)
        self.assertEqual(d.objects[0].text, "hola ñandú")
        self.assertEqual(d.objects[0].points, [(5, 5)])

    def test_text_tool_cancel_creates_nothing(self):
        d, h, s = make()
        t = TextTool(d, h, s, ask_text=lambda: None)
        t.press(5, 5)
        t.release(5, 5)
        self.assertEqual(d.objects, [])

    def test_text_tool_empty_string_creates_nothing(self):
        d, h, s = make()
        t = TextTool(d, h, s, ask_text=lambda: "  \n ")
        t.press(5, 5)
        t.release(5, 5)
        self.assertEqual(d.objects, [])

    def test_crop_tool_crops_image(self):
        d, h, s = make()
        drag(CropTool(d, h, s), (20, 10), (120, 60))
        self.assertEqual(d.base.size, (100, 50))

    def test_crop_tool_empty_selection_ignored(self):
        d, h, s = make()
        t = CropTool(d, h, s)
        t.press(20, 10)
        t.release(20, 10)
        self.assertEqual(d.base.size, (200, 100))
        self.assertFalse(h.can_undo)


if __name__ == "__main__":
    unittest.main()
