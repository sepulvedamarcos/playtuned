# 🎧 PlayTuned

[English](./README.md)

Un reproductor de música local para tus propios archivos, hecho con Python y Flet.

*Sin cuentas. Sin nube. Solo tu biblioteca.*

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Made with Flet](https://img.shields.io/badge/Made%20with-Flet-blue.svg)](https://flet.dev)
[![Made with Python](https://img.shields.io/badge/Made%20with-Python-yellow.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-orange.svg)](https://github.com/sepulvedamarcos/playtuned)

> **Estado: alfa temprana.** El pipeline de indexación está conectado a la interfaz: descubrimiento de archivos, lectura de etiquetas con mutagen, repositorio SQLite, reconciliación incremental y render progresivo a medida que se indexan los archivos. El shell de la aplicación, la navegación, el tema, la detección de rutas del sistema operativo, la configuración TOML y el panel de configuración interno también funcionan. Faltan el motor de audio y la interfaz de listas de reproducción.

## ¿Por qué PlayTuned?

Si tu música vive en carpetas, la mayoría de los reproductores modernos no encaja. Están construidos alrededor de catálogos de streaming, cuentas y recomendaciones. Los archivos locales quedan en segundo plano.

PlayTuned parte del lado opuesto: una carpeta de archivos que ya tienes. Está diseñado para indexar esa carpeta una vez, mantener el índice sincronizado con escaneos incrementales pequeños y abrir al instante en el siguiente arranque.

También corrige un problema aburrido pero común: asumir que la carpeta de música se llama `Music`. En un escritorio Linux en español es `Música`, y la aplicación debería saberlo.

PlayTuned es una reescritura de un reproductor anterior que el autor hizo en Gambas3, reconstruido con una base de código más fácil de probar y extender.

## Qué lo hace diferente

- **Detección de la carpeta de música según el sistema operativo.** En Linux lee `XDG_MUSIC_DIR` desde `user-dirs.dirs`, así que carpetas localizadas como `~/Música` se resuelven correctamente. En Windows usa `%USERPROFILE%\Music`.
- **Un dominio sin imports de framework.** Los modelos y los puertos son Python puro. Flet, SQLite y mutagen viven solo en las capas externas.
- **Una regla de dependencia ejecutable.** `tests/test_architecture.py` y las reglas `banned-api` de ruff hacen fallar el chequeo de lint si el dominio empieza a importar la interfaz o la base de datos.
- **Diseñado para indexar en segundo plano.** El pipeline emite eventos de escaneo (`ScanStarted`, `ArtistIndexed`, `TrackIndexed`, `AlbumIndexed`, `ScanProgress`, `ScanFinished`). La interfaz los consume y dibuja artistas, álbumes y pistas a medida que aparecen.
- **Reconciliación incremental.** El escáner compara `mtime` y tamaño de archivo contra la base, agrega archivos nuevos y elimina entradas que ya no existen. El paso de descubrimiento está diseñado para 18.000 archivos en menos de un segundo.
- **Simple a propósito.** Una barra de reproducción fija, cuatro pestañas, un archivo TOML, sin plugins, sin telemetría y sin llamadas de red.

## ¿Por qué elegir PlayTuned en lugar de otros reproductores?

### Dónde fallan otros reproductores

- Las aplicaciones centradas en streaming tratan la carpeta local como una función secundaria.
- Los reproductores livianos son rápidos, pero suelen ser débiles con etiquetas, bibliotecas grandes o carátulas.
- Los reproductores con plugins son potentes, pero arrancan lento y son difíciles de razonar.
- Muchos asumen `~/Music` y fallan en escritorios cuyo idioma no es el inglés.

### El enfoque de PlayTuned

- La carpeta local es el producto, no un paso de importación.
- SQLite es el índice: una sola instantánea del repositorio alimenta todas las pestañas, sin una consulta por tarjeta.
- La base de código se mantiene pequeña y legible, con límites explícitos.
- El alcance es honesto: primero explorar e indexar, después reproducción y listas.

## Puntos destacados de la arquitectura

```text
src/main.py                  punto de entrada, sin lógica
src/playtuned/domain/        modelos inmutables, puertos, eventos de dominio
src/playtuned/application/   casos de uso: descubrimiento y orquestación del escaneo
src/playtuned/bootstrap/     detección de SO, rutas por usuario, configuración TOML
src/playtuned/adapters/      SQLite, metadatos con mutagen, caché de portadas, datos de prueba
src/playtuned/ui/            shell de Flet, vistas, widgets, composition root
tests/                       suite de pytest
```

- **Puertos y adaptadores.** `LibraryQueryPort`, `LibraryWritePort`, `MetadataPort` y `CoverStorePort` son los contratos. SQLite, mutagen y la caché de archivos los implementan sin que la interfaz ni los casos de uso lo sepan.
- **Casos de uso fuera de la interfaz.** `application/scan_library.py` orquesta descubrimiento, lectura de etiquetas, upserts y limpieza sin importar Flet ni SQLite.
- **Un único composition root.** `ui/app.py` conecta bootstrap, adaptadores y vistas. Cambiar el backend de la biblioteca es un cambio de un solo archivo.
- **Una instantánea por render.** `LibrarySnapshot` lleva álbumes, artistas, canciones y grupos por año juntos, así la interfaz no ejecuta N consultas al recorrer las pestañas.
- **Lecturas y escrituras concurrentes.** SQLite funciona en modo WAL con un timeout de espera, así el escáner puede escribir mientras la interfaz lee.
- **El trabajo bloqueante se mantiene fuera del event loop.** La interfaz ejecuta el trabajo de archivos con `asyncio.to_thread`; el escáner hace lo mismo.
- **Listas y grillas virtualizadas.** Flet construye solo los controles visibles, algo que importa cuando la biblioteca llega a cinco cifras.
- **Configuración que no puede dejar la aplicación inservible.** El TOML se parsea con `tomllib`; un archivo corrupto registra una advertencia y vuelve a los valores por defecto.
- **Rutas por sistema operativo con `platformdirs`.** Los directorios de datos, caché y configuración siguen la convención de cada plataforma en lugar de estar fijos en el código.

## Funcionalidades principales

### Disponibles hoy

- Ventana de escritorio nativa con una barra de reproducción fija (solo visual) y cuatro pestañas: Artistas, Álbumes, Canciones, Año.
- Tema oscuro Material 3 con colores de reserva estables para las carátulas y pantalla de arranque que muestra el sistema operativo, la raíz de música y la ruta de la base.
- Detección automática de la carpeta de música (`XDG_MUSIC_DIR` en Linux, `%USERPROFILE%\Music` en Windows) y directorios de datos, caché y configuración por usuario.
- Configuración TOML para carpetas de la biblioteca, comportamiento del reescaneo, volumen y modo/color base del tema; se crea en el primer arranque y se lee con valores por defecto seguros.
- **Indexador incremental.** Un recorrido que solo usa `stat` compara `mtime` y tamaño contra la base, lee etiquetas solo para archivos nuevos o modificados y elimina rutas que ya no existen. Medido en unos 0,8 s para 18.011 archivos en disco local.
- **Repositorio SQLite.** Modo WAL, claves foráneas, rutas únicas, artistas y álbumes deduplicados, y una instantánea por render.
- **Lector de etiquetas.** Mutagen cubre MP3, FLAC, OGG/Opus, M4A/AAC, WAV, WMA y AIFF; los archivos ilegibles se omiten en lugar de cortar el escaneo.
- **Caché de carátulas embebidas.** El primer archivo escaneado de cada álbum entrega su imagen embebida (ID3 `APIC`, imágenes de FLAC, `covr` de MP4, bloques de imagen de Ogg Vorbis), recortada a un JPEG de 300×300 en el directorio de caché del usuario. Las carátulas ya guardadas se reutilizan sin volver a abrir ni achicar la imagen, y los álbumes indexados antes de esta función se completan en el siguiente barrido.
- **Eventos de dominio.** `ScanStarted`, `ArtistIndexed`, `TrackIndexed`, `AlbumIndexed`, `ScanProgress` y `ScanFinished` describen la indexación sin depender de Flet.
- **Render progresivo.** Un hilo de fondo escanea y publica eventos en un buzón; la interfaz lo drena por lotes y redibuja las pestañas a medida que aparecen álbumes y pistas.
- **Panel de configuración interno.** Una capa lateral derecha con dos pestañas: tema (modo y color de acento) y carpetas de la biblioteca (agregar, elegir, quitar, reescanear). Los cambios se guardan en TOML.
- Suite de pruebas para bootstrap, SQLite, el escáner, descubrimiento, widgets, el panel de configuración y la regla de dependencia.

### En desarrollo

- Motor de audio con `flet_audio`: reproducir, pausar, buscar, volumen y cola.
- Ventana de listas de reproducción sobre la barra del reproductor.

### Planificadas

- Búsqueda de texto completo con SQLite FTS5.
- Interfaces CLI y TUI.
- Compilaciones empaquetadas para Linux y Windows.

## Casos de uso

- Personas con una colección local grande y sin interés en suscripciones.
- Máquinas sin conexión, servidores domésticos y equipos de escritorio de bajos recursos.
- Escritorios cuyo idioma no es el inglés, donde `~/Music` no es la carpeta real.
- Desarrolladores de Python y Flet que buscan una aplicación de escritorio pequeña y por capas para leer.

## Capturas de pantalla

*Placeholder: todavía no hay capturas en el repositorio. La compilación actual muestra un diseño oscuro con la barra de reproducción arriba y las pestañas de la biblioteca abajo. Ejecuta la aplicación localmente para verlo.*

## Instalación

### Requisitos

- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Escritorio Linux o Windows
- Una carpeta de música local (MP3, FLAC, OGG y otros formatos habituales)

```console
git clone https://github.com/sepulvedamarcos/playtuned.git
cd playtuned
uv sync
```

`uv sync` instala las dependencias de ejecución y de desarrollo en un `.venv` local.

## Ejecución

```console
uv run flet run -d -r
```

`-d` observa el directorio de la aplicación y `-r` observa los subdirectorios, así los cambios recargan la ventana en caliente. Para una ejecución única sin observador de archivos, usa `uv run flet run`.

### Pruebas

```console
uv run pytest
```

La suite incluye `tests/test_architecture.py`, que falla si el dominio importa Flet, SQLite, mutagen, `platformdirs` o `asyncio`.

## Contribución

1. Haz un fork del repositorio.
2. Crea una rama: `git checkout -b feature/my-change`.
3. Mantén el cambio acotado y ejecuta `uv run pytest` antes de confirmar.
4. Confirma con un mensaje claro.
5. Sube la rama.
6. Abre un Pull Request describiendo el problema y la solución.

Los informes de errores y las discusiones de diseño son bienvenidos. Si planeas cambiar la arquitectura, abre un issue primero para que el límite siga siendo intencional.

## Licencia

PlayTuned se distribuye bajo la GNU General Public License v3.0. Consulta el [texto de la GNU GPL v3.0](https://www.gnu.org/licenses/gpl-3.0) para ver los términos completos.

## Contacto

<p align="center">
  <a href="https://www.linkedin.com/in/sepulvedamarcos">
    <img src="https://img.shields.io/badge/LinkedIn-Marcos%20Sep%C3%BAlveda-blue?logo=linkedin&logoColor=white" />
  </a>
  <a href="mailto:sepulvedamarcos@gmail.com">
    <img src="https://img.shields.io/badge/Email-sepulvedamarcos%40gmail.com-red?logo=gmail&logoColor=white" />
  </a>
  <a href="https://ko-fi.com/sepulvedamarcos">
    <img src="https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-ff5e5b?logo=kofi&logoColor=white" />
  </a>
</p>

---

Si te gusta, considera darle una estrella al repositorio.
