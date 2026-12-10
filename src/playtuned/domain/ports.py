"""Contratos que el dominio necesita del mundo exterior.

Los puertos son síncronos a propósito: quien los llama desde la UI lo hace
dentro de un hilo (`asyncio.to_thread`) para no bloquear el event loop de
Flet. Nada de `async` acá: el dominio no sabe que existe un loop.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from playtuned.domain.models import LibrarySnapshot


@runtime_checkable
class LibraryQueryPort(Protocol):
    """Lectura de la biblioteca indexada."""

    def snapshot(self) -> LibrarySnapshot:
        """Devuelve la biblioteca completa lista para dibujar."""
        ...
