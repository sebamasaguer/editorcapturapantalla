# Rediseño de la interfaz Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar la barra amontonada por una cabecera libadwaita, una paleta vertical de herramientas y una barra de opciones contextual, con aspecto moderno claro/oscuro.

**Architecture:** La ventana pasa a `Adw.ApplicationWindow` con `Adw.ToolbarView` (HeaderBar arriba, contenido: paleta | lienzo + barra de opciones | capas). La decisión de qué opciones muestra cada herramienta vive en un módulo puro (`options.py`) con pruebas unitarias. El resto es GTK y se verifica a mano.

**Tech Stack:** Python 3, GTK4 (PyGObject), libadwaita 1.5 (`gir1.2-adw-1`, ya instalada), Cairo, unittest.

**Spec:** `docs/superpowers/specs/2026-11-30-rediseno-interfaz-design.md`

## Global Constraints

- No se modifican `model.py`, `history.py`, `render.py`, `tools.py`, `files.py`. En `canvas.py` solo se agrega el hook `on_zoom` (Task 2).
- Se conservan los atajos: Ctrl+Z, Ctrl+Mayús+Z, Ctrl+Y, Ctrl+S, Ctrl+O, Ctrl+C, Supr, Esc, Ctrl+rueda (zoom).
- Se conservan el diálogo de texto (`_ask_text`), el de tamaño (`resize_dialog`) y el flujo abrir/guardar sin cambios de comportamiento.
- `application_id` sigue siendo `ar.capturapantalla.Editor` (el `.desktop` depende de él).
- Textos de la interfaz en español con tildes.
- Las 49 pruebas existentes deben seguir pasando: `python3 -m unittest discover -s tests -t .`
- GTK no arranca dentro del sandbox de este entorno (falta el esquema gsettings `org.gnome.settings-daemon.plugins.xsettings`/`antialiasing`). Todo comando que abra la app se ejecuta con el sandbox desactivado.

## Review Focus

1. Ventana en blanco (sin imagen, `image=None`): la cabecera, la paleta y las capas deben funcionar y el título debe decir "Sin título".
2. Cambiar de herramienta (incluido desde el panel de capas, que fuerza "Seleccionar"): la barra de opciones debe mostrar solo las opciones de la herramienta activa, nunca quedar vacía con un hueco.
3. Zoom con Ctrl+rueda: la etiqueta de porcentaje de la cabecera debe actualizarse (el lienzo cambia el zoom sin pasar por los botones).
4. Foco dentro del control de grosor o de fuente: Ctrl+Z, Supr y Esc no deben quedar capturados de forma que dejen de funcionar los atajos globales de la ventana.
5. Nombre de archivo muy largo: el título de la cabecera se recorta con elipsis y no ensancha la ventana.

---

### Task 1: Módulo de opciones por herramienta y tema CSS

**Files:**
- Create: `capturapantalla/options.py`
- Create: `capturapantalla/style.css`
- Create: `tests/test_options.py`

**Interfaces:**
- Produces: `TOOL_NAMES: tuple[str, ...]`, `TOOL_ICONS: dict[str, tuple[str, ...]]` (candidatos de icono por herramienta, en orden de preferencia), `TOOL_LABELS: dict[str, str]` (nombre en español, usado como tooltip), `visible_options(tool: str) -> frozenset[str]` (subconjunto de `{"color", "width", "font"}`).

- [ ] **Step 1: Escribir las pruebas** en `tests/test_options.py`:
  - `test_select_and_crop_have_no_options`: `visible_options("select") == frozenset()` y lo mismo para `"crop"`.
  - `test_text_has_color_and_font`: `visible_options("text") == {"color", "font"}`.
  - `test_drawing_tools_have_color_and_width`: para `highlight`, `pen`, `arrow`, `rect` el resultado es `{"color", "width"}`.
  - `test_every_tool_has_icon_and_label`: para cada nombre de `TOOL_NAMES`, `TOOL_ICONS[name]` no está vacío y `TOOL_LABELS[name]` es un texto no vacío; `TOOL_NAMES == ("select", "text", "highlight", "pen", "arrow", "rect", "crop")`.
  - `test_unknown_tool_has_no_options`: `visible_options("zzz") == frozenset()`.
