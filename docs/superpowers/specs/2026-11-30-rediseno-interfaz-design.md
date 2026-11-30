# Rediseño de la interfaz del editor

## Intención
La barra superior está amontonada (herramientas, color, grosor, fuente, deshacer, zoom y archivo en una sola fila de botones de texto) y el aspecto general es el de GTK pelado. Se quiere una interfaz ordenada y moderna, al estilo de una app nativa de GNOME.

## Objetivos
- Separar por función: archivo/deshacer/zoom arriba, herramientas a un lado, opciones según la herramienta activa.
- Iconos en lugar de texto en las herramientas; aspecto libadwaita con modo oscuro automático.
- Panel de capas más limpio.

## No objetivos
- Ninguna herramienta ni función nueva.
- No se tocan `model.py`, `history.py`, `render.py`, `tools.py`, `files.py` ni la lógica del lienzo.
- Sin barra flotante sobre el lienzo.

## Anti-objetivos
- Perder un atajo o una función actual (Ctrl+Z/Mayús+Z/Y/S/O/C, Supr, Esc, Ctrl+rueda, "Tamaño imagen…").
- Que el rediseño rompa las pruebas existentes.

## Enfoques considerados
- **A. HeaderBar + paleta lateral + barra de opciones contextual (elegido).**
- B. Solo HeaderBar con iconos: más simple, pero la cabecera vuelve a quedar cargada.
- C. Barra flotante sobre el lienzo: muy moderna, pero frágil y costosa en GTK4.

## Diseño
- `Adw.Application` y `Adw.ApplicationWindow` (libadwaita 1.5, ya instalada), con `Adw.HeaderBar`.
- **HeaderBar:** izquierda, deshacer y rehacer. Centro, el nombre del archivo. Derecha, zoom (−, porcentaje, +), abrir, copiar, guardar y un menú (⋮) con "Tamaño de la imagen…".
- **Paleta vertical** a la izquierda: botones de icono con grupo exclusivo y tooltip con el nombre. Iconos simbólicos del tema; si alguno no existe se usa uno de reemplazo.
- **Barra de opciones** bajo el lienzo, contextual: color (todas menos seleccionar y recortar), grosor (lápiz, resaltar, flecha, rectángulo), tamaño de fuente (texto). Con un control de grosor deslizante.
- **Panel de capas** a la derecha: filas con ojo, nombre y botones planos de icono (subir, bajar, borrar). Estilo "sidebar".
- **CSS propio** pequeño (`style.css`, cargado con `Gtk.CssProvider`) para espaciados y para el lienzo con fondo neutro.
- Se conserva el comportamiento actual: el diálogo de texto, el de tamaño, los atajos y el flujo de abrir/guardar siguen igual.

## Lo que queda al constructor
- Elegir los iconos concretos y los márgenes finos.
- Verificar visualmente (captura de la app) en tema claro y oscuro.
- Actualizar el README si cambia algo visible.
