"""Ventana principal del editor."""
import io
import os

import gi
import PIL.Image

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

from .canvas import Canvas  # noqa: E402
from .files import ensure_png_path, load_image, suggest_save_path  # noqa: E402
from .history import (  # noqa: E402
    History, RemoveObj, ReorderLayer, ResizeImage, SetVisible,
)
from .model import Document  # noqa: E402
from .render import export_png, render  # noqa: E402
from .tools import (  # noqa: E402
    ArrowTool, CropTool, HighlightTool, PenTool, RectTool, SelectTool, Style, TextTool,
)

KIND_ES = {"text": "Texto", "pen": "Lápiz", "highlight": "Resaltado", "arrow": "Flecha", "rect": "Rectángulo"}
TOOLS = [
    ("select", "Seleccionar"), ("text", "Texto"), ("highlight", "Resaltar"),
    ("pen", "Lápiz"), ("arrow", "Flecha"), ("rect", "Rectángulo"), ("crop", "Recortar"),
]


def alert(parent, message, detail=""):
    dlg = Gtk.AlertDialog()
    dlg.set_message(message)
    if detail:
        dlg.set_detail(detail)
    dlg.show(parent)


class EditorWindow(Gtk.ApplicationWindow):
    def __init__(self, app, image=None, path=None):
        super().__init__(application=app, default_width=1200, default_height=780)
        self.path = path
        self.blank = image is None
        if image is None:
            image = PIL.Image.new("RGBA", (1000, 600), "white")
        self.doc = Document(image)
        self.history = History(self.doc)
        self.style = Style()
        self._refresh_pending = False
        self._refreshing = False
        self._tool_name = "select"
        self.set_title(self._title())

        self.canvas = Canvas(self.doc)
        self.select_tool = SelectTool(self.doc, self.history, self.style, self.on_change)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(self._build_toolbar())
        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        sw = Gtk.ScrolledWindow(hexpand=True, vexpand=True)
        sw.set_child(self.canvas)
        body.append(sw)
        body.append(self._build_layers())
        root.append(body)
        self.set_child(root)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)

        self._set_tool("select")
        self.canvas.fit(900, 600)

    # --- construcción ---
    def _title(self):
        name = os.path.basename(self.path) if self.path else "Sin título"
        return f"{name} — Editor de capturas"

    def _btn(self, label, cb, tip=None):
        b = Gtk.Button(label=label)
        b.connect("clicked", lambda *_: cb())
        if tip:
            b.set_tooltip_text(tip)
        return b

    def _build_toolbar(self):
        bar = Gtk.Box(spacing=6, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        first = None
        self._tool_buttons = {}
        for name, label in TOOLS:
            b = Gtk.ToggleButton(label=label)
            if first is None:
                first = b
            else:
                b.set_group(first)
            b.connect("toggled", self._on_tool_toggled, name)
            self._tool_buttons[name] = b
            bar.append(b)
        bar.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))

        self.color_btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
        c = Gdk.RGBA()
        c.red, c.green, c.blue, c.alpha = self.style.color
        self.color_btn.set_rgba(c)
        self.color_btn.connect("notify::rgba", self._on_color)
        bar.append(Gtk.Label(label="Color"))
        bar.append(self.color_btn)

        self.width_spin = Gtk.SpinButton.new_with_range(1, 60, 1)
        self.width_spin.set_value(self.style.width)
        self.width_spin.connect("value-changed", lambda s: setattr(self.style, "width", s.get_value()))
        bar.append(Gtk.Label(label="Grosor"))
        bar.append(self.width_spin)

        self.font_spin = Gtk.SpinButton.new_with_range(8, 200, 1)
        self.font_spin.set_value(self.style.font_size)
        self.font_spin.connect("value-changed", lambda s: setattr(self.style, "font_size", s.get_value()))
        bar.append(Gtk.Label(label="Fuente"))
        bar.append(self.font_spin)
        bar.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))

        self.undo_btn = self._btn("Deshacer", self.undo, "Ctrl+Z")
        self.redo_btn = self._btn("Rehacer", self.redo, "Ctrl+Mayús+Z")
        bar.append(self.undo_btn)
        bar.append(self.redo_btn)
        bar.append(self._btn("Tamaño imagen…", self.resize_dialog))
        bar.append(self._btn("−", lambda: self.canvas.set_zoom(self.canvas.zoom / 1.25), "Alejar"))
        bar.append(self._btn("+", lambda: self.canvas.set_zoom(self.canvas.zoom * 1.25), "Acercar"))
        bar.append(self._btn("100%", lambda: self.canvas.set_zoom(1.0)))
        spacer = Gtk.Box(hexpand=True)
        bar.append(spacer)
        bar.append(self._btn("Abrir…", self.open_dialog, "Ctrl+O"))
        bar.append(self._btn("Copiar", self.copy_to_clipboard, "Ctrl+C"))
        bar.append(self._btn("Guardar como…", self.save_dialog, "Ctrl+S"))

        sw = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC, vscrollbar_policy=Gtk.PolicyType.NEVER)
        sw.set_child(bar)
        return sw

    def _build_layers(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, width_request=260)
        title = Gtk.Label(label="Capas", xalign=0, margin_start=8, margin_top=6, margin_bottom=6)
        title.add_css_class("heading")
        box.append(title)
        self.layers = Gtk.ListBox()
        self.layers.connect("row-selected", self._on_row_selected)
        sw = Gtk.ScrolledWindow(vexpand=True)
        sw.set_child(self.layers)
        box.append(sw)
        return box

    # --- herramientas ---
    def _on_tool_toggled(self, btn, name):
        if btn.get_active():
            self._set_tool(name)

    def _set_tool(self, name):
        self._tool_name = name
        if not self._tool_buttons[name].get_active():
            self._tool_buttons[name].set_active(True)
            return
        args = (self.doc, self.history, self.style)
        if name == "select":
            tool = self.select_tool
        elif name == "text":
            tool = TextTool(*args, ask_text=self._ask_text, on_change=self.on_change)
        else:
            cls = {"highlight": HighlightTool, "pen": PenTool, "arrow": ArrowTool,
                   "rect": RectTool, "crop": CropTool}[name]
            tool = cls(*args, on_change=self.on_change)
        self.canvas.set_tool(tool)

    def _on_color(self, btn, _p):
        c = btn.get_rgba()
        self.style.color = (c.red, c.green, c.blue, c.alpha)

    def _ask_text(self):
        """Diálogo modal de texto; itera el main loop hasta que responda."""
        result = {"done": False, "text": None}
        win = Gtk.Window(title="Escribir texto", modal=True, transient_for=self,
                         default_width=420, default_height=220)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8,
                      margin_top=10, margin_bottom=10, margin_start=10, margin_end=10)
        tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, vexpand=True)
        sw = Gtk.ScrolledWindow(vexpand=True)
        sw.set_child(tv)
        box.append(sw)
        row = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        ok = Gtk.Button(label="Aceptar")
        ok.add_css_class("suggested-action")
        cancel = Gtk.Button(label="Cancelar")
        row.append(cancel)
        row.append(ok)
        box.append(row)
        win.set_child(box)

        def finish(text):
            result["text"], result["done"] = text, True
            win.close()

        def accept(*_):
            buf = tv.get_buffer()
            finish(buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False))

        ok.connect("clicked", accept)
        cancel.connect("clicked", lambda *_: finish(None))
        win.connect("close-request", lambda *_: (result.update(done=True), False)[1])
        k = Gtk.EventControllerKey()

        def on_key(_c, keyval, _code, state):
            if keyval == Gdk.KEY_Return and state & Gdk.ModifierType.CONTROL_MASK:
                accept()
                return True
            if keyval == Gdk.KEY_Escape:
                finish(None)
                return True
            return False

        k.connect("key-pressed", on_key)
        win.add_controller(k)
        win.present()
        tv.grab_focus()
        ctx = GLib.MainContext.default()
        while not result["done"]:
            ctx.iteration(True)
        return result["text"]

    # --- cambios y capas ---
    def on_change(self):
        self.canvas.update_size()
        if not self._refresh_pending:
            self._refresh_pending = True
            GLib.idle_add(self._refresh)

    def _refresh(self):
        self._refresh_pending = False
        self.undo_btn.set_sensitive(self.history.can_undo)
        self.redo_btn.set_sensitive(self.history.can_redo)
        self._refreshing = True
        while (r := self.layers.get_first_child()) is not None:
            self.layers.remove(r)
        sel = self.select_tool.selected
        n = len(self.doc.objects)
        for i in range(n - 1, -1, -1):
            o = self.doc.objects[i]
            row = Gtk.ListBoxRow()
            row.idx = i
            h = Gtk.Box(spacing=4, margin_start=6, margin_end=6, margin_top=3, margin_bottom=3)
            eye = Gtk.CheckButton()
            eye.set_active(o.visible)
            eye.set_tooltip_text("Mostrar/ocultar")
            eye.connect("toggled", lambda b, i=i: self._exec(SetVisible(i, b.get_active())))
            h.append(eye)
            label = o.name or KIND_ES.get(o.kind, o.kind)
            if o.kind == "text":
                label += f": {o.text.strip().splitlines()[0][:18]}" if o.text.strip() else ""
            h.append(Gtk.Label(label=label, xalign=0, hexpand=True, ellipsize=3))
            for txt, cmd in (("▲", lambda i=i: self._reorder(i, i + 1)),
                             ("▼", lambda i=i: self._reorder(i, i - 1)),
                             ("✕", lambda i=i: self._remove(i))):
                b = Gtk.Button(label=txt)
                b.add_css_class("flat")
                b.connect("clicked", lambda _b, cmd=cmd: cmd())
                h.append(b)
            row.set_child(h)
            self.layers.append(row)
            if sel == i:
                self.layers.select_row(row)
        self._refreshing = False
        self.canvas.queue_draw()
        return False

    def _on_row_selected(self, lb, row):
        if self._refreshing or row is None:
            return
        self.select_tool.selected = row.idx
        if self._tool_name != "select":
            self._tool_buttons["select"].set_active(True)
        self.canvas.queue_draw()

    def _exec(self, cmd):
        self.history.execute(cmd)
        self.on_change()

    def _reorder(self, i, new):
        if 0 <= new < len(self.doc.objects):
            self._exec(ReorderLayer(i, new))
            self.select_tool.selected = new

    def _remove(self, i):
        self.select_tool.selected = None
        self._exec(RemoveObj(i))

    def undo(self):
        if self.history.undo():
            self.select_tool.selected = None
            self.on_change()

    def redo(self):
        if self.history.redo():
            self.select_tool.selected = None
            self.on_change()

    def _on_key(self, _c, keyval, _code, state):
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(state & Gdk.ModifierType.SHIFT_MASK)
        k = Gdk.keyval_to_lower(keyval)
        if ctrl and k == Gdk.KEY_z:
            self.redo() if shift else self.undo()
        elif ctrl and k == Gdk.KEY_y:
            self.redo()
        elif ctrl and k == Gdk.KEY_s:
            self.save_dialog()
        elif ctrl and k == Gdk.KEY_o:
            self.open_dialog()
        elif ctrl and k == Gdk.KEY_c:
            self.copy_to_clipboard()
        elif keyval == Gdk.KEY_Delete and self.select_tool.selected is not None:
            self._remove(self.select_tool.selected)
        elif keyval == Gdk.KEY_Escape:
            self.select_tool.selected = None
            self.on_change()
        else:
            return False
        return True

    # --- archivo ---
    def load_path(self, path):
        """Carga una imagen en esta ventana (si estaba en blanco) o abre otra."""
        try:
            img = load_image(path)
        except ValueError as e:
            alert(self, "No se pudo abrir la imagen", str(e))
            return
        if not self.blank:
            self.get_application().open_image(img, path)
            return
        self.blank = False
        self.path = path
        self.doc.base, self.doc.objects = img, []
        self.history = History(self.doc)
        self.select_tool = SelectTool(self.doc, self.history, self.style, self.on_change)
        self.set_title(self._title())
        self._set_tool(self._tool_name)
        self.canvas.fit(900, 600)
        self.on_change()

    def open_dialog(self):
        dlg = Gtk.FileDialog(title="Abrir imagen")
        flt = Gtk.FileFilter(name="Imágenes")
        flt.add_mime_type("image/png")
        flt.add_mime_type("image/jpeg")
        flt.add_mime_type("image/webp")
        flt.add_mime_type("image/bmp")
        store = Gio.ListStore.new(Gtk.FileFilter)
        store.append(flt)
        dlg.set_filters(store)

        def done(d, res):
            try:
                f = d.open_finish(res)
            except GLib.Error:
                return
            self.load_path(f.get_path())

        dlg.open(self, None, done)

    def save_dialog(self):
        original = self.path or os.path.expanduser("~/Imágenes/captura.png")
        suggested = suggest_save_path(original)
        dlg = Gtk.FileDialog(title="Guardar como PNG", initial_name=os.path.basename(suggested))
        folder = os.path.dirname(suggested)
        if os.path.isdir(folder):
            dlg.set_initial_folder(Gio.File.new_for_path(folder))

        def done(d, res):
            try:
                f = d.save_finish(res)
            except GLib.Error:
                return
            chosen = f.get_path()
            p = ensure_png_path(chosen)
            if p != chosen and os.path.exists(p):
                # El diálogo no confirmó este nombre: pedir confirmación aquí.
                ask = Gtk.AlertDialog()
                ask.set_message(f"{os.path.basename(p)} ya existe")
                ask.set_detail("¿Quieres reemplazarlo?")
                ask.set_buttons(["Cancelar", "Reemplazar"])
                ask.set_cancel_button(0)
                ask.set_default_button(0)

                def answered(a, r):
                    try:
                        if a.choose_finish(r) == 1:
                            self._write_png(p)
                    except GLib.Error:
                        pass

                ask.choose(self, None, answered)
                return
            self._write_png(p)

        dlg.save(self, None, done)

    def _write_png(self, path):
        try:
            export_png(self.doc, path)
        except Exception as e:  # noqa: BLE001
            alert(self, "No se pudo guardar", str(e))

    def copy_to_clipboard(self):
        import cairo
        w, h = self.doc.base.size
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        render(self.doc, cairo.Context(surf))
        buf = io.BytesIO()
        surf.write_to_png(buf)
        tex = Gdk.Texture.new_from_bytes(GLib.Bytes.new(buf.getvalue()))
        self.get_clipboard().set_content(Gdk.ContentProvider.new_for_value(tex))

    def resize_dialog(self):
        w0, h0 = self.doc.base.size
        win = Gtk.Window(title="Tamaño de la imagen", modal=True, transient_for=self, resizable=False)
        grid = Gtk.Grid(row_spacing=8, column_spacing=8, margin_top=12, margin_bottom=12,
                        margin_start=12, margin_end=12)
        sw_ = Gtk.SpinButton.new_with_range(1, 20000, 1)
        sh_ = Gtk.SpinButton.new_with_range(1, 20000, 1)
        sw_.set_value(w0)
        sh_.set_value(h0)
        keep = Gtk.CheckButton(label="Mantener proporción", active=True)
        lock = {"busy": False}

        def link(src, dst, ratio):
            def f(_s):
                if lock["busy"] or not keep.get_active():
                    return
                lock["busy"] = True
                dst.set_value(max(1, round(src.get_value() * ratio)))
                lock["busy"] = False
            return f

        sw_.connect("value-changed", link(sw_, sh_, h0 / w0))
        sh_.connect("value-changed", link(sh_, sw_, w0 / h0))
        grid.attach(Gtk.Label(label="Ancho", xalign=0), 0, 0, 1, 1)
        grid.attach(sw_, 1, 0, 1, 1)
        grid.attach(Gtk.Label(label="Alto", xalign=0), 0, 1, 1, 1)
        grid.attach(sh_, 1, 1, 1, 1)
        grid.attach(keep, 0, 2, 2, 1)
        ok = Gtk.Button(label="Aplicar")
        ok.add_css_class("suggested-action")

        def apply(*_):
            self._exec(ResizeImage(sw_.get_value_as_int(), sh_.get_value_as_int()))
            win.close()

        ok.connect("clicked", apply)
        grid.attach(ok, 0, 3, 2, 1)
        win.set_child(grid)
        win.present()
