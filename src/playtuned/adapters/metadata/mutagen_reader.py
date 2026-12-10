"""Lectura de tags con mutagen.

Traduce lo que devuelve la librería (diccionarios de listas de strings, con
formatos sucios como `3/12`) a un `AudioMetadata` limpio. Si un archivo está
roto, devuelve `None`: un tag ilegible no puede detener un barrido de 18.000
archivos.
"""

from __future__ import annotations

import logging
from pathlib import Path

import mutagen

from playtuned.domain.models import AudioMetadata

log = logging.getLogger(__name__)

_YEAR_KEYS = ("date", "year", "originaldate")
_TRACK_KEYS = ("tracknumber", "track")
_DISC_KEYS = ("discnumber", "disc")


class MutagenMetadataReader:
    def read(self, path: Path) -> AudioMetadata | None:
        try:
            stats = path.stat()
            audio = mutagen.File(path, easy=True)
        except Exception as exc:  # mutagen lanza de todo con archivos corruptos
            log.warning("no se pudo leer %s: %s", path, exc)
            return None

        if audio is None or audio.info is None:
            return None

        tags = audio.tags or {}
        return AudioMetadata(
            path=str(path),
            title=_first(tags, "title") or path.stem,
            artist=_first(tags, "artist"),
            album=_first(tags, "album"),
            year=_year(_first(tags, _YEAR_KEYS)),
            genre=_first(tags, "genre"),
            track_no=_number(_first(tags, _TRACK_KEYS)),
            disc_no=_number(_first(tags, _DISC_KEYS)),
            duration_ms=int(float(getattr(audio.info, "length", 0.0)) * 1000),
            mtime_ns=stats.st_mtime_ns,
            size_bytes=stats.st_size,
        )


def _first(tags: dict, keys: str | tuple[str, ...]) -> str | None:
    for key in (keys,) if isinstance(keys, str) else keys:
        values = tags.get(key)
        if not values:
            continue
        text = str(values[0]).strip()
        if text:
            return text
    return None


def _year(value: str | None) -> int | None:
    if not value:
        return None
    digits = value[:4]
    return int(digits) if digits.isdigit() else None


def _number(value: str | None) -> int | None:
    """`3/12` -> 3, `03` -> 3, `A1` -> None."""
    if not value:
        return None
    head = value.split("/")[0].strip()
    return int(head) if head.isdigit() else None
