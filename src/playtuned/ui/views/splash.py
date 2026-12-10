"""Pantalla de arranque.

No es decoración: es el estado de la app mientras resuelve SO, rutas,
configuración y biblioteca. Cuando exista el escáner, este mismo lugar muestra
el progreso real de indexación.
"""

from __future__ import annotations

import flet as ft

from playtuned.ui.theme import APP_TITLE, GAP, muted


def splash_view(message: str = "Iniciando…", detail: str = "") -> ft.Container:
    return ft.Container(
        key="splash",
        expand=True,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            spacing=GAP,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.GRAPHIC_EQ, size=64, color=ft.Colors.PRIMARY),
                ft.Text(APP_TITLE, size=28, weight=ft.FontWeight.W_700),
                ft.Text(message, key="splash-message", size=13, color=muted(0.75)),
                ft.ProgressRing(key="splash-progress", width=22, height=22),
                ft.Text(detail, key="splash-detail", size=11, color=muted(0.5)),
            ],
        ),
    )
