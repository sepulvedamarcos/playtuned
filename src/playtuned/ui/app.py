"""Composition root de la UI.

Es el único módulo que conoce todas las piezas: bootstrap, adaptadores, casos
de uso y vistas. Si mañana cambia SQLite por otra cosa, se toca acá y el resto
de la UI no se entera.
"""

from __future__ import annotations

import asyncio
import logging
import queue
import sqlite3
from collections.abc import Callable
from pathlib import Path

import flet as ft

from playtuned.adapters.sqlite.connection import connect
from playtuned.adapters.sqlite.library_repository import SqliteLibraryRepository
from playtuned.adapters.sqlite.schema import ensure_schema
from playtuned.bootstrap.paths import AppPaths
from playtuned.bootstrap.settings import (
    Settings,
    default_settings,
    load_settings,
    save_settings,
    with_roots,
    with_theme,
)
from playtuned.bootstrap.system import music_dir, platform_name
from playtuned.domain.models import LibrarySnapshot
from playtuned.ui.formatting import format_album_count, format_artist_count, format_track_count
from playtuned.ui.library_view import LibraryView
from playtuned.ui.shell import build_shell
from playtuned.ui.tasks import consume_events, scanner_loop
from playtuned.ui.theme import APP_TITLE, app_theme
from playtuned.ui.views.splash import splash_view
from playtuned.ui.widgets.settings_panel import SettingsPanel
from playtuned.ui.widgets.status_bar import set_status, status_bar

log = logging.getLogger(__name__)

WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 780

_THEME_MODES = {
    "system": ft.ThemeMode.SYSTEM,
    "dark": ft.ThemeMode.DARK,
    "light": ft.ThemeMode.LIGHT,
}


async def build_app(page: ft.Page) -> None:
    """Arranque: splash mientras se resuelve el entorno, después el shell."""
    _configure_page(page)
    _render(page, splash_view("Detectando el entorno…"))

    paths, settings = await asyncio.to_thread(_load_environment)
    _render(page, splash_view("Preparando la biblioteca…", _splash_detail(paths, settings)))
    _apply_theme(page, settings.theme_mode, settings.theme_seed)
    log.info("entorno listo: os=%s db=%s", platform_name(), paths.database)

    reader = await asyncio.to_thread(_open_reader, paths.database)
    repository = SqliteLibraryRepository(reader)
    snapshot = await asyncio.to_thread(repository.snapshot)

    settings_box: dict[str, Settings] = {"settings": settings}
    mailbox: queue.Queue = queue.Queue()
    wake = asyncio.Event()

    view = LibraryView()
    view.reload(snapshot)
    status = status_bar(
        _status_text(snapshot),
        busy=settings.rescan_on_start or snapshot.is_empty,
    )
    overlay = ft.Container(key="settings-overlay", expand=True, visible=False)

    panel_holder: dict[str, SettingsPanel | None] = {"panel": None}
    picker = ft.FilePicker()

    # ------------------------------------------------------------- callbacks

    def apply_preview(mode: str, seed: str) -> None:
        _apply_theme(page, mode, seed)

    def close_settings() -> None:
        panel_holder["panel"] = None
        overlay.content = None
        overlay.visible = False
        # Cancelar debe devolver el tema guardado, no dejar el preview puesto.
        current = settings_box["settings"]
        _apply_theme(page, current.theme_mode, current.theme_seed)

    def open_settings(_=None) -> None:
        panel = SettingsPanel(
            on_close=close_settings,
            on_save=save_draft,
            on_browse=open_picker,
            on_rescan=rescan_now,
            on_preview=apply_preview,
        )
        panel.load(settings_box["settings"])
        panel_holder["panel"] = panel
        overlay.content = panel
        overlay.visible = True
        page.update()

    def save_draft() -> None:
        panel = panel_holder["panel"]
        if panel is None:
            return
        roots, mode, seed = panel.draft
        updated = with_theme(
            with_roots(settings_box["settings"], tuple(Path(root) for root in roots)),
            mode=mode,
            seed=seed,
        )
        settings_box["settings"] = updated
        set_status(status, "Actualizando la biblioteca…", busy=True)
        page.run_task(_persist_and_close, updated)

    async def _persist_and_close(updated: Settings) -> None:
        await asyncio.to_thread(save_settings, updated, paths.settings_file)
        wake.set()
        close_settings()

    def open_picker(add: Callable[[str], None]) -> None:
        page.run_task(_pick_directory, picker, add)

    def rescan_now() -> None:
        wake.set()
        set_status(status, "Barrido solicitado…", busy=True)
        page.update()

    def show_queue(_=None) -> None:
        page.show_dialog(
            ft.SnackBar(ft.Text("Las listas de reproducción llegan en la próxima etapa."))
        )

    # ---------------------------------------------------------------- layout

    shell = build_shell(
        tabs=view.tabs,
        status=status,
        volume=settings.volume,
        on_settings=open_settings,
        on_queue=show_queue,
    )
    _render(page, ft.Stack(key="app-root", expand=True, controls=[shell, overlay]))
    page.services.append(picker)
    page.update()

    # ------------------------------------------------------------ background

    scanner = page.run_task(
        scanner_loop,
        database=paths.database,
        covers_dir=paths.covers_dir,
        roots=lambda: settings_box["settings"].music_roots,
        interval_s=settings_box["settings"].rescan_interval_s,
        mailbox=mailbox,
        wake=wake,
        start_scan=settings_box["settings"].rescan_on_start,
    )
    consumer = page.run_task(
        consume_events,
        page=page,
        mailbox=mailbox,
        view=view,
        status=status,
        read_snapshot=repository.snapshot,
    )

    def shutdown(_=None) -> None:
        scanner.cancel()
        consumer.cancel()

    page.on_close = shutdown


