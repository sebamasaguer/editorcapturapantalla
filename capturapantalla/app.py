"""Aplicación GTK: abre archivos pasados por argumento o la última captura."""
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from .files import latest_capture, load_image  # noqa: E402
from .window import EditorWindow, alert  # noqa: E402


class EditorApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id="ar.capturapantalla.Editor",
                         flags=Gio.ApplicationFlags.HANDLES_OPEN)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(
            os.path.join(os.path.dirname(__file__), "icons"))
        css = Gtk.CssProvider()
        css.load_from_path(os.path.join(os.path.dirname(__file__), "style.css"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def open_image(self, image, path):
        EditorWindow(self, image, path).present()

    def open_path(self, path):
        try:
            self.open_image(load_image(path), path)
        except ValueError as e:
            win = EditorWindow(self)
            win.present()
            alert(win, "No se pudo abrir la imagen", str(e))

    def do_open(self, files, n_files, hint):
        for f in files:
            self.open_path(f.get_path())

    def do_activate(self):
        path = latest_capture()
        if path:
            self.open_path(path)
            return
        win = EditorWindow(self)
        win.present()
        alert(win, "No hay capturas todavía",
              "No encontré imágenes en tu carpeta de capturas. Elige un archivo para abrir.")
        GLib.idle_add(lambda: (win.open_dialog(), False)[1])


def main():
    return EditorApp().run(sys.argv)
