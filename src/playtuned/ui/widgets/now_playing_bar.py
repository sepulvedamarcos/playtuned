"""Barra de reproducción: el panel fijo de arriba."""

from __future__ import annotations

import flet as ft

from playtuned.ui.formatting import format_duration
from playtuned.ui.theme import BAR_HEIGHT, GAP, muted


def now_playing_bar(
    *,
    title: str = "Sin reproducción",
    subtitle: str = "Elegí un álbum para empezar",
    position_ms: int = 0,
    duration_ms: int = 0,
    volume: float = 0.8,
    is_playing: bool = False,
    on_settings=None,
    on_queue=None,
) -> ft.Container:
    """Panel de audio superior. Por ahora sólo dibuja: el motor llega después.

    Las `key` están puestas para que los tests puedan ubicar cada control sin
    depender del layout.
    """
    return ft.Container(
        height=BAR_HEIGHT,
        padding=ft.Padding(left=16, top=10, right=16, bottom=10),
        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.ON_SURFACE),
        content=ft.Row(
            spacing=GAP,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                _mini_cover(title),
                ft.Column(
                    expand=2,
                    spacing=0,
                    controls=[
                        ft.Text(
                            title,
                            key="np-title",
                            size=14,
                            weight=ft.FontWeight.W_600,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            subtitle,
                            key="np-subtitle",
                            size=11,
                            color=muted(0.7),
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                _transport(is_playing),
                ft.Slider(
                    key="np-seek",
                    expand=3,
                    min=0,
                    max=max(duration_ms, 1),
                    value=min(position_ms, max(duration_ms, 1)),
                    disabled=duration_ms == 0,
                ),
                ft.Text(
                    f"{format_duration(position_ms)} / {format_duration(duration_ms)}",
                    key="np-time",
                    width=88,
                    size=11,
                    color=muted(0.7),
                ),
                ft.Icon(ft.Icons.VOLUME_UP, size=18, color=muted(0.7)),
                ft.Slider(key="np-volume", width=96, min=0, max=1, value=volume),
                ft.IconButton(
                    key="np-queue",
                    icon=ft.Icons.QUEUE_MUSIC,
                    tooltip="Lista de reproducción",
                    icon_size=20,
                    on_click=on_queue,
                ),
                ft.IconButton(
                    key="np-settings",
                    icon=ft.Icons.SETTINGS,
                    tooltip="Configuración",
                    icon_size=20,
                    on_click=on_settings,
                ),
            ],
        ),
    )


def _mini_cover(seed: str) -> ft.Container:
    return ft.Container(
        width=56,
        height=56,
        border_radius=8,
        bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.ON_SURFACE),
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.MUSIC_NOTE, size=24, color=muted(0.8)),
    )


def _transport(is_playing: bool) -> ft.Row:
    return ft.Row(
        spacing=0,
        controls=[
            ft.IconButton(key="np-prev", icon=ft.Icons.SKIP_PREVIOUS, tooltip="Anterior"),
            ft.IconButton(
                key="np-play",
                icon=ft.Icons.PAUSE if is_playing else ft.Icons.PLAY_ARROW,
                tooltip="Pausa" if is_playing else "Reproducir",
                icon_size=28,
            ),
            ft.IconButton(key="np-next", icon=ft.Icons.SKIP_NEXT, tooltip="Siguiente"),
        ],
    )
