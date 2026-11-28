# Editor de capturas Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Editor tipo Paint en GTK4 para anotar capturas de pantalla: texto, resaltador, lápiz, flecha, rectángulo, recorte, redimensionado y capas.

**Architecture:** Un modelo puro (sin GTK) con la imagen base y una lista ordenada de objetos; un historial de comandos para deshacer/rehacer; un renderizador Cairo que dibuja el modelo (usado tanto por el lienzo como por la exportación a PNG); y una capa GTK4 fina (lienzo, herramientas, ventana, panel de capas). La lógica se prueba sin ventana.

**Tech Stack:** Python 3.12, PyGObject (GTK 4.0), pycairo, Pillow, `unittest` (sin dependencias nuevas).

**Spec:** `docs/superpowers/specs/2026-11-27-editor-capturas-design.md`

## Global Constraints

- Ubuntu 24.04, Wayland, Python 3.12 con GTK4 (`gi`) y Pillow ya instalados; no instalar PyQt ni Tkinter ni paquetes pip nuevos.
- Guardar nunca sobrescribe el original: "Guardar como…" propone un nombre nuevo junto al original.
- Exportar aplana las capas a PNG.
- Capturas por defecto en `~/Imágenes/Capturas de pantalla`.
- Interfaz y textos de usuario en español.
- No se instala atajo global; el README explica cómo asignarlo en Ajustes de GNOME.

## Review Focus

- Abrir un archivo inexistente o que no es imagen: mensaje de error en un diálogo, sin cerrarse.
- Recorte con selección vacía, de ancho/alto cero o fuera de la imagen: se ignora o se limita a los bordes.
- Texto vacío o con saltos de línea y caracteres no ASCII (ñ, tildes, emoji): se dibuja sin romper.
- Deshacer/rehacer con pila vacía: no hace nada ni falla.
- Carpeta de capturas vacía o inexistente al pedir "última captura": avisa, no falla.
- Imágenes muy grandes (p. ej. 7680x4320): el lienzo escala con zoom y sigue respondiendo.

---

### Task 1: Modelo de documento y objetos

**Files:**
- Create: `capturapantalla/__init__.py`, `capturapantalla/model.py`, `tests/__init__.py`, `tests/test_model.py`

**Interfaces:**
- Produces: `@dataclass class Obj` con `kind: str` (`"text"|"pen"|"highlight"|"arrow"|"rect"`), `points: list[tuple[float,float]]`, `color: tuple[float,float,float,float]`, `width: float`, `text: str`, `font_size: float`, `visible: bool`, `name: str`; método `bounds() -> tuple[float,float,float,float]`.
- Produces: `class Document` con `base: PIL.Image.Image`, `objects: list[Obj]`, `add(obj) -> int`, `remove(index) -> Obj`, `move_layer(index, new_index)`, `translate(index, dx, dy)`, `resize_obj(index, sx, sy)` (escala sus puntos respecto a su esquina superior izquierda), `hit_test(x, y) -> int | None` (objeto visible más alto cuyo `bounds()` contiene el punto).

- [ ] **Step 1: Escribir tests** en `tests/test_model.py`: `test_add_returns_index`, `test_hit_test_returns_topmost_visible` (dos rects superpuestos; el oculto se ignora), `test_translate_moves_points`, `test_resize_obj_scales_from_top_left`, `test_move_layer_reorders`, `test_hit_test_miss_returns_none`.
- [ ] **Step 2: Ejecutar** `python3 -m unittest tests.test_model -v`; esperado: FAIL (ImportError).
- [ ] **Step 3: Implementar** `model.py` según Interfaces. `bounds()` de `text` usa `points[0]` + tamaño estimado `font_size * len(líneas más larga) * 0.6` por `font_size * nº de líneas`.
- [ ] **Step 4: Ejecutar** el mismo comando; esperado: PASS.
- [ ] **Step 5: Commit** (`git init` antes si el directorio aún no es repo): `git add . && git commit -m "feat: modelo de documento y objetos"`.

### Task 2: Historial deshacer/rehacer

**Files:**
- Create: `capturapantalla/history.py`, `tests/test_history.py`

**Interfaces:**
- Consumes: `Document`, `Obj` de Task 1.
- Produces: `class History(doc: Document)` con `execute(cmd)`, `undo() -> bool`, `redo() -> bool`, `can_undo`, `can_redo`; comandos `AddObj(obj)`, `RemoveObj(index)`, `MoveObj(index, dx, dy)`, `ResizeObj(index, sx, sy)`, `SetVisible(index, visible)`, `ReorderLayer(index, new_index)`, `CropImage(box)`, `ResizeImage(width, height)`. Cada comando tiene `apply(doc)` y `revert(doc)`. `CropImage` limita `box=(l,t,r,b)` a los bordes de la imagen, desplaza los objetos por `(-l,-t)` y ignora cajas de área cero (no entra en el historial). `ResizeImage` escala imagen base y objetos (puntos, `width`, `font_size`).

