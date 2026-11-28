"""Dibujo del documento con Cairo (lienzo y exportación comparten código)."""
import math

import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402


_cache = {"img": None, "surf": None}


def pil_to_surface(img) -> cairo.ImageSurface:
    """Convierte la imagen base; reutiliza la superficie mientras sea el mismo objeto."""
    if _cache["img"] is img:
        return _cache["surf"]
    surf = _convert(img)
    _cache["img"], _cache["surf"] = img, surf
    return surf


def _convert(img) -> cairo.ImageSurface:
    img = img.convert("RGBA")
    w, h = img.size
    r, g, b, a = img.split()
    # Cairo ARGB32 (little endian) = bytes B, G, R, A (premultiplicado)
    from PIL import Image, ImageChops

    def pm(c):
        return ImageChops.multiply(c, a)

    data = bytearray(Image.merge("RGBA", (pm(b), pm(g), pm(r), a)).tobytes())
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, w * 4)


def _stroke_style(ctx, o):
    ctx.set_source_rgba(*o.color)
    ctx.set_line_width(o.width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)


def _draw_obj(ctx, o):
    ctx.save()
    if o.kind == "text":
        ctx.set_source_rgba(*o.color)
        layout = PangoCairo.create_layout(ctx)
        layout.set_font_description(Pango.FontDescription(f"Sans {o.font_size * 0.75}"))
        layout.set_text(o.text, -1)
        ctx.move_to(*o.points[0])
        PangoCairo.show_layout(ctx, layout)
    elif o.kind in ("pen", "highlight"):
        if o.kind == "highlight":
            ctx.set_operator(cairo.OPERATOR_MULTIPLY)
        _stroke_style(ctx, o)
        if o.kind == "highlight":
            ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        pts = o.points
        if len(pts) == 1:
            ctx.arc(pts[0][0], pts[0][1], o.width / 2, 0, 2 * math.pi)
            ctx.fill()
        elif pts:
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.stroke()
    elif o.kind == "rect":
        _stroke_style(ctx, o)
        (x0, y0), (x1, y1) = o.points[0], o.points[-1]
        ctx.rectangle(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
        ctx.stroke()
    elif o.kind == "arrow":
        _stroke_style(ctx, o)
        (x0, y0), (x1, y1) = o.points[0], o.points[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        head = max(12.0, o.width * 4)
        ctx.move_to(x0, y0)
        ctx.line_to(x1 - math.cos(ang) * head * 0.5, y1 - math.sin(ang) * head * 0.5)
        ctx.stroke()
        ctx.move_to(x1, y1)
        for d in (math.pi - 0.45, math.pi + 0.45):
            ctx.line_to(x1 + math.cos(ang + d) * head, y1 + math.sin(ang + d) * head)
        ctx.close_path()
        ctx.fill()
    ctx.restore()


def render(doc, ctx, skip_hidden=True):
    ctx.set_source_surface(pil_to_surface(doc.base), 0, 0)
    ctx.paint()
    for o in doc.objects:
        if skip_hidden and not o.visible:
            continue
        _draw_obj(ctx, o)


def export_png(doc, path: str):
    w, h = doc.base.size
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    render(doc, cairo.Context(surf))
    surf.write_to_png(path)
