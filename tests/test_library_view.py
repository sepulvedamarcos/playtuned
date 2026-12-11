"""La vista incremental: placeholders, orden y deduplicación."""

from __future__ import annotations

import flet as ft

from playtuned.domain.models import (
    AlbumSummary,
    ArtistSummary,
    LibrarySnapshot,
    TrackSummary,
    YearGroup,
)
from playtuned.ui.library_view import LibraryView


def _track(track_id: int) -> TrackSummary:
    return TrackSummary(
        id=track_id,
        title=f"Pista {track_id}",
        artist="Artista",
        album="Álbum",
        duration_ms=180_000,
        path=f"/m/{track_id}.mp3",
        track_no=track_id,
        album_id=1,
    )


def _album(album_id: int, year: int | None = 2020, cover_path: str | None = None) -> AlbumSummary:
    return AlbumSummary(
        id=album_id,
        title=f"Álbum {album_id}",
        artist="Artista",
        year=year,
        cover_path=cover_path,
        track_count=1,
    )


def test_empty_view_shows_placeholders() -> None:
    view = LibraryView()

    assert len(view.artists_grid.controls) == 1
    assert len(view.albums_grid.controls) == 1
    assert len(view.tracks_list.controls) == 1
    assert len(view.years_list.controls) == 1
    assert view.tracks_list.controls[0].key == "tracks-empty"


def test_first_track_replaces_the_placeholder() -> None:
    view = LibraryView()
    assert view.add_track(_track(1)) is True

    assert len(view.tracks_list.controls) == 1
    assert view.tracks_list.controls[0].key == "track-1"


def test_duplicate_track_is_ignored() -> None:
    view = LibraryView()
    view.add_track(_track(1))

    assert view.add_track(_track(1)) is False
    assert len(view.tracks_list.controls) == 1


def test_each_collection_grows_independently() -> None:
    view = LibraryView()
    view.add_artist(ArtistSummary(id=1, name="A"))
    view.add_album(_album(1))
    view.add_track(_track(1))

    assert view.artists_grid.controls[0].key == "artist-1"
    assert view.albums_grid.controls[0].key == "album-1"
    assert view.tracks_list.controls[0].key == "track-1"


def test_an_arriving_cover_replaces_the_existing_album_card() -> None:
    view = LibraryView()
    view.add_album(_album(1))

    view.add_album(_album(1, cover_path="/caché/a.jpg"))

    assert len(view.albums_grid.controls) == 1
    card = view.albums_grid.controls[0]
    cover = card.content.controls[0]
    assert isinstance(cover, ft.Image)
    assert cover.src == "/caché/a.jpg"


def test_reload_replaces_incremental_state() -> None:
    view = LibraryView()
    view.add_track(_track(1))

    snapshot = LibrarySnapshot(
        tracks=(_track(2), _track(3)),
        albums=(_album(9),),
        artists=(ArtistSummary(id=9, name="Otro"),),
        years=(YearGroup(year=2020, albums=(_album(9),)),),
    )
    view.reload(snapshot)

    track_keys = [c.key for c in view.tracks_list.controls]
    assert track_keys == ["track-2", "track-3"]
    assert view.albums_grid.controls[0].key == "album-9"
    assert view.years_list.controls[0].key == "year-2020"


def test_reload_to_empty_restores_placeholders() -> None:
    view = LibraryView()
    view.add_track(_track(1))
    view.reload(LibrarySnapshot())

    assert len(view.tracks_list.controls) == 1
    assert isinstance(view.tracks_list.controls[0], ft.Text)
