"""Tarjetas de álbum y artista.

Son funciones puras: reciben datos y devuelven un control. No consultan la
base, no tocan `page` y por eso se pueden testear sin levantar la app.
"""

from __future__ import annotations

import flet as ft

from playtuned.domain.models import AlbumSummary, ArtistSummary
from playtuned.ui.formatting import format_album_count, format_track_count
from playtuned.ui.theme import CARD_WIDTH, COVER_SIZE, cover_color, muted


def album_card(album: AlbumSummary) -> ft.Container:
    return _media_card(
        key=f"album-{album.id}",
        title=album.title,
        subtitle=_album_subtitle(album),
        cover_path=album.cover_path,
        seed=album.title,
    )


def artist_card(artist: ArtistSummary) -> ft.Container:
    return _media_card(
        key=f"artist-{artist.id}",
        title=artist.name,
        subtitle=format_album_count(artist.album_count),
        cover_path=artist.cover_path,
        seed=artist.name,
        round_cover=True,
    )


def _album_subtitle(album: AlbumSummary) -> str:
    year = album.year if album.year else "s/f"
    return f"{album.artist} · {year} · {format_track_count(album.track_count)}"


def _media_card(
    *,
    key: str,
    title: str,
    subtitle: str,
    cover_path: str | None,
    seed: str,
    round_cover: bool = False,
) -> ft.Container:
    return ft.Container(
        key=key,
        width=CARD_WIDTH,
        padding=8,
        border_radius=14,
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
        content=ft.Column(
            spacing=6,
            tight=True,
            controls=[
                _cover(cover_path, seed, round_cover),
                ft.Text(
                    title,
                    size=13,
                    weight=ft.FontWeight.W_600,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Text(
                    subtitle,
                    size=11,
                    color=muted(0.7),
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        ),
    )


def _cover(cover_path: str | None, seed: str, round_cover: bool) -> ft.Control:
    radius = COVER_SIZE // 2 if round_cover else 10

    if cover_path:
        return ft.Image(
            src=cover_path,
            width=COVER_SIZE,
            height=COVER_SIZE,
            fit=ft.BoxFit.COVER,
            border_radius=radius,
        )

    return ft.Container(
        width=COVER_SIZE,
        height=COVER_SIZE,
        bgcolor=cover_color(seed),
        border_radius=radius,
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.ALBUM, size=40, color=ft.Colors.with_opacity(0.85, "#ffffff")),
    )
