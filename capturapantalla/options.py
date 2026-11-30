"""Qué opciones y qué icono corresponden a cada herramienta (sin GTK)."""

TOOL_NAMES = ("select", "text", "highlight", "pen", "arrow", "rect", "crop")

TOOL_LABELS = {
    "select": "Seleccionar", "text": "Texto", "highlight": "Resaltar",
    "pen": "Lápiz", "arrow": "Flecha", "rect": "Rectángulo", "crop": "Recortar",
}

# Candidatos de icono simbólico por herramienta, en orden de preferencia.
TOOL_ICONS = {
    "select": ("tool-select-symbolic", "cursor-arrow-symbolic", "input-mouse-symbolic", "edit-select-all-symbolic"),
    "text": ("insert-text-symbolic", "format-text-bold-symbolic", "font-x-generic-symbolic"),
    "highlight": ("tool-highlight-symbolic", "marker-symbolic", "format-text-underline-symbolic", "edit-select-all-symbolic"),
    "pen": ("document-edit-symbolic", "applications-graphics-symbolic", "edit-symbolic"),
    "arrow": ("tool-arrow-symbolic", "go-next-symbolic", "pan-end-symbolic", "media-seek-forward-symbolic"),
    "rect": ("checkbox-symbolic", "view-fullscreen-symbolic", "window-new-symbolic"),
    "crop": ("image-crop-symbolic", "crop-symbolic", "edit-cut-symbolic", "view-restore-symbolic"),
}

_OPTIONS = {
    "text": frozenset({"color", "font"}),
    "highlight": frozenset({"color", "width"}),
    "pen": frozenset({"color", "width"}),
    "arrow": frozenset({"color", "width"}),
    "rect": frozenset({"color", "width"}),
}


def visible_options(tool):
    """Opciones de estilo ('color', 'width', 'font') que usa la herramienta."""
    return _OPTIONS.get(tool, frozenset())