- [ ] **Step 2: Ejecutar y ver que falla** — `python3 -m unittest tests.test_options -v` → `ModuleNotFoundError`/ImportError.
- [ ] **Step 3: Implementar `options.py`** con las constantes y `visible_options` según las pruebas. Etiquetas: Seleccionar, Texto, Resaltar, Lápiz, Flecha, Rectángulo, Recortar. Candidatos de icono: nombres simbólicos de Adwaita (por ejemplo `edit-select-all-symbolic`, `format-text-bold-symbolic`, `marker-symbolic`, `document-edit-symbolic`, `go-up-symbolic`/similar, `view-fullscreen-symbolic`, `edit-cut-symbolic`), con al menos dos candidatos por herramienta cuando el primero pueda faltar. La resolución contra el tema real se hace en Task 2.
- [ ] **Step 4: Escribir `style.css`** con clases: `.tool-palette` (padding y espaciado entre botones, botones cuadrados de 40 px, radio redondeado), `.options-bar` (padding, borde superior sutil), `.layers-panel` (borde izquierdo sutil), `.canvas-area` (fondo neutro que funcione en claro y oscuro, usando colores del tema como `@view_bg_color`/`@window_bg_color`), `.layer-row` (padding). Sin colores fijos que rompan el modo oscuro.
- [ ] **Step 5: Ejecutar las pruebas** — `python3 -m unittest discover -s tests -t .` → `OK` (49 + las nuevas).
- [ ] **Step 6: Commit**

```bash
git add capturapantalla/options.py capturapantalla/style.css tests/test_options.py
git commit -m "feat: opciones por herramienta y CSS del rediseño"
```

---

### Task 2: Aplicación y ventana libadwaita (cabecera, paleta, barra de opciones)

**Files:**
- Modify: `capturapantalla/app.py` (clase base y carga de CSS)
- Modify: `capturapantalla/canvas.py:40-44` (solo agregar el hook `on_zoom`)
- Modify: `capturapantalla/window.py` (`__init__`, `_build_toolbar`, `_set_tool`, `_refresh`; se elimina `_btn`, el `Gtk.Box` de la barra única y los `Gtk.Label` "Color/Grosor/Fuente")
- Modify: `capturapantalla/window.py` (`resize_dialog` se invoca desde el menú, sin cambiar el diálogo)

**Interfaces:**
- Consumes: de Task 1, `TOOL_NAMES`, `TOOL_ICONS`, `TOOL_LABELS`, `visible_options`; `style.css`.
- Produces: `Canvas.on_zoom: Callable[[float], None] | None` (se llama con el nuevo zoom al final de `set_zoom`); `EditorWindow` hereda de `Adw.ApplicationWindow`; atributos que otras partes usan y se conservan: `self._tool_buttons`, `self.undo_btn`, `self.redo_btn`, `self.color_btn`, `self.width_spin`/`self.font_spin` (pueden pasar a ser controles distintos, pero siguen escribiendo en `self.style.width` y `self.style.font_size`).

- [ ] **Step 1: `app.py`** — `EditorApp` hereda de `Adw.Application` (mismo `application_id` y flags). En `do_startup`, llamar a `Adw.Application.do_startup` y cargar `style.css` con un `Gtk.CssProvider` sobre el display por defecto (`Gtk.StyleContext.add_provider_for_display`, prioridad `Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION`), con la ruta resuelta relativa al paquete. Necesita `gi.require_version("Adw", "1")`.
- [ ] **Step 2: `canvas.py`** — agregar `self.on_zoom = None` en `__init__` y que `set_zoom` lo invoque con `self.zoom` tras fijar el valor. Nada más cambia en el lienzo.
- [ ] **Step 3: Ventana** — `EditorWindow(Adw.ApplicationWindow)` con `Adw.ToolbarView`: `add_top_bar(Adw.HeaderBar)` y `set_content(...)`. Se usa `set_content`, no `set_child`.
  - HeaderBar: `pack_start` deshacer y rehacer (botones con icono `edit-undo-symbolic`/`edit-redo-symbolic` y tooltips con atajo); `set_title_widget` con una etiqueta del nombre del archivo (`_title()` sin el sufijo, `ellipsize` al final, `max_width_chars` acotado); `pack_end` en este orden de derecha a izquierda: menú ⋮ (`Gtk.MenuButton` con un `Gio.Menu` o popover con "Tamaño de la imagen…" que llama a `resize_dialog`), Guardar (icono `document-save-symbolic`, estilo `suggested-action`), Copiar, Abrir, y un grupo de zoom lineal (−, botón de porcentaje que restablece a 100 %, +).
  - Paleta: `Gtk.Box` vertical de clase `tool-palette` con un `Gtk.ToggleButton` por herramienta de `TOOL_NAMES`, en grupo exclusivo, con el icono resuelto (primer candidato que cumpla `Gtk.IconTheme.get_for_display(display).has_icon`, y si ninguno existe, la etiqueta de texto como contenido del botón) y `set_tooltip_text(TOOL_LABELS[name])`. Se mantiene `self._tool_buttons` y `_on_tool_toggled`.
  - Barra de opciones: `Gtk.Box` horizontal de clase `options-bar` bajo el lienzo, con grupos separados para color (`Gtk.ColorDialogButton`), grosor (`Gtk.Scale` horizontal 1–60 con valor visible, escribe en `style.width`) y fuente (`Gtk.SpinButton` 8–200, escribe en `style.font_size`). `_set_tool` llama a una función que muestra/oculta cada grupo según `visible_options(name)` y oculta toda la barra si el conjunto está vacío.
  - Zoom: `self.canvas.on_zoom` actualiza el texto del botón de porcentaje (por ejemplo `"85 %"`); se invoca una vez al construir para fijar el valor inicial.
  - Área central: `Gtk.ScrolledWindow` con el lienzo con la clase `canvas-area`; el panel de capas queda a la derecha (se rehace en Task 3).
  - Los atajos de `_on_key` y el título (`set_title(self._title())`) no cambian de comportamiento; al cargar otro archivo (`load_path`) también se actualiza la etiqueta de la cabecera.
