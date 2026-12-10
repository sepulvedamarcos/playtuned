"""Barra de estado inferior: progreso de indexación y conteos."""

from __future__ import annotations

import flet as ft

from playtuned.ui.theme import STATUS_HEIGHT, muted


def status_bar(text: str = "", *, busy: bool = False) -> ft.Container:
    return ft.Container(
        height=STATUS_HEIGHT,
        padding=ft.Padding(left=16, right=16),
        content=ft.Row(
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.ProgressRing(key="status-spinner", width=12, height=12, visible=busy),
                ft.Text(text, key="status-text", size=11, color=muted(0.65)),
            ],
        ),
    )
