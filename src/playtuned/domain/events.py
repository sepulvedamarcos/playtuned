"""Eventos del dominio.

Son mensajes, no instrucciones de dibujo: quien los consume decide cuándo y
cuánto redibujar. Por eso no llevan nada de Flet adentro.
"""

from __future__ import annotations

from dataclasses import dataclass

from playtuned.domain.models import AlbumSummary, ArtistSummary, TrackSummary


@dataclass(frozen=True, slots=True)
class ScanStarted:
    root: str
    total_files: int


@dataclass(frozen=True, slots=True)
class ArtistIndexed:
    artist: ArtistSummary


@dataclass(frozen=True, slots=True)
class TrackIndexed:
    track: TrackSummary


@dataclass(frozen=True, slots=True)
class AlbumIndexed:
    album: AlbumSummary


@dataclass(frozen=True, slots=True)
class ScanProgress:
    processed: int
    total: int


@dataclass(frozen=True, slots=True)
class ScanFinished:
    added: int
    updated: int
    removed: int
    failed: int
    duration_s: float
    #: Portadas recuperadas para álbumes viejos que quedaron sin carátula.
    covers: int = 0


LibraryEvent = (
    ScanStarted | ArtistIndexed | TrackIndexed | AlbumIndexed | ScanProgress | ScanFinished
)
