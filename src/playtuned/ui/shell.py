"""Ensamblado del layout principal.

Panel de audio arriba, pestañas de biblioteca en el medio, estado abajo.
Una sola función para que la estructura sea obvia de leer y trivial de testear.
"""

from __future__ import annotations

import flet as ft

from playtuned.domain.models import LibrarySnapshot
from playtuned.ui.views.library import library_tabs
from playtuned.ui.widgets.now_playing_bar import now_playing_bar
from playtuned.ui.widgets.status_bar import status_bar


def build_shell(
    snapshot: LibrarySnapshot | None = None,
    *,
    status: str = "",
    volume: float = 0.8,
    busy: bool = False,
) -> ft.Column:
    return ft.Column(
        key="app-shell",
        expand=True,
        spacing=0,
        controls=[
            now_playing_bar(volume=volume),
            library_tabs(snapshot or LibrarySnapshot()),
            status_bar(status, busy=busy),
        ],
    )