- [ ] **Step 4: Verificación** — pruebas: `python3 -m unittest discover -s tests -t .` → `OK`. Luego, con el sandbox desactivado, `python3 -m capturapantalla ruta/imagen.png` abre sin errores en la consola y se comprueba a mano: la cabecera muestra los controles, cada herramienta cambia la barra de opciones (texto: color y fuente; lápiz: color y grosor; seleccionar y recortar: sin barra), Ctrl+rueda actualiza el porcentaje, y deshacer/rehacer se activan y desactivan.
- [ ] **Step 5: Commit**

```bash
git add capturapantalla/app.py capturapantalla/canvas.py capturapantalla/window.py
git commit -m "feat: cabecera libadwaita, paleta lateral y barra de opciones"
```

---

### Task 3: Panel de capas renovado

**Files:**
- Modify: `capturapantalla/window.py` (`_build_layers` y la parte de filas de `_refresh`)

**Interfaces:**
- Consumes: clases CSS de Task 1 (`layers-panel`, `layer-row`); `SetVisible`, `ReorderLayer`, `RemoveObj` ya importados.
- Produces: sin cambios de firma; `_refresh()` sigue reconstruyendo las filas con `row.idx = i`.

- [ ] **Step 1:** `_build_layers` devuelve un panel de clase `layers-panel` con un título "Capas" (estilo `heading`) y un `Gtk.ListBox` con la clase de Adwaita `navigation-sidebar`. Cuando no hay capas, se muestra un texto vacío tipo "Sin capas todavía" (por ejemplo con `set_placeholder`).
- [ ] **Step 2:** En `_refresh`, cada fila usa clase `layer-row`: el ojo pasa de `Gtk.CheckButton` a un `Gtk.ToggleButton` plano con icono `view-reveal-symbolic`/`view-conceal-symbolic` (o conserva el `CheckButton` si los iconos faltan), el nombre con elipsis, y los botones planos de subir, bajar y borrar con iconos (`go-up-symbolic`, `go-down-symbolic`, `user-trash-symbolic`) en lugar de ▲ ▼ ✕, cada uno con tooltip en español (Subir, Bajar, Eliminar). La lógica de `_exec`, `_reorder`, `_remove` y la selección de filas no cambia.
- [ ] **Step 3: Verificación** — pruebas existentes → `OK`. A mano (sandbox desactivado): añadir texto, flecha y rectángulo; ocultar y mostrar una capa; subirla, bajarla y borrarla; seleccionar una fila cambia a "Seleccionar" y la capa queda marcada en el lienzo; con 0 capas aparece el texto vacío.
- [ ] **Step 4: Commit**

```bash
git add capturapantalla/window.py
git commit -m "feat: panel de capas con iconos y estilo de barra lateral"
```

---

### Task 4: Revisión visual, README y cierre

**Files:**
- Modify: `README.md` (sección de herramientas/uso si cambió algo visible)

- [ ] **Step 1:** Con el sandbox desactivado, abrir una captura real y una ventana en blanco; revisar en tema claro y oscuro (`gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'` y `'default'`, restaurando el valor original al terminar) con una captura de pantalla de cada caso. Comprobar el Review Focus 1–5 y que no queden restos de `Gtk.Label("Color")`, `_btn` ni la barra única.
- [ ] **Step 2:** Actualizar el README: describir la cabecera, la paleta y la barra de opciones contextual, y que "Tamaño de la imagen…" está en el menú ⋮. Los atajos no cambian.
- [ ] **Step 3: Verificación final** — `python3 -m unittest discover -s tests -t .` → `OK`; `./install.sh` sigue funcionando y la app abre desde el lanzador.
- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: README del nuevo diseño"
```
