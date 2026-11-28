"""Carga de imágenes, nombres de guardado y búsqueda de la última captura."""
import os

import PIL.Image

EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
DEFAULT_FOLDERS = (
    "~/Imágenes/Capturas de pantalla",
    "~/Pictures/Screenshots",
)


def load_image(path: str) -> PIL.Image.Image:
    if not os.path.isfile(path):
        raise ValueError(f"No existe el archivo: {path}")
    try:
        with PIL.Image.open(path) as im:
            return im.convert("RGBA")
    except Exception as e:
        raise ValueError(f"No se pudo abrir como imagen: {path}") from e


def suggest_save_path(original: str) -> str:
    base, _ = os.path.splitext(original)
    cand = f"{base}-editada.png"
    n = 2
    while os.path.exists(cand):
        cand = f"{base}-editada-{n}.png"
        n += 1
    return cand


def ensure_png_path(path: str) -> str:
    """Fuerza la extensión .png (reemplazando otra extensión de imagen)."""
    base, ext = os.path.splitext(path)
    if ext.lower() == ".png":
        return path
    if ext.lower() in EXTS:
        return base + ".png"
    return path + ".png"


def _newest_in(folder: str):
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    files = [
        os.path.join(folder, n)
        for n in names
        if n.lower().endswith(EXTS) and os.path.isfile(os.path.join(folder, n))
    ]
    return max(files, key=os.path.getmtime) if files else None


def latest_capture(folder: str | None = None) -> str | None:
    if folder is not None:
        return _newest_in(folder)
    for f in DEFAULT_FOLDERS:
        found = _newest_in(os.path.expanduser(f))
        if found:
            return found
    return None
