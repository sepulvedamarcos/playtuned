"""Modelos de lectura de la biblioteca musical.

Son datos planos: sin framework, sin I/O y sin asyncio. La UI los recibe ya
armados y los adaptadores se encargan de producirlos desde el almacenamiento
que corresponda (SQLite hoy, lo que venga después).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ArtistSummary:
    id: int
    name: str
    album_count: int = 0
    cover_path: str | None = None


@dataclass(frozen=True, slots=True)
class AlbumSummary:
    id: int
    title: str
    artist: str
    year: int | None = None
    cover_path: str | None = None
    track_count: int = 0


@dataclass(frozen=True, slots=True)
class TrackSummary:
    id: int
    title: str
    artist: str
    album: str
    duration_ms: int
    path: str
    track_no: int | None = None


@dataclass(frozen=True, slots=True)
class YearGroup:
    year: int | None
    albums: tuple[AlbumSummary, ...] = ()

    @property
    def label(self) -> str:
        return "Sin año" if self.year is None else str(self.year)


@dataclass(frozen=True, slots=True)
class LibrarySnapshot:
    """Foto completa de la biblioteca para dibujar las pestañas.

    Se pide entera y de una sola vez a propósito: la UI no debe hacer N
    consultas mientras recorre las pestañas.
    """

    albums: tuple[AlbumSummary, ...] = ()
    artists: tuple[ArtistSummary, ...] = ()
    tracks: tuple[TrackSummary, ...] = ()
    years: tuple[YearGroup, ...] = ()

    @property
    def is_empty(self) -> bool:
        return not (self.albums or self.artists or self.tracks)
