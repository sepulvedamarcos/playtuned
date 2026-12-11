"""Caché de portadas en el directorio de caché del sistema.

Se guardan en JPEG de 300×300: una carátula embebida puede pesar 2 MB y la
grilla sólo necesita 152 px. Achicar una vez y reutilizar es la diferencia
entre abrir la pestaña de álbumes al instante o decodificar cientos de MB.
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps

log = logging.getLogger(__name__)

_NOT_ALPHANUMERIC = re.compile(r"[^a-z0-9]+")

#: Suficiente para que no queden nombres de archivo de 300 caracteres, con
#: lugar de sobra para el hash y la extensión.
_MAX_STEM = 96


def cover_filename(artist: str, album: str) -> str:
    """Nombre estable y legible para la portada de un álbum.

    El hash evita que dos identidades distintas que comparten slug (por
    ejemplo `AC/DC` y `ACDC`) terminen mostrando la portada equivocada.
    """
    identity = f"{artist}\x00{album}"
    digest = hashlib.blake2b(identity.encode("utf-8"), digest_size=5).hexdigest()
    stem = f"{_slug(artist)}-{_slug(album)}"[:_MAX_STEM].strip("-") or "portada"
    return f"{stem}-{digest}.jpg"


def _slug(text: str) -> str:
    """`Café Tacvba` -> `cafe-tacvba`, sin acentos y sin separadores raros."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return _NOT_ALPHANUMERIC.sub("-", ascii_text.casefold()).strip("-")


#: Tamaño de la portada en la caché. Sobra para pantallas HiDPI y sigue
#: pesando pocos KB.
COVER_PX = 300

#: Calidad JPEG. A 300 px, 88 es visualmente indistinguible del original.
_QUALITY = 88


class FileCoverStore:
    def __init__(self, root: Path, *, size: int = COVER_PX) -> None:
        self._root = Path(root)
        self._size = size

    def cached(self, artist: str, album: str) -> str | None:
        path = self._root / cover_filename(artist, album)
        return str(path) if path.is_file() else None

    def store(self, artist: str, album: str, image: bytes) -> str | None:
        path = self._root / cover_filename(artist, album)
        if path.is_file():
            return str(path)

        try:
            cover = _square_jpeg(image, self._size)
        except Exception as exc:  # una imagen corrupta no puede cortar el barrido
            log.warning("portada ilegible para %s - %s: %s", artist, album, exc)
            return None

        try:
            self._root.mkdir(parents=True, exist_ok=True)
            # Se escribe a un temporal y se renombra: si la app se cierra a
            # mitad de camino, no queda un JPEG truncado que parezca válido.
            temporary = path.with_name(f"{path.stem}.tmp")
            cover.save(temporary, format="JPEG", quality=_QUALITY, optimize=True)
            temporary.replace(path)
        except Exception as exc:
            log.warning("no se pudo guardar la portada %s: %s", path, exc)
            return None

        return str(path)


def _square_jpeg(image: bytes, size: int) -> Image.Image:
    """Recorta al centro y escala a un cuadrado, respetando la orientación EXIF."""
    with Image.open(io.BytesIO(image)) as source:
        source = ImageOps.exif_transpose(source)
        if source.mode in ("RGBA", "LA", "P"):
            source = _over_white(source)
        return ImageOps.fit(source.convert("RGB"), (size, size), method=Image.Resampling.LANCZOS)


def _over_white(source: Image.Image) -> Image.Image:
    """Las portadas PNG con transparencia no deben quedar con fondo negro."""
    rgba = source.convert("RGBA")
    background = Image.new("RGB", rgba.size, (255, 255, 255))
    background.paste(rgba, mask=rgba.getchannel("A"))
    return background
