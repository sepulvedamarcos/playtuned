"""Composition root de la UI.

Es el único módulo que conoce todas las piezas: bootstrap, adaptadores y
vistas. Si mañana cambia SQLite por otra cosa, se toca acá y en ningún otro
lado de la UI.
"""

from __future__ import annotations

import asyncio
import logging

import flet as ft

from playtuned.adapters.library.demo_library import demo_snapshot
from playtuned.bootstrap.paths import AppPaths
from playtuned.bootstrap.settings import Settings, default_settings, load_settings, save_settings
from playtuned.bootstrap.system import music_dir, platform_name
from playtuned.domain.models import LibrarySnapshot
from playtuned.ui.shell import build_shell
from playtuned.ui.theme import APP_TITLE, app_theme
from playtuned.ui.views.splash import splash_view

log = logging.getLogger(__name__)

WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 780


async def build_app(page: ft.Page) -> None:
    """Arranque: splash mientras se resuelve el entorno, después el shell."""
    _configure_page(page)
    _render(page, splash_view("Detectando el entorno…"))

    paths, settings = await asyncio.to_thread(_load_environment)
    log.info("entorno listo: os=%s db=%s", platform_name(), paths.database)

    _render(page, splash_view("Leyendo la biblioteca…", _splash_detail(paths, settings)))

    # Cuando exista el escáner, acá corre la indexación en background.
    snapshot = await asyncio.to_thread(demo_snapshot)

    _render(
        page,
        build_shell(snapshot, status=_status_text(snapshot), volume=settings.volume),
    )


def _render(page: ft.Page, control: ft.Control) -> None:
    """Reemplaza el contenido de la página y lo publica de una sola vez."""
    page.controls.clear()
    page.add(ft.SafeArea(expand=True, content=control))
    page.update()


def _configure_page(page: ft.Page) -> None:
    page.title = APP_TITLE
    page.theme = app_theme()
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    window = getattr(page, "window", None)
    if window is not None:
        window.width = WINDOW_WIDTH
        window.height = WINDOW_HEIGHT


def _load_environment() -> tuple[AppPaths, Settings]:
    """Trabajo bloqueante: corre en un hilo, nunca en el event loop."""
    paths = AppPaths.for_user().ensure()
    fallback = default_settings(music_dir())

    if not paths.settings_file.exists():
        save_settings(fallback, paths.settings_file)
        return paths, fallback

    return paths, load_settings(paths.settings_file, fallback)


def _splash_detail(paths: AppPaths, settings: Settings) -> str:
    roots = ", ".join(str(root) for root in settings.music_roots)
    return f"{platform_name()} · {roots} · {paths.database}"


def _status_text(snapshot: LibrarySnapshot) -> str:
    return (
        f"{len(snapshot.albums)} álbumes · {len(snapshot.artists)} artistas · "
        f"{len(snapshot.tracks)} canciones · datos de demostración"
    )
