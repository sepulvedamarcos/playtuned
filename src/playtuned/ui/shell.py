"""Ensamblado del layout principal.

Panel de audio arriba, pestañas de biblioteca en el medio, estado abajo.
Recibe los controles ya construidos: así la app puede conservarlos y mutarlos
mientras el escáner entrega resultados, en lugar de reconstruir el shell.
"""

from __future__ import annotations

import flet as ft

from playtuned.ui.widgets.now_playing_bar import now_playing_bar
from playtuned.ui.widgets.status_bar import status_bar


def build_shell(
    *,
    tabs: ft.Control,
    status: ft.Control | None = None,
    volume: float = 0.8,
    on_settings=None,
    on_queue=None,
) -> ft.Column:
    return ft.Column(
        key="app-shell",
        expand=True,
        spacing=0,
        controls=[
            now_playing_bar(volume=volume, on_settings=on_settings, on_queue=on_queue),
            tabs,
            status or status_bar(""),
        ],
    )
