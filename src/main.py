"""Punto de entrada de PlayTuned.

Flet busca `main.py` dentro del app path (`src/`), así que este archivo se
queda donde está y no contiene lógica: sólo arranca la UI.
"""

from __future__ import annotations

import flet as ft

from playtuned.ui.app import build_app

if __name__ == "__main__":
    ft.run(build_app)
