"""Tests de widgets y formateo: funciones puras, cero ventanas."""

from __future__ import annotations

import flet as ft
import pytest

from playtuned.domain.models import TrackSummary
from playtuned.ui.formatting import format_album_count, format_duration, format_track_count
from playtuned.ui.theme import cover_color
from playtuned.ui.widgets.now_playing_bar import now_playing_bar
from playtuned.ui.widgets.track_row import track_row


@pytest.mark.parametrize(
    ("milliseconds", "expected"),
    [
        (0, "0:00"),
        (999, "0:00"),
        (59_000, "0:59"),
        (60_000, "1:00"),
        (279_000, "4:39"),
        (-5_000, "0:00"),
    ],
)
def test_format_duration(milliseconds: int, expected: str) -> None:
    assert format_duration(milliseconds) == expected


def test_counts_are_singular_for_one() -> None:
    assert format_track_count(1) == "1 tema"
    assert format_track_count(0) == "0 temas"
    assert format_album_count(1) == "1 álbum"
    assert format_album_count(5) == "5 álbumes"


def test_cover_color_is_stable_between_calls() -> None:
    """Si usáramos hash() el color cambiaría en cada arranque."""
    assert cover_color("Primer Viaje") == cover_color("Primer Viaje")


def test_play_button_reflects_playback_state() -> None:
    playing = now_playing_bar(is_playing=True)
    paused = now_playing_bar(is_playing=False)

    assert _icon_of(playing, "np-play") == ft.Icons.PAUSE
    assert _icon_of(paused, "np-play") == ft.Icons.PLAY_ARROW


def test_track_row_shows_title_and_duration() -> None:
    track = TrackSummary(
        id=7,
        title="Adagio",
        artist="Marina Silva",
        album="Segunda Luna",
        duration_ms=279_000,
        path="/demo/07.mp3",
        track_no=3,
    )

    row = track_row(track)
    texts = [control.value for control in _walk(row) if isinstance(control, ft.Text)]

    assert "Adagio" in texts
    assert "4:39" in texts


def _walk(control: ft.Control):
    yield control
    for child in _children(control):
        yield from _walk(child)


def _children(control: ft.Control) -> list[ft.Control]:
    controls = getattr(control, "controls", None)
    if isinstance(controls, list):
        return controls
    content = getattr(control, "content", None)
    return [content] if isinstance(content, ft.Control) else []


def _icon_of(root: ft.Control, key: str) -> str:
    for control in _walk(root):
        if getattr(control, "key", None) == key and isinstance(control, ft.IconButton):
            return control.icon
    raise AssertionError(f"no existe un IconButton con key='{key}'")