- [ ] **Step 1: Escribir tests**: `test_undo_redo_add`, `test_undo_on_empty_returns_false`, `test_new_execute_clears_redo`, `test_crop_shifts_objects_and_undo_restores_base`, `test_crop_zero_area_is_ignored`, `test_crop_clamps_to_image`, `test_resize_image_scales_objects`.
- [ ] **Step 2: Ejecutar** `python3 -m unittest tests.test_history -v`; esperado: FAIL.
- [ ] **Step 3: Implementar** `history.py`. `CropImage` y `ResizeImage` guardan la imagen base y los objetos previos para revertir.
- [ ] **Step 4: Ejecutar**; esperado: PASS.
- [ ] **Step 5: Commit** `feat: historial y comandos`.

### Task 3: Renderizador Cairo y exportación PNG

**Files:**
- Create: `capturapantalla/render.py`, `tests/test_render.py`

**Interfaces:**
- Consumes: `Document`, `Obj`.
- Produces: `render(doc, ctx: cairo.Context, skip_hidden=True)` dibuja base y objetos en orden; `export_png(doc, path: str)` crea una `cairo.ImageSurface` del tamaño de la base, llama a `render` y guarda. Resaltador: color con alfa y `width` grande, `cairo.OPERATOR_MULTIPLY`. Flecha: línea más cabeza triangular al final. Texto: Pango o `ctx.show_text` multilínea, fuente `Sans`, soporta Unicode.

- [ ] **Step 1: Escribir tests**: `test_export_png_size_matches_base`, `test_export_draws_rect_pixels` (rect rojo relleno en una base blanca, el píxel interior es rojo), `test_hidden_object_not_drawn`, `test_text_with_unicode_and_newlines_does_not_raise` (`"ñandú ✓\nlínea 2"`), `test_empty_text_does_not_raise`.
- [ ] **Step 2: Ejecutar** `python3 -m unittest tests.test_render -v`; esperado: FAIL.
- [ ] **Step 3: Implementar** `render.py`; convertir `PIL.Image` a `cairo.ImageSurface` vía `RGBA` → `ARGB32` (BGRA en memoria).
- [ ] **Step 4: Ejecutar**; esperado: PASS.
- [ ] **Step 5: Commit** `feat: render y exportación PNG`.

### Task 4: Archivos y utilidades

**Files:**
- Create: `capturapantalla/files.py`, `tests/test_files.py`

**Interfaces:**
- Produces: `load_image(path: str) -> PIL.Image.Image` (convierte a RGBA; lanza `ValueError` con mensaje en español si no existe o no es imagen), `suggest_save_path(original: str) -> str` (`foto.png` → `foto-editada.png`; si existe, `foto-editada-2.png`, etc.), `latest_capture(folder: str | None = None) -> str | None` (imagen más reciente de la carpeta por defecto; `None` si no existe o está vacía).

- [ ] **Step 1: Escribir tests** con directorios temporales: `test_load_missing_raises_valueerror`, `test_load_non_image_raises_valueerror`, `test_suggest_never_returns_existing_path`, `test_latest_capture_picks_newest`, `test_latest_capture_empty_or_missing_dir_returns_none`.
- [ ] **Step 2: Ejecutar** `python3 -m unittest tests.test_files -v`; esperado: FAIL.
- [ ] **Step 3: Implementar** `files.py`.
- [ ] **Step 4: Ejecutar**; esperado: PASS.
- [ ] **Step 5: Commit** `feat: carga y rutas de archivos`.

### Task 5: Lienzo GTK y herramientas

**Files:**
- Create: `capturapantalla/canvas.py`, `capturapantalla/tools.py`, `tests/test_tools.py`

**Interfaces:**
- Consumes: `Document`, `History` y comandos, `render`.
- Produces: `class Tool` con `press(x, y)`, `drag(x, y)`, `release(x, y)` en coordenadas de imagen; implementaciones `SelectTool`, `PenTool`, `HighlightTool`, `ArrowTool`, `RectTool`, `TextTool` (recibe el texto mediante un callback `ask_text() -> str | None`), `CropTool` (devuelve un `box` al soltar y lo ejecuta como `CropImage`). Todas operan mediante `History.execute`. `class Canvas(Gtk.DrawingArea)` con `zoom: float`, `set_tool(tool)`, `fit()`, conversión pantalla↔imagen, dibujo con `render`, vista previa del objeto en curso y, para el objeto seleccionado, caja con manijas de redimensionado en las esquinas; gestos de arrastre y rueda para zoom; el desplazamiento lo da un `Gtk.ScrolledWindow`.
- Las herramientas se prueban sin GTK usando un `Document` y una `History` reales.

