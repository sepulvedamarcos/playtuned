"""Vista de la biblioteca que crece mientras el escáner trabaja.

La UI no espera a que termine el barrido para mostrar algo: cada pista
indexada se agrega al final de su colección y el consumidor de eventos llama a
`page.update()` cada pocas décimas. Esa es la diferencia entre una app que
parece colgada dos minutos y una que se ve viva desde el primer segundo.

La pestaña de año se rearma completa al terminar el barrido en lugar de
insertar bloques en su posición: insertar en orden dentro de un ListView obliga
a recorrer la lista por cada álbum nuevo y con 18.000 pistas eso se nota.
"""

from __future__ import annotations

import flet as ft

from playtuned.domain.models import AlbumSummary, ArtistSummary, LibrarySnapshot, TrackSummary
from playtuned.ui.theme import muted
from playtuned.ui.views.library import (
    album_grid,
    artist_grid,
    tabs_from_controls,
    track_list,
    year_block,
    year_list,
)
from playtuned.ui.widgets.media_card import album_card, artist_card
from playtuned.ui.widgets.track_row import track_row

EMPTY = {
    "artists": "Sin artistas todavía",
    "albums": "Sin álbumes todavía",
    "tracks": "Sin canciones todavía",
    "years": "Sin años todavía",
}


class LibraryView:
    """Controles mutables de las cuatro pestañas, sin estado de dominio."""

    def __init__(self) -> None:
        self.artists_grid = artist_grid((), empty_message=EMPTY["artists"])
        self.albums_grid = album_grid((), empty_message=EMPTY["albums"])
        self.tracks_list = track_list((), empty_message=EMPTY["tracks"])
        self.years_list = year_list((), empty_message=EMPTY["years"])

        self.tabs = tabs_from_controls(
            artists=self.artists_grid,
            albums=self.albums_grid,
            tracks=self.tracks_list,
            years=self.years_list,
        )

        self._artist_ids: set[int] = set()
        self._album_positions: dict[int, int] = {}
        self._track_ids: set[int] = set()

    # ------------------------------------------------------------- incremental

    def add_artist(self, artist: ArtistSummary) -> bool:
        if artist.id in self._artist_ids:
            return False
        self._artist_ids.add(artist.id)
        _append(self.artists_grid, "artists-empty", artist_card(artist))
        return True

    def add_album(self, album: AlbumSummary) -> bool:
        """Agrega el álbum o reemplaza su tarjeta si ya estaba.

        Reemplazar es lo que permite que una carátula recuperada para un álbum
        ya dibujado aparezca sin reconstruir la grilla entera.
        """
        card = album_card(album)
        position = self._album_positions.get(album.id)
        if position is None:
            _append(self.albums_grid, "albums-empty", card)
            self._album_positions[album.id] = len(self.albums_grid.controls) - 1
        else:
            self.albums_grid.controls[position] = card
        return True

    def add_track(self, track: TrackSummary) -> bool:
        if track.id in self._track_ids:
            return False
        self._track_ids.add(track.id)
        _append(self.tracks_list, "tracks-empty", track_row(track, len(self.tracks_list.controls)))
        return True

    # --------------------------------------------------------------- autoridad

    def reload(self, snapshot: LibrarySnapshot) -> None:
        """Reemplaza todo con la foto de la base.

        Se llama al arrancar y al terminar cada barrido. Sirve para corregir
        diferencias que la vista incremental no puede saber: pistas borradas,
        álbumes que cambiaron de año, conteos finales.
        """
        self._artist_ids = {artist.id for artist in snapshot.artists}
        self._album_positions = {album.id: index for index, album in enumerate(snapshot.albums)}
        self._track_ids = {track.id for track in snapshot.tracks}

        self.artists_grid.controls = [artist_card(artist) for artist in snapshot.artists] or [
            _empty("artists")
        ]
        self.albums_grid.controls = [album_card(album) for album in snapshot.albums] or [
            _empty("albums")
        ]
        self.tracks_list.controls = [
            track_row(track, index) for index, track in enumerate(snapshot.tracks)
        ] or [_empty("tracks")]
        self.years_list.controls = [year_block(group) for group in snapshot.years] or [
            _empty("years")
        ]


def _append(container: ft.Control, empty_key: str, control: ft.Control) -> None:
    """Quita el placeholder en el primer elemento real y agrega al final."""
    if container.controls and getattr(container.controls[0], "key", None) == empty_key:
        container.controls.clear()
    container.controls.append(control)


def _empty(section: str) -> ft.Text:
    return ft.Text(EMPTY[section], key=f"{section}-empty", size=13, color=muted(0.5))
