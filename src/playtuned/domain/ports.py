"""Contratos que el dominio necesita del mundo exterior.

Los puertos son síncronos a propósito: quien los llama desde la UI lo hace
dentro de un hilo (`asyncio.to_thread`) para no bloquear el event loop de
Flet. Nada de `async` acá: el dominio no sabe que existe un loop.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from playtuned.domain.models import AudioMetadata, LibrarySnapshot, UpsertResult


@runtime_checkable
class LibraryQueryPort(Protocol):
    """Lectura de la biblioteca indexada."""

    def snapshot(self) -> LibrarySnapshot:
        """Devuelve la biblioteca completa lista para dibujar."""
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

    def upsert(self, metadata: AudioMetadata, root_id: int) -> UpsertResult:
        """Inserta o actualiza por ruta. Idempotente."""
        ...

    def prune(self, root_id: int, keep: set[str]) -> int:
        """Borra las pistas de esa carpeta que ya no están en disco."""
        ...


@runtime_checkable
class MetadataPort(Protocol):
    """Lectura de tags de un archivo de audio."""

    def read(self, path: Path) -> AudioMetadata | None:
        """Devuelve los metadatos o `None` si el archivo no es legible."""
        ...
