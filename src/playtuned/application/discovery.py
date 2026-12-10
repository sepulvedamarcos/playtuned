"""Descubrimiento de archivos de audio en disco.

Barato por diseño: sólo `stat`, nunca abre ni lee el contenido. Eso es lo que
permite reconciliar 18.000 archivos en menos de un segundo.

Los archivos recién tocados no se descartan: se marcan como `is_hot`. El
escáner los saltea al leer tags, pero siguen contando para no borrar de la
base una pista que sólo está siendo reescrita.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

AUDIO_EXTENSIONS = frozenset(
    {".mp3", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".wav", ".wma", ".aiff"}
)

#: Un archivo tocado hace menos de esto puede estar a medio escribir.
HOT_FILE_SECONDS = 2.0


@dataclass(frozen=True, slots=True)
class DiscoveredFile:
    path: str
    mtime_ns: int
    size_bytes: int
    is_hot: bool = False


def discover_audio_files(
    root: Path,
    *,
    hot_seconds: float = HOT_FILE_SECONDS,
    extensions: frozenset[str] = AUDIO_EXTENSIONS,
    now: float | None = None,
) -> list[DiscoveredFile]:
    """Recorre la carpeta y devuelve los archivos de audio con su huella."""
    if not root.is_dir():
        return []

    reference_time = time.time() if now is None else now
    found: list[DiscoveredFile] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if not name.startswith("."))

        for name in filenames:
            if os.path.splitext(name)[1].lower() not in extensions:
                continue

            full_path = os.path.join(dirpath, name)
            try:
                stats = os.stat(full_path)
            except OSError:
                continue

            found.append(
                DiscoveredFile(
                    path=full_path,
                    mtime_ns=stats.st_mtime_ns,
                    size_bytes=stats.st_size,
                    is_hot=reference_time - stats.st_mtime < hot_seconds,
                )
            )

    return found
