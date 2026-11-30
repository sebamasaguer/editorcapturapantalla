"""Lienzo GTK4: muestra el documento, delega el ratón en la herramienta activa."""
import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from .render import render, _draw_obj  # noqa: E402
from .tools import SelectTool  # noqa: E402


class Canvas(Gtk.DrawingArea):
    def __init__(self, doc):
        super().__init__()
        self.doc = doc
        self.tool = None
        self.zoom = 1.0
        self.on_zoom = None
        self.set_draw_func(self._draw)

        drag = Gtk.GestureDrag()
        drag.connect("drag-begin", self._on_begin)
        drag.connect("drag-update", self._on_update)
        drag.connect("drag-end", self._on_end)
        self.add_controller(drag)

        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll.connect("scroll", self._on_scroll)
        self.add_controller(scroll)
        self._start = (0, 0)
        self.update_size()

    # --- tamaño y zoom ---
    def update_size(self):
        w, h = self.doc.base.size
        self.set_content_width(max(1, int(w * self.zoom)))
        self.set_content_height(max(1, int(h * self.zoom)))
        self.queue_draw()

    def set_zoom(self, z):
        self.zoom = min(8.0, max(0.05, z))
        if self.tool:
            self.tool.zoom = self.zoom
        self.update_size()
        if self.on_zoom:
            self.on_zoom(self.zoom)

    def fit(self, avail_w, avail_h):
        w, h = self.doc.base.size
        self.set_zoom(min(1.0, avail_w / w, avail_h / h))

    def set_tool(self, tool):
        self.tool = tool
        tool.zoom = self.zoom
        self.queue_draw()

    def _on_scroll(self, ctrl, dx, dy):
        if ctrl.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            self.set_zoom(self.zoom * (0.9 if dy > 0 else 1.1))
            return True
        return False

    # --- ratón ---
    def _img(self, sx, sy):
        return sx / self.zoom, sy / self.zoom

    def _on_begin(self, g, x, y):
        self._start = (x, y)
        if self.tool:
            self.tool.zoom = self.zoom
            self.tool.press(*self._img(x, y))
        self.queue_draw()

    def _on_update(self, g, dx, dy):
        if self.tool:
            self.tool.drag(*self._img(self._start[0] + dx, self._start[1] + dy))
        self.queue_draw()

    def _on_end(self, g, dx, dy):
        if self.tool:
            self.tool.release(*self._img(self._start[0] + dx, self._start[1] + dy))
        self.queue_draw()

    # --- dibujo ---
    def _draw(self, area, ctx, width, height):
        ctx.save()
        ctx.scale(self.zoom, self.zoom)
        render(self.doc, ctx)
        pv = getattr(self.tool, "preview", None)
        if pv is not None:
            if isinstance(pv, tuple):  # caja de recorte
                x0, y0, x1, y1 = pv
                ctx.set_source_rgba(0, 0, 0, 0.35)
                ctx.rectangle(0, 0, *self.doc.base.size)
                ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
                ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
                ctx.fill()
                ctx.set_source_rgba(1, 1, 1, 1)
                ctx.set_line_width(1 / self.zoom)
                ctx.set_dash([6 / self.zoom, 4 / self.zoom])
                ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
                ctx.stroke()
            else:
                _draw_obj(ctx, pv)
        if isinstance(self.tool, SelectTool) and self.tool.selected is not None:
            if self.tool.selected < len(self.doc.objects):
                o = self.doc.objects[self.tool.selected]
                x0, y0, x1, y1 = o.bounds()
                ctx.set_source_rgba(0.2, 0.5, 1, 1)
                ctx.set_line_width(1.5 / self.zoom)
                ctx.set_dash([5 / self.zoom, 3 / self.zoom])
                ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
                ctx.stroke()
                ctx.set_dash([])
                r = self.tool.handle_radius
                ctx.rectangle(x1 - r / 2, y1 - r / 2, r, r)
                ctx.set_source_rgba(1, 1, 1, 1)
                ctx.fill_preserve()
                ctx.set_source_rgba(0.2, 0.5, 1, 1)
                ctx.stroke()
        ctx.restore()
