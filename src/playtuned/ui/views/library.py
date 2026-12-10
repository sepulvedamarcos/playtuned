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
    return ft.Tabs(
        key="library-tabs",
        length=len(TAB_LABELS),
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.TabBar(tabs=[ft.Tab(label=label) for label in TAB_LABELS]),
                ft.TabBarView(
                    expand=True,
                    controls=[
                        artist_grid(snapshot.artists),
                        album_grid(snapshot.albums),
                        track_list(snapshot.tracks),
                        year_list(snapshot.years),
                    ],
                ),
            ],
        ),
    )


def album_grid(albums: tuple[AlbumSummary, ...]) -> ft.GridView:
    """`build_controls_on_demand` viene en True: con 18k álbumes sólo se
    construyen las tarjetas visibles."""
    return ft.GridView(
        key="albums-grid",
        expand=True,
        max_extent=CARD_WIDTH + 8,
        spacing=GAP,
        run_spacing=GAP,
        padding=GAP,
        controls=[album_card(album) for album in albums] or [_empty("Sin álbumes todavía")],
    )


def artist_grid(artists: tuple[ArtistSummary, ...]) -> ft.GridView:
    return ft.GridView(
        key="artists-grid",
        expand=True,
        max_extent=CARD_WIDTH + 8,
        spacing=GAP,
        run_spacing=GAP,
        padding=GAP,
        controls=[artist_card(artist) for artist in artists] or [_empty("Sin artistas todavía")],
    )


def track_list(tracks: tuple[TrackSummary, ...]) -> ft.ListView:
    return ft.ListView(
        key="tracks-list",
        expand=True,
        spacing=0,
        padding=GAP,
        controls=[track_row(track, index) for index, track in enumerate(tracks)]
        or [_empty("Sin canciones todavía")],
    )


def year_list(years: tuple[YearGroup, ...]) -> ft.ListView:
    return ft.ListView(
        key="years-list",
        expand=True,
        padding=GAP,
        controls=[_year_block(group) for group in years] or [_empty("Sin años todavía")],
    )


def _year_block(group: YearGroup) -> ft.Column:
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


def _empty(message: str) -> ft.Text:
    return ft.Text(message, size=13, color=muted(0.5))
