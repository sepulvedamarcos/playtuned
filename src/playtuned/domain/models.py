"""Modelos de lectura de la biblioteca musical.

Son datos planos: sin framework, sin I/O y sin asyncio. La UI los recibe ya
armados y los adaptadores se encargan de producirlos desde el almacenamiento
que corresponda (SQLite hoy, lo que venga después).
"""

from __future__ import annotations

from dataclasses import dataclass

#: Nombres de reserva cuando el archivo no trae el tag. Viven en el dominio
#: porque la identidad artista/álbum es la misma en la base y en la caché de
#: portadas: si cambia una, cambia la otra.
UNKNOWN_ARTIST = "Desconocido"
UNKNOWN_ALBUM = "Sin álbum"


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
    album_id: int | None = None


@dataclass(frozen=True, slots=True)
class CoverlessAlbum:
    """Álbum al que todavía no se le buscó portada.

    `sample_path` es una pista representativa: se abre una sola vez por álbum
    en lugar de releer los tags de las doce pistas que lo componen.
    """

    id: int
    title: str
    artist: str
    sample_path: str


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


@dataclass(frozen=True, slots=True)
class AudioMetadata:
    """Lo que se pudo extraer de un archivo de audio.

    `mtime_ns` y `size_bytes` no son adorno: son la huella barata que decide
    si hay que volver a leer los tags o no.
    """

    path: str
    title: str
    artist: str | None
    album: str | None
    year: int | None
    genre: str | None
    track_no: int | None
    disc_no: int | None
    duration_ms: int
    mtime_ns: int
    size_bytes: int


@dataclass(frozen=True, slots=True)
class UpsertResult:
    """Resultado de guardar una pista: lo que la UI necesita para dibujar."""

    track: TrackSummary
    album: AlbumSummary
    album_is_new: bool
    artist: ArtistSummary
    artist_is_new: bool


def group_by_year(albums: tuple[AlbumSummary, ...]) -> tuple[YearGroup, ...]:
    grouped: dict[int | None, list[AlbumSummary]] = {}
    for album in albums:
        grouped.setdefault(album.year, []).append(album)

    return tuple(
        YearGroup(year=year, albums=tuple(items))
        for year, items in sorted(grouped.items(), key=lambda pair: (pair[0] is None, pair[0]))
    )
