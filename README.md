# Editor de capturas

Editor simple tipo Paint para anotar capturas de pantalla en Ubuntu (GTK4 + Cairo).
La captura la sigue haciendo GNOME; esto es para editarla después.

## Requisitos

Python 3 con PyGObject, GTK 4 y libadwaita (`gir1.2-adw-1`), Pillow y pycairo.
En Ubuntu: `sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 python3-pil python3-gi-cairo`.

## Uso

    python3 -m capturapantalla                 # abre la última captura de ~/Imágenes/Capturas de pantalla
    python3 -m capturapantalla ruta/imagen.png # abre un archivo

Interfaz: cabecera con deshacer/rehacer, nombre del archivo, zoom, abrir, copiar y guardar
(el menú ☰ tiene "Tamaño de la imagen…"); paleta vertical de herramientas a la izquierda;
barra de opciones bajo el lienzo que muestra solo lo que usa la herramienta activa
(color, grosor o tamaño de fuente); panel de capas a la derecha. Sigue el tema claro/oscuro del sistema.

Herramientas: seleccionar/mover/redimensionar (manija inferior derecha), texto,
resaltador, lápiz, flecha, rectángulo y recorte. Cada objeto es una capa editable
(mostrar/ocultar, subir/bajar, borrar). Ctrl+rueda = zoom.

Atajos: Ctrl+Z deshacer · Ctrl+Mayús+Z rehacer · Ctrl+S guardar como PNG ·
Ctrl+C copiar al portapapeles · Ctrl+O abrir · Supr borrar la capa seleccionada ·
Ctrl+Enter confirma el cuadro de texto.

Guardar nunca pisa el original: propone `nombre-editada.png`.

## Instalar el lanzador

    ./install.sh

Aparece como "Editor de capturas" en el menú de aplicaciones y en "Abrir con…" de las imágenes.

## Atajo de teclado para abrir la última captura

Ajustes → Teclado → Atajos personalizados → Añadir:

- Nombre: Editor de capturas
- Comando: `sh -c 'cd /ruta/a/capturapantalla && python3 -m capturapantalla'`
- Atajo: el que prefieras (p. ej. Ctrl+Mayús+E)

## Pruebas

    python3 -m unittest discover -s tests -t .

## Nota

Si lanzas la app desde una terminal de VS Code (snap) y GTK falla con
"Settings schema … antialiasing", ejecútala antes con `unset GSETTINGS_SCHEMA_DIR`.
