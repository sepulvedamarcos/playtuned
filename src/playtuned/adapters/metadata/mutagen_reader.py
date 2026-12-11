"""Lectura de tags con mutagen.

Traduce lo que devuelve la librería (diccionarios de listas de strings, con
formatos sucios como `3/12`) a un `AudioMetadata` limpio. Si un archivo está
roto, devuelve `None`: un tag ilegible no puede detener un barrido de 18.000
archivos.
"""

from __future__ import annotations

import base64
import logging
from collections.abc import Iterable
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

    def cover(self, path: Path) -> bytes | None:
        """Imagen embebida, sin abrir el archivo dos veces por el mismo motivo.

        Se llama sólo cuando la portada del álbum todavía no está en caché: la
        apertura extra se paga una vez por álbum, no una vez por pista.
        """
        try:
            audio = mutagen.File(path)
        except Exception as exc:  # igual que `read`: un archivo roto devuelve None
            log.warning("no se pudo leer la portada de %s: %s", path, exc)
            return None

        if audio is None or audio.tags is None:
            return None
        return _embedded_picture(audio, audio.tags)


def _embedded_picture(audio: object, tags: dict) -> bytes | None:
    """Saca la imagen del contenedor que sea.

    MP3 (ID3 `APIC`), FLAC (`pictures`), MP4/M4A (`covr`) y Ogg Vorbis
    (`metadata_block_picture`, que es un bloque FLAC en base64).
    """
    for key in _keys(tags):
        if key.startswith("APIC"):
            return _as_bytes(getattr(tags[key], "data", None))

    pictures = getattr(audio, "pictures", None)
    if pictures:
        return _as_bytes(getattr(pictures[0], "data", None))

    covers = _get(tags, "covr")
    if covers:
        return _as_bytes(covers[0])

    blocks = _get(tags, "metadata_block_picture")
    if blocks:
        try:
            return _flac_picture(base64.b64decode(blocks[0]))
        except Exception:
            return None
    return None


def _keys(tags: dict) -> Iterable[str]:
    keys = getattr(tags, "keys", None)
    return keys() if callable(keys) else ()


def _get(tags: dict, key: str) -> list | None:
    getter = getattr(tags, "get", None)
    return getter(key) if callable(getter) else None


def _as_bytes(value: object) -> bytes | None:
    if isinstance(value, (bytes, bytearray, memoryview)) and len(value) > 0:
        return bytes(value)
    return None


def _flac_picture(block: bytes) -> bytes | None:
    """Parsea un bloque `PICTURE` de FLAC: tipo, mime, descripción y datos."""
    view = memoryview(block)
    if len(view) < 8:
        return None

    mime_length = int.from_bytes(view[4:8], "big")
    offset = 8 + mime_length
    if len(view) < offset + 4:
        return None

    description_length = int.from_bytes(view[offset : offset + 4], "big")
    offset += 4 + description_length
    if len(view) < offset + 4:
        return None

    data_length = int.from_bytes(view[offset : offset + 4], "big")
    offset += 4
    if len(view) < offset + data_length:
        return None
    return bytes(view[offset : offset + data_length])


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
