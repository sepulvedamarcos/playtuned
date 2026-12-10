"""Barra de estado inferior: progreso de indexación y conteos."""

from __future__ import annotations

import flet as ft

from playtuned.ui.theme import STATUS_HEIGHT, muted


def status_bar(text: str = "", *, busy: bool = False) -> ft.Container:
    return ft.Container(
        key="status-bar",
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


def set_status(bar: ft.Container, text: str, *, busy: bool | None = None) -> None:
    """Actualiza la barra en el lugar: no se reconstruye el control.

    Se llama desde el consumidor de eventos, que corre en el event loop, así
    que no hace falta `to_thread` para tocar dos atributos.
    """
    row = bar.content
    for control in row.controls:
        if control.key == "status-text" and isinstance(control, ft.Text):
            control.value = text
        elif (
            control.key == "status-spinner"
            and isinstance(control, ft.ProgressRing)
            and busy is not None
        ):
            control.visible = busy
