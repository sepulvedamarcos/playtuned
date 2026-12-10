"""Biblioteca de demostración.

Existe sólo para poder construir y probar la UI antes de que el escáner y el
adaptador SQLite estén listos. Cuando lleguen, este módulo se borra: no es
parte del producto.

Los datos son deterministas a propósito, así los tests pueden afirmar sobre
cantidades exactas sin depender del azar.
"""

from __future__ import annotations

from playtuned.domain.models import (
    AlbumSummary,
    ArtistSummary,
    LibrarySnapshot,
    TrackSummary,
    YearGroup,
)

_ARTISTS: tuple[tuple[str, int], ...] = (
    ("Aurora Norte", 1979),
    ("Los Cables Cruzados", 1984),
    ("Marina Silva", 1991),
    ("El Tren Fantasma", 1996),
    ("Nube Roja", 2001),
    ("Static Bloom", 2007),
    ("Río Abajo", 2012),
    ("Cámara Oscura", 2018),
)

_ALBUM_SUFFIXES = ("Primer Viaje", "Segunda Luna", "Último Andén")
_TRACKS_PER_ALBUM = 10


def demo_snapshot() -> LibrarySnapshot:
    albums: list[AlbumSummary] = []
    artists: list[ArtistSummary] = []
    tracks: list[TrackSummary] = []

    album_id = 0
    track_id = 0

    for artist_index, (artist_name, base_year) in enumerate(_ARTISTS, start=1):
        albums_for_artist: list[AlbumSummary] = []

        for album_index, suffix in enumerate(_ALBUM_SUFFIXES):
            album_id += 1
            album = AlbumSummary(
                id=album_id,
                title=f"{suffix} de {artist_name}",
                artist=artist_name,
                year=base_year + album_index * 4,
                track_count=_TRACKS_PER_ALBUM,
            )
            albums_for_artist.append(album)
            albums.append(album)

            for track_no in range(1, _TRACKS_PER_ALBUM + 1):
                track_id += 1
                tracks.append(
                    TrackSummary(
                        id=track_id,
                        title=f"Pista {track_no:02d} · {suffix}",
                        artist=artist_name,
                        album=album.title,
                        duration_ms=(3 * 60 + (track_id * 7) % 120) * 1000,
                        path=f"/demo/{artist_index:02d}/{album_id:03d}/{track_no:02d}.mp3",
                        track_no=track_no,
                    )
                )

        artists.append(
            ArtistSummary(id=artist_index, name=artist_name, album_count=len(albums_for_artist))
        )

    return LibrarySnapshot(
        albums=tuple(albums),
        artists=tuple(artists),
        tracks=tuple(tracks),
        years=_group_by_year(albums),
    )


def _group_by_year(albums: list[AlbumSummary]) -> tuple[YearGroup, ...]:
    grouped: dict[int | None, list[AlbumSummary]] = {}
    for album in albums:
        grouped.setdefault(album.year, []).append(album)

    return tuple(
        YearGroup(year=year, albums=tuple(items))
        for year, items in sorted(grouped.items(), key=lambda pair: (pair[0] is None, pair[0]))
    )
