"""Aplicación GTK: abre archivos pasados por argumento o la última captura."""
import sys

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk  # noqa: E402

from .files import latest_capture, load_image  # noqa: E402
from .window import EditorWindow, alert  # noqa: E402


class EditorApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="ar.capturapantalla.Editor",
                         flags=Gio.ApplicationFlags.HANDLES_OPEN)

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
