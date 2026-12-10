"""Panel de configuración: estructura y borrador, sin abrir ventana."""

from __future__ import annotations

from pathlib import Path

import flet as ft

from playtuned.bootstrap.settings import Settings
from playtuned.ui.theme import THEME_SEEDS
from playtuned.ui.widgets.settings_panel import SettingsPanel


def _panel() -> SettingsPanel:
    return SettingsPanel(
        on_close=lambda: None,
        on_save=lambda: None,
        on_browse=lambda _add: None,
        on_rescan=lambda: None,
        on_preview=lambda _mode, _seed: None,
    )


def _walk(control: ft.Control):
    yield control
    controls = getattr(control, "controls", None)
    if isinstance(controls, list):
        for child in controls:
            yield from _walk(child)
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        yield from _walk(content)


def _keys(control: ft.Control) -> set[str]:
    return {str(c.key) for c in _walk(control) if getattr(c, "key", None) is not None}


def test_panel_has_backdrop_and_close_controls() -> None:
    keys = _keys(_panel())

    for expected in (
        "settings-backdrop",
        "settings-panel",
        "settings-close",
        "settings-cancel",
        "settings-save",
        "settings-add-root",
        "settings-browse",
        "settings-rescan",
        "settings-root-input",
        "settings-theme-mode",
    ):
        assert expected in keys


def test_panel_has_two_tabs_the_theme_and_globals() -> None:
    panel = _panel()
    tabs = next(c for c in _walk(panel) if getattr(c, "key", None) == "settings-tabs")

    assert isinstance(tabs, ft.Tabs)
    assert tabs.length == 2
    bar, _view = tabs.content.controls
    assert [tab.label for tab in bar.tabs] == ["Tema", "Globales"]


def test_every_theme_seed_has_a_chip() -> None:
    keys = _keys(_panel())

    for seed in THEME_SEEDS:
        assert f"settings-seed-{seed.lstrip('#')}" in keys


def test_load_fills_draft_from_settings() -> None:
    panel = _panel()
    panel.load(
        Settings(
            music_roots=(Path("/mnt/a"), Path("/mnt/b")),
            theme_mode="light",
            theme_seed=THEME_SEEDS[2],
        )
    )

    roots, mode, seed = panel.draft
    assert roots == ("/mnt/a", "/mnt/b")
    assert mode == "light"
    assert seed == THEME_SEEDS[2]

    keys = _keys(panel)
    assert "settings-root-0" in keys
    assert "settings-root-1" in keys
    assert "settings-remove-root-1" in keys


def test_add_root_appends_and_ignores_duplicates() -> None:
    panel = _panel()
    panel.load(Settings(music_roots=(Path("/mnt/a"),)))

    panel.add_root("/mnt/b")
    panel.add_root("/mnt/b")
    panel.add_root("   ")

    assert panel.draft[0] == ("/mnt/a", "/mnt/b")


def test_remove_root_drops_the_item() -> None:
    panel = _panel()
    panel.load(Settings(music_roots=(Path("/mnt/a"), Path("/mnt/b"))))

    panel.remove_root(0)

    assert panel.draft[0] == ("/mnt/b",)
    assert "settings-root-1" not in _keys(panel)
