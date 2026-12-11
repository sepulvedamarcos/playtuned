"""Contratos que el dominio necesita del mundo exterior.

Los puertos son síncronos a propósito: quien los llama desde la UI lo hace
dentro de un hilo (`asyncio.to_thread`) para no bloquear el event loop de
Flet. Nada de `async` acá: el dominio no sabe que existe un loop.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from playtuned.domain.models import (
    AlbumSummary,
    AudioMetadata,
    CoverlessAlbum,
    LibrarySnapshot,
    UpsertResult,
)


@runtime_checkable
class LibraryQueryPort(Protocol):
    """Lectura de la biblioteca indexada."""

    def snapshot(self) -> LibrarySnapshot:
        """Devuelve la biblioteca completa lista para dibujar."""
        ...

    def albums_without_cover(self) -> tuple[CoverlessAlbum, ...]:
        """Álbumes a los que nunca se les buscó portada, con una pista de muestra."""
        ...


@runtime_checkable
class LibraryWritePort(Protocol):
    """Escritura de la biblioteca. Sólo el escáner la usa, desde su hilo."""

    def ensure_root(self, root: Path) -> int:
        """Registra la carpeta si no existe y devuelve su id."""
        ...

    def known(self, root_id: int) -> dict[str, tuple[int, int]]:
        """Mapa `ruta -> (mtime_ns, size_bytes)` de lo ya indexado."""
        ...

    def upsert(
        self, metadata: AudioMetadata, root_id: int, cover_path: str | None = None
    ) -> UpsertResult:
        """Inserta o actualiza por ruta. Idempotente.

        `cover_path` sólo se escribe en el álbum si todavía no tenía portada:
        una pista nueva no debe pisar la de un álbum ya dibujado.
        """
        ...

    def prune(self, root_id: int, keep: set[str]) -> int:
        """Borra las pistas de esa carpeta que ya no están en disco."""
        ...

    def set_cover(self, album_id: int, cover_path: str) -> AlbumSummary:
        """Guarda la portada de un álbum y devuelve el resumen actualizado."""
        ...

    def mark_cover_checked(self, album_id: int) -> None:
        """Marca el álbum como revisado: no tenía imagen embebida."""
        ...


@runtime_checkable
class MetadataPort(Protocol):
    """Lectura de tags de un archivo de audio."""

    def read(self, path: Path) -> AudioMetadata | None:
        """Devuelve los metadatos o `None` si el archivo no es legible."""
        ...

    def cover(self, path: Path) -> bytes | None:
        """Imagen embebida en el archivo, sin decodificar ni redimensionar."""
        ...


@runtime_checkable
class CoverStorePort(Protocol):
    """Cache de portadas en disco.

    `cached` es la vía rápida: si la portada del álbum ya está extraída y
    achicada, no se vuelve a abrir la imagen embebida del MP3.
    """

    def cached(self, artist: str, album: str) -> str | None:
        """Ruta de una portada ya guardada, o `None` si hay que extraerla."""
        ...

    def store(self, artist: str, album: str, image: bytes) -> str | None:
        """Achica y guarda la imagen. Devuelve la ruta o `None` si es ilegible."""
        ...