async def _pick_directory(picker: ft.FilePicker, add: Callable[[str], None]) -> None:
    path = await picker.get_directory_path(dialog_title="Elegir carpeta de música")
    if path:
        add(path)
        picker.page.update()


def _render(page: ft.Page, control: ft.Control) -> None:
    """Reemplaza el contenido de la página y lo publica de una sola vez."""
    page.controls.clear()
    page.add(ft.SafeArea(expand=True, content=control))
    page.update()


def _configure_page(page: ft.Page) -> None:
    page.title = APP_TITLE
    page.padding = 0

    window = getattr(page, "window", None)
    if window is not None:
        window.width = WINDOW_WIDTH
        window.height = WINDOW_HEIGHT


def _apply_theme(page: ft.Page, mode: str, seed: str) -> None:
    page.theme = app_theme(seed)
    page.theme_mode = _THEME_MODES.get(mode, ft.ThemeMode.DARK)
    page.update()


def _load_environment() -> tuple[AppPaths, Settings]:
    """Trabajo bloqueante: corre en un hilo, nunca en el event loop."""
    paths = AppPaths.for_user().ensure()
    fallback = default_settings(music_dir())

    if not paths.settings_file.exists():
        save_settings(fallback, paths.settings_file)
        return paths, fallback

    return paths, load_settings(paths.settings_file, fallback)


def _open_reader(database: Path) -> sqlite3.Connection:
    """Conexión de lectura para la UI (ver `connect` para el porqué)."""
    connection = connect(database, check_same_thread=False)
    ensure_schema(connection)
    return connection


def _splash_detail(paths: AppPaths, settings: Settings) -> str:
    roots = ", ".join(str(root) for root in settings.music_roots)
    return f"{platform_name()} · {roots} · {paths.database}"


def _status_text(snapshot: LibrarySnapshot) -> str:
    if snapshot.is_empty:
        return "Indexando la biblioteca…"
    return (
        f"{format_track_count(len(snapshot.tracks))} · "
        f"{format_album_count(len(snapshot.albums))} · "
        f"{format_artist_count(len(snapshot.artists))}"
    )