- [ ] **Step 1: Escribir tests** en `tests/test_tools.py`: `test_pen_creates_object_with_points`, `test_rect_tool_normalizes_negative_drag`, `test_select_tool_moves_object_and_undo`, `test_select_tool_resizes_with_handle`, `test_text_tool_cancel_creates_nothing`, `test_text_tool_empty_string_creates_nothing`, `test_crop_tool_empty_selection_ignored`.
- [ ] **Step 2: Ejecutar** `python3 -m unittest tests.test_tools -v`; esperado: FAIL.
- [ ] **Step 3: Implementar** `tools.py` (sin importar Gtk) y luego `canvas.py` (Gtk4 + `GestureDrag`, `EventControllerScroll`). Un archivo con lógica de herramientas, otro con la vista.
- [ ] **Step 4: Ejecutar** `python3 -m unittest tests.test_tools -v`; esperado: PASS. Verificación manual del lienzo en Task 6.
- [ ] **Step 5: Commit** `feat: herramientas y lienzo`.

### Task 6: Ventana principal, capas y archivo

**Files:**
- Create: `capturapantalla/window.py`, `capturapantalla/app.py`, `capturapantalla/__main__.py`

**Interfaces:**
- Consumes: todo lo anterior.
- Produces: `class EditorWindow(Gtk.ApplicationWindow)` con barra de herramientas (seleccionar, texto, resaltador, lápiz, flecha, rectángulo, recortar), selector de color (`Gtk.ColorDialogButton`), grosor, tamaño de fuente, panel de capas (lista con ojo de visibilidad, subir/bajar, borrar), botones deshacer/rehacer, redimensionar imagen (diálogo ancho/alto con proporción), guardar como PNG (`Ctrl+S`), copiar al portapapeles (`Ctrl+C`, `Gdk.Texture`), abrir (`Ctrl+O`), atajos `Ctrl+Z`/`Ctrl+Shift+Z`, `Supr`. `python3 -m capturapantalla [ruta]` abre la ruta dada; sin argumento abre `latest_capture()`; si no hay ninguna, muestra un diálogo y abre el selector de archivos. Los errores de `load_image` se muestran en un `Gtk.AlertDialog`.

- [ ] **Step 1: Implementar** `window.py`, `app.py` (`Gtk.Application` con `application_id="ar.capturapantalla.Editor"` y `Gio.ApplicationFlags.HANDLES_OPEN`), `__main__.py`.
- [ ] **Step 2: Verificación manual** (ejecutar `python3 -m capturapantalla "$HOME/Imágenes/modernizacion.png"`; con pantalla de escritorio disponible): dibujar con cada herramienta, escribir `ñandú` con tilde, resaltar, mover y redimensionar un objeto con las manijas, ocultar/reordenar/borrar capas, recortar, redimensionar la imagen, deshacer/rehacer todo, guardar (se crea `modernizacion-editada.png` y el original queda intacto), copiar y pegar en otra app. Probar también `python3 -m capturapantalla /no/existe.png` (diálogo de error) y un archivo de texto.
- [ ] **Step 3: Verificación de arranque sin pantalla**: `python3 -c "import capturapantalla.window"` termina sin error.
- [ ] **Step 4: Commit** `feat: ventana principal, capas y archivo`.

### Task 7: Lanzador y README

**Files:**
- Create: `capturapantalla.desktop`, `install.sh`, `README.md`

**Interfaces:**
- Produces: `capturapantalla.desktop` con `Exec=python3 -m capturapantalla %f`, `MimeType=image/png;image/jpeg;`, `Categories=Graphics;`; `install.sh` copia el `.desktop` a `~/.local/share/applications/` (con `Exec` y `Path` absolutos a este proyecto) y ejecuta `update-desktop-database`; `README.md` explica uso, instalación y cómo asignar un atajo en Ajustes → Teclado → Atajos personalizados con el comando `python3 -m capturapantalla` (abre la última captura).

- [ ] **Step 1: Crear** los tres archivos.
- [ ] **Step 2: Verificar** `desktop-file-validate capturapantalla.desktop` (si existe) y, tras `./install.sh`, que "Editor de capturas" aparece en el menú de aplicaciones y en "Abrir con…" de un PNG.
- [ ] **Step 3: Commit** `feat: lanzador e instalación`.

---

## Self-Review

- **Cobertura del spec:** abrir por argumento/"Abrir con…"/última captura (T4, T6, T7); herramientas (T5); capas ordenar/ocultar/borrar (T1, T6); redimensionar imagen y objetos (T2, T5, T6); deshacer/rehacer (T2); PNG y portapapeles (T3, T6); lanzador y atajo (T7); no sobrescribir original (T4).
- **Consistencia de tipos:** `Obj`, `Document`, `History` y nombres de comandos coinciden entre tareas.
- **Review Focus:** cada línea tiene su test (T2 recorte, T3 texto, T4 archivos/última captura, T5 texto cancelado, T6 verificación manual de errores y zoom).
