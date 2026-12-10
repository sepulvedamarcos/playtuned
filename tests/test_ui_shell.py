"""El shell es un árbol de controles: se puede verificar sin abrir ventana.

Estos tests son la red de seguridad antes de mirar la app a ojo. Si algo se
rompe, falla acá y no en la cara del usuario.
"""

from __future__ import annotations

import flet as ft

from playtuned.adapters.library.demo_library import demo_snapshot
from playtuned.domain.models import LibrarySnapshot
from playtuned.ui.shell import build_shell
from playtuned.ui.views.library import TAB_LABELS, library_tabs
from playtuned.ui.widgets.status_bar import status_bar


def _children(control: ft.Control) -> list[ft.Control]:
    controls = getattr(control, "controls", None)
    if isinstance(controls, list):
        return controls
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        return [content]
    return []


def _walk(control: ft.Control):
    yield control
    for child in _children(control):
        yield from _walk(child)


def _keys(shell: ft.Control) -> set[str]:
    return {str(c.key) for c in _walk(shell) if getattr(c, "key", None) is not None}


def _find(shell: ft.Control, key: str) -> ft.Control:
    for control in _walk(shell):
        if getattr(control, "key", None) == key:
            return control
    raise AssertionError(f"no existe un control con key='{key}'")


def _shell(snapshot: LibrarySnapshot | None = None, *, status: str = ""):
    snapshot = snapshot or demo_snapshot()
    return build_shell(tabs=library_tabs(snapshot), status=status_bar(status))


def test_shell_has_audio_panel_tabs_and_status() -> None:
    shell = _shell(status="indexando")

    assert "app-shell" in _keys(shell)
    assert "np-play" in _keys(shell)
    assert "library-tabs" in _keys(shell)
    assert "status-text" in _keys(shell)


def test_tabs_cover_the_four_library_sections() -> None:
    tabs = _find(_shell(), "library-tabs")

    assert isinstance(tabs, ft.Tabs)
    assert tabs.length == len(TAB_LABELS)

    tab_bar, tab_view = tabs.content.controls
    assert [tab.label for tab in tab_bar.tabs] == list(TAB_LABELS)
    assert len(tab_view.controls) == len(TAB_LABELS)


def test_every_album_becomes_one_card() -> None:
    snapshot = demo_snapshot()
    shell = _shell(snapshot)

    album_keys = {key for key in _keys(shell) if key.startswith("album-")}
    assert len(album_keys) == len(snapshot.albums)


def test_every_track_becomes_one_row() -> None:
    snapshot = demo_snapshot()
    shell = _shell(snapshot)

    track_keys = {key for key in _keys(shell) if key.startswith("track-")}
    assert len(track_keys) == len(snapshot.tracks)


def test_empty_library_still_renders_with_placeholders() -> None:
    shell = _shell(LibrarySnapshot())

    albums_grid = _find(shell, "albums-grid")
    assert isinstance(albums_grid, ft.GridView)
    assert len(albums_grid.controls) == 1

    empty_label = albums_grid.controls[0]
    assert isinstance(empty_label, ft.Text)
    assert "Sin álbumes" in empty_label.value


def test_grid_builds_controls_on_demand() -> None:
    """Con 18k álbumes la UI sólo puede ser viable si no construye todo."""
    albums_grid = _find(_shell(), "albums-grid")

    assert isinstance(albums_grid, ft.GridView)
    assert albums_grid.build_controls_on_demand is True


def test_transport_and_settings_controls_are_present() -> None:
    keys = _keys(_shell())

    for expected in (
        "np-prev",
        "np-play",
        "np-next",
        "np-seek",
        "np-volume",
        "np-queue",
        "np-settings",
    ):
        assert expected in keys
