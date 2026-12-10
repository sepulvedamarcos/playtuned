"""Tokens visuales de PlayTuned.

Un solo lugar para tamaños y colores. Si mañana hay modo claro/oscuro
completo, se toca acá y la UI entera se adapta.
"""

from __future__ import annotations

import zlib

import flet as ft

APP_TITLE = "PlayTuned"
GAP = 12
CARD_WIDTH = 168
COVER_SIZE = 152
BAR_HEIGHT = 88
STATUS_HEIGHT = 30
PAGE_PADDING = ft.Padding(left=16, top=12, right=16, bottom=12)

#: Ancho del panel de configuración. Suficiente para una ruta larga sin cortar.
SETTINGS_PANEL_WIDTH = 420

#: Semillas de acento disponibles en Ajustes. La primera es la de fábrica.
THEME_SEEDS = ("#4c8bf5", "#e91e63", "#ff9800", "#4caf50", "#9c27b0", "#00bcd4")

#: Etiquetas del selector de modo. Las claves son las que viajan al TOML.
THEME_MODE_LABELS = {
    "system": "Sistema",
    "dark": "Oscuro",
    "light": "Claro",
}

#: Paleta de portadas de reserva. Estable por álbum, no aleatoria por sesión.
_COVER_COLORS = (
    "#2f4858",
    "#33658a",
    "#4c6b3c",
    "#6a4c93",
    "#8a4f3d",
    "#3d6b6a",
    "#7a5c2e",
    "#4a4e69",
)


def app_theme(seed: str = THEME_SEEDS[0]) -> ft.Theme:
    """Tema Material 3 derivado de una semilla de color."""
    return ft.Theme(color_scheme_seed=seed, use_material3=True)


def muted(alpha: float = 0.65) -> ft.Colors:
    """Color de texto secundario, derivado del tema."""
    return ft.Colors.with_opacity(alpha, ft.Colors.ON_SURFACE)


def cover_color(seed: str) -> str:
    """Color de reserva derivado del texto.

    `zlib.crc32` y no `hash()`: el hash de Python cambia en cada proceso, así
    que las portadas bailarían de color entre arranques.
    """
    return _COVER_COLORS[zlib.crc32(seed.encode("utf-8")) % len(_COVER_COLORS)]
