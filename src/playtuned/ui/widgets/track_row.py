"""Fila de una canción en la pestaña de canciones."""

from __future__ import annotations

import flet as ft

from playtuned.domain.models import TrackSummary
from playtuned.ui.formatting import format_duration
from playtuned.ui.theme import muted


def track_row(track: TrackSummary, index: int = 0) -> ft.Container:
    number = track.track_no or index + 1

    return ft.Container(
        key=f"track-{track.id}",
        padding=ft.Padding(left=8, top=6, right=8, bottom=6),
        border_radius=8,
        content=ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(f"{number:02d}", width=32, size=12, color=muted(0.55)),
                ft.Column(
                    expand=4,
                    spacing=0,
                    controls=[
                        ft.Text(
                            track.title, size=13, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS
                        ),
                        ft.Text(
                            track.artist,
                            size=11,
                            color=muted(0.7),
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                ft.Text(
                    track.album,
                    expand=3,
                    size=12,
                    color=muted(0.75),
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Text(format_duration(track.duration_ms), width=52, size=12, color=muted(0.75)),
                ft.IconButton(
                    key=f"play-{track.id}",
                    icon=ft.Icons.PLAY_ARROW,
                    tooltip="Reproducir",
                    icon_size=20,
                ),
            ],
        ),
    )
