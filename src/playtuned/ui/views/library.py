"""Pestañas de la biblioteca: artistas, álbumes, canciones y año.

Todo son funciones puras sobre `LibrarySnapshot`. No hay I/O ni `page` acá, así
que cada vista se puede testear construyendo controles en memoria.
"""

from __future__ import annotations

import flet as ft

from playtuned.domain.models import (
    AlbumSummary,
    ArtistSummary,
    LibrarySnapshot,
    TrackSummary,
    YearGroup,
)
from playtuned.ui.theme import CARD_WIDTH, GAP, muted
from playtuned.ui.widgets.media_card import album_card, artist_card
from playtuned.ui.widgets.track_row import track_row

TAB_LABELS = ("Artistas", "Álbumes", "Canciones", "Año")


def library_tabs(snapshot: LibrarySnapshot) -> ft.Tabs:
    """Pestañas armadas de una vez a partir de una foto completa."""
    return tabs_from_controls(
        artists=artist_grid(snapshot.artists),
        albums=album_grid(snapshot.albums),
        tracks=track_list(snapshot.tracks),
        years=year_list(snapshot.years),
    )


def tabs_from_controls(
    *,
    artists: ft.Control,
    albums: ft.Control,
    tracks: ft.Control,
    years: ft.Control,
) -> ft.Tabs:
    """Ensambla las cuatro pestañas a partir de controles ya construidos.

    Separar el ensamblado del contenido permite que la app mute las grillas
    a medida que el escáner entrega resultados sin rehacer las pestañas.
    """
    return ft.Tabs(
        key="library-tabs",
        length=len(TAB_LABELS),
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.TabBar(tabs=[ft.Tab(label=label) for label in TAB_LABELS]),
                ft.TabBarView(expand=True, controls=[artists, albums, tracks, years]),
            ],
        ),
    )


def album_grid(
    albums: tuple[AlbumSummary, ...], *, empty_message: str | None = "Sin álbumes todavía"
) -> ft.GridView:
    """`build_controls_on_demand` viene en True: con 18k álbumes sólo se
    construyen las tarjetas visibles."""
    return ft.GridView(
        key="albums-grid",
        expand=True,
        max_extent=CARD_WIDTH + 8,
        spacing=GAP,
        run_spacing=GAP,
        padding=GAP,
        controls=[album_card(album) for album in albums] or _placeholder("albums", empty_message),
    )


def artist_grid(
    artists: tuple[ArtistSummary, ...], *, empty_message: str | None = "Sin artistas todavía"
) -> ft.GridView:
    return ft.GridView(
        key="artists-grid",
        expand=True,
        max_extent=CARD_WIDTH + 8,
        spacing=GAP,
        run_spacing=GAP,
        padding=GAP,
        controls=[artist_card(artist) for artist in artists]
        or _placeholder("artists", empty_message),
    )


def track_list(
    tracks: tuple[TrackSummary, ...], *, empty_message: str | None = "Sin canciones todavía"
) -> ft.ListView:
    return ft.ListView(
        key="tracks-list",
        expand=True,
        spacing=0,
        padding=GAP,
        controls=[track_row(track, index) for index, track in enumerate(tracks)]
        or _placeholder("tracks", empty_message),
    )


def year_list(
    years: tuple[YearGroup, ...], *, empty_message: str | None = "Sin años todavía"
) -> ft.ListView:
    return ft.ListView(
        key="years-list",
        expand=True,
        padding=GAP,
        controls=[year_block(group) for group in years] or _placeholder("years", empty_message),
    )


def year_block(group: YearGroup) -> ft.Column:
    return ft.Column(
        key=f"year-{group.label}",
        spacing=GAP,
        controls=[
            ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.END,
                controls=[
                    ft.Text(group.label, size=18, weight=ft.FontWeight.W_700),
                    ft.Text(f"{len(group.albums)} álbumes", size=11, color=muted(0.6)),
                ],
            ),
            # Row con wrap en lugar de un GridView anidado: dos scrolls
            # anidados en la misma dirección son una pesadilla de usabilidad.
            ft.Row(
                wrap=True,
                spacing=GAP,
                run_spacing=GAP,
                controls=[album_card(album) for album in group.albums],
            ),
        ],
    )


def _placeholder(section: str, message: str | None) -> list[ft.Control]:
    """El placeholder se marca con `key` para que la vista incremental sepa
    cuándo reemplazarlo por el primer elemento real."""
    if message is None:
        return []
    return [ft.Text(message, key=f"{section}-empty", size=13, color=muted(0.5))]
