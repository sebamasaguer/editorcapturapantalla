# Editor de capturas para Ubuntu — diseño

## Intención
La captura la sigue haciendo la herramienta de GNOME. Falta un editor simple, tipo Paint, para anotar esa imagen después: escribir texto, resaltar, redimensionar, trabajar con capas y recortar.

## Objetivos
- Abrir una imagen (argumento de línea de comandos, "Abrir con…", o la última captura de `~/Imágenes/Capturas de pantalla`).
- Herramientas: seleccionar/mover, texto, resaltador (semitransparente), lápiz, flecha, rectángulo, recorte.
- Capas: cada texto/trazo es un objeto editable en su propia capa; ordenar, mostrar/ocultar, borrar.
- Redimensionar: imagen completa y cada objeto (con manijas).
- Deshacer/rehacer, guardar como PNG, copiar al portapapeles.
- Lanzador en el menú de aplicaciones y entrada "Abrir con…" para imágenes.

## No objetivos
- Hacer la captura en sí (lo hace GNOME).
- Vigilante en segundo plano que abra el editor solo tras cada captura (posible segunda etapa).
- Filtros, pinceles avanzados, edición de píxeles tipo GIMP.

## Anti-objetivos
- Que exija instalar dependencias pesadas o que no se sienta nativo en GNOME.
- Que guardar sobrescriba el original sin que el usuario lo decida.

## Restricciones
Ubuntu 24.04, Wayland, Python 3.12 con GTK4 (`gi`) y Pillow ya instalados. Sin PyQt ni Tkinter.

## Enfoques considerados
- **A. GTK4 + Cairo en Python (elegido por el usuario):** nativo, sin instalar nada, se integra con GNOME; interfaz más verbosa.
- **B. Editor web en ventana propia:** más rápido de pulir, pero menos nativo y más pesado.
- **C. Usar Pinta/GIMP:** sin programar, pero no es una herramienta a medida.
- Cómo abrirlo: el usuario eligió apertura manual/atajo (opción 2) en lugar del vigilante.

## Diseño
- Modelo: imagen base + lista ordenada de objetos (texto, trazo, flecha, rectángulo), cada uno con posición, tamaño, color y visibilidad. El lienzo los dibuja con Cairo en orden.
- Pila de deshacer/rehacer basada en comandos sobre ese modelo (incluye recorte y cambio de tamaño de la imagen).
- Ventana: barra de herramientas arriba, lienzo al centro (zoom y desplazamiento), panel de capas a la derecha, selector de color y grosor.
- Guardado: "Guardar como…" propone un nombre nuevo junto al original; exportar aplana capas a PNG.
- Estructura: `capturapantalla/` (paquete) con modelo, herramientas, ventana y un `main`; `capturapantalla.desktop` y un script de instalación para el lanzador.

## Decisiones mías (a revisar)
- Lenguaje/toolkit: Python + GTK4 + Cairo.
- Deshacer sin límite práctico (en memoria).
- Atajo de teclado global no se instala solo; se explica cómo asignarlo en Ajustes de GNOME.

## Queda a criterio de quien construye
Atajos internos, iconos, paleta de colores por defecto, detalles de manijas y zoom.
