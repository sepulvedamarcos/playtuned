"""Consumidor de eventos: lotes, vista incremental y recarga final."""

from __future__ import annotations

import queue

from playtuned.domain.events import (
    AlbumIndexed,
    ArtistIndexed,
    ScanFinished,
    ScanProgress,
    ScanStarted,
    TrackIndexed,
)
from playtuned.domain.models import AlbumSummary, ArtistSummary, LibrarySnapshot, TrackSummary
from playtuned.ui.library_view import LibraryView
from playtuned.ui.tasks import _apply, _drain
from playtuned.ui.widgets.status_bar import status_bar


class FakePage:
    def __init__(self) -> None:
        self.updates = 0

    def update(self) -> None:
        self.updates += 1


def _track(track_id: int) -> TrackSummary:
    return TrackSummary(
        id=track_id,
        title=f"Pista {track_id}",
        artist="Artista",
        album="Álbum",
        duration_ms=1000,
        path=f"/m/{track_id}.mp3",
        track_no=track_id,
        album_id=1,
    )


def _album(album_id: int) -> AlbumSummary:
    return AlbumSummary(id=album_id, title="Álbum", artist="Artista", track_count=1)


def test_drain_empties_the_mailbox_in_order() -> None:
    mailbox: queue.Queue = queue.Queue()
    mailbox.put(ScanStarted(root="/m", total_files=2))
    mailbox.put(ScanStarted(root="/otro", total_files=3))

    batch = _drain(mailbox)

    assert [event.root for event in batch] == ["/m", "/otro"]
    assert mailbox.empty()


async def test_apply_does_one_update_per_batch() -> None:
    page = FakePage()
    view = LibraryView()
    status = status_bar("")
    snapshot = LibrarySnapshot(
        tracks=(_track(1),),
        albums=(_album(1),),
        artists=(ArtistSummary(id=1, name="Artista"),),
    )

    batch = [
        ScanStarted(root="/música", total_files=1),
        ScanProgress(processed=1, total=1),
        TrackIndexed(track=_track(1)),
        AlbumIndexed(album=_album(1)),
        ScanFinished(added=1, updated=0, removed=0, failed=0, duration_s=0.8),
    ]

    await _apply(page, batch, view, status, lambda: snapshot)

    assert page.updates == 1
    assert view.tracks_list.controls[0].key == "track-1"


async def test_artist_events_fill_the_artists_tab_incrementally() -> None:
    page = FakePage()
    view = LibraryView()
    status = status_bar("")

    batch = [
        ArtistIndexed(artist=ArtistSummary(id=7, name="Nueva")),
    ]

    await _apply(page, batch, view, status, lambda: LibrarySnapshot())

    assert view.artists_grid.controls[0].key == "artist-7"
    assert page.updates == 1


async def test_finished_event_reloads_from_the_database() -> None:
    page = FakePage()
    view = LibraryView()
    view.add_track(_track(99))  # sobra: no está en la base
    status = status_bar("")

    snapshot = LibrarySnapshot(tracks=(_track(1),), albums=(), artists=())
    batch = [ScanFinished(added=0, updated=0, removed=1, failed=0, duration_s=0.8)]

    await _apply(page, batch, view, status, lambda: snapshot)

    assert [c.key for c in view.tracks_list.controls] == ["track-1"]
    status_text = next(c for c in status.content.controls if c.key == "status-text")
    assert "1 tema" in status_text.value


async def test_backfilled_covers_alone_trigger_the_final_reload() -> None:
    page = FakePage()
    view = LibraryView()
    view.add_track(_track(1))
    status = status_bar("")

    snapshot = LibrarySnapshot(tracks=(_track(2),))
    batch = [ScanFinished(added=0, updated=0, removed=0, failed=0, duration_s=0.8, covers=1)]

    await _apply(page, batch, view, status, lambda: snapshot)

    assert [control.key for control in view.tracks_list.controls] == ["track-2"]


async def test_unchanged_sweep_does_not_rebuild_the_view() -> None:
    page = FakePage()
    view = LibraryView()
    view.add_track(_track(1))
    status = status_bar("")
    before = view.tracks_list.controls[0]

    snapshot = LibrarySnapshot(tracks=(_track(1),))
    batch = [ScanFinished(added=0, updated=0, removed=0, failed=0, duration_s=0.8)]

    await _apply(page, batch, view, status, lambda: snapshot)

    assert view.tracks_list.controls[0] is before
    assert page.updates == 1
