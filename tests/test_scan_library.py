"""Caso de uso de escaneo sobre un adaptador SQLite real y tags falsos."""

from __future__ import annotations

import io
import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from PIL import Image

from playtuned.adapters.covers.file_store import FileCoverStore
from playtuned.adapters.sqlite.connection import connect
from playtuned.adapters.sqlite.library_repository import SqliteLibraryRepository
from playtuned.adapters.sqlite.schema import ensure_schema
from playtuned.application.scan_library import ScanLibrary
from playtuned.domain.events import (
    AlbumIndexed,
    ArtistIndexed,
    LibraryEvent,
    ScanFinished,
    ScanStarted,
    TrackIndexed,
)
from playtuned.domain.models import AudioMetadata


class FakeReader:
    """Lee el `stat` real y devuelve tags inventados pero estables."""

    def read(self, path: Path) -> AudioMetadata | None:
        try:
            stats = path.stat()
        except OSError:
            return None
        return AudioMetadata(
            path=str(path),
            title=path.stem,
            artist="Artista",
            album="Álbum",
            year=2020,
            genre=None,
            track_no=int(path.stem),
            disc_no=1,
            duration_ms=120_000,
            mtime_ns=stats.st_mtime_ns,
            size_bytes=stats.st_size,
        )


@pytest.fixture
def environment(
    tmp_path: Path,
) -> Iterator[tuple[Path, SqliteLibraryRepository, list[LibraryEvent], ScanLibrary]]:
    connection = connect(":memory:")
    ensure_schema(connection)
    repository = SqliteLibraryRepository(connection)
    events: list[LibraryEvent] = []
    scanner = ScanLibrary(FakeReader(), repository, events.append)

    yield tmp_path, repository, events, scanner

    connection.close()


def _audio_file(root: Path, name: str) -> Path:
    path = root / name
    path.write_bytes(b"audio")
    stamp = time.time() - 120
    os.utime(path, (stamp, stamp))
    return path


def test_first_scan_indexes_everything(environment) -> None:
    root, repository, events, scanner = environment
    _audio_file(root, "01.mp3")
    _audio_file(root, "02.mp3")

    summary = scanner.run(root)

    assert (summary.added, summary.updated, summary.removed, summary.failed) == (2, 0, 0, 0)
    assert len(repository.snapshot().tracks) == 2
    assert any(isinstance(event, ScanStarted) for event in events)
    assert sum(isinstance(event, TrackIndexed) for event in events) == 2
    assert sum(isinstance(event, AlbumIndexed) for event in events) == 1
    assert isinstance(events[-1], ScanFinished)


def test_artist_is_announced_once_so_the_tab_fills_while_scanning(environment) -> None:
    root, _repository, events, scanner = environment
    _audio_file(root, "01.mp3")
    _audio_file(root, "02.mp3")

    scanner.run(root)

    artists = [event.artist.name for event in events if isinstance(event, ArtistIndexed)]
    assert artists == ["Artista"]


def test_second_scan_skips_unchanged_files(environment) -> None:
    root, _repository, _events, scanner = environment
    _audio_file(root, "01.mp3")
    scanner.run(root)

    summary = scanner.run(root)

    assert (summary.added, summary.updated, summary.removed) == (0, 0, 0)


def test_modified_file_is_updated(environment) -> None:
    root, repository, _events, scanner = environment
    path = _audio_file(root, "01.mp3")
    scanner.run(root)

    path.write_bytes(b"audio mas largo")
    stamp = time.time() - 60
    os.utime(path, (stamp, stamp))

    summary = scanner.run(root)

    assert summary.updated == 1
    assert len(repository.snapshot().tracks) == 1


def test_deleted_file_is_removed(environment) -> None:
    root, repository, _events, scanner = environment
    path = _audio_file(root, "01.mp3")
    _audio_file(root, "02.mp3")
    scanner.run(root)

    path.unlink()
    summary = scanner.run(root)

    assert summary.removed == 1
    assert [track.title for track in repository.snapshot().tracks] == ["02"]


def test_hot_file_is_postponed_to_the_next_sweep(environment) -> None:
    root, repository, _events, scanner = environment
    (root / "01.mp3").write_bytes(b"a medio copiar")

    summary = scanner.run(root)

    assert summary.added == 0
    assert repository.snapshot().tracks == ()


# ------------------------------------------------------------------ portadas


class CoverReader(FakeReader):
    """Igual que `FakeReader` pero devuelve una imagen embebida."""

    def __init__(self, image: bytes | None) -> None:
        self.image = image
        self.extractions = 0

    def cover(self, path: Path) -> bytes | None:
        self.extractions += 1
        return self.image


def _image_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (10, 20, 30)).save(buffer, format="PNG")
    return buffer.getvalue()


def _cover_scanner(
    root: Path, reader: CoverReader
) -> tuple[SqliteLibraryRepository, list[LibraryEvent], ScanLibrary, FileCoverStore]:
    connection = connect(":memory:")
    ensure_schema(connection)
    repository = SqliteLibraryRepository(connection)
    events: list[LibraryEvent] = []
    store = FileCoverStore(root / "covers")
    scanner = ScanLibrary(reader, repository, events.append, covers=store)
    return repository, events, scanner, store


def test_two_tracks_of_the_same_album_extract_one_cover(tmp_path: Path) -> None:
    reader = CoverReader(_image_bytes())
    repository, events, scanner, _ = _cover_scanner(tmp_path, reader)
    _audio_file(tmp_path, "01.mp3")
    _audio_file(tmp_path, "02.mp3")

    summary = scanner.run(tmp_path)

    album = repository.snapshot().albums[0]
    assert album.cover_path is not None
    assert Path(album.cover_path).is_file()
    assert reader.extractions == 1
    assert summary.covers == 0
    assert isinstance(events[-1], ScanFinished)
    assert events[-1].covers == 0


def test_backfill_covers_albums_indexed_before_the_feature(tmp_path: Path) -> None:
    reader = CoverReader(_image_bytes())
    repository, events, scanner, _ = _cover_scanner(tmp_path, reader)
    file = _audio_file(tmp_path, "01.mp3")
    root_id = repository.ensure_root(tmp_path)
    repository.upsert(reader.read(file), root_id)  # type: ignore[arg-type]

    summary = scanner.run(tmp_path)

    album = repository.snapshot().albums[0]
    assert summary.covers == 1
    assert album.cover_path is not None
    assert any(isinstance(event, AlbumIndexed) for event in events)


def test_albums_without_art_are_checked_only_once(tmp_path: Path) -> None:
    reader = CoverReader(None)
    repository, _, scanner, _ = _cover_scanner(tmp_path, reader)
    _audio_file(tmp_path, "01.mp3")

    scanner.run(tmp_path)
    extractions = reader.extractions

    summary = scanner.run(tmp_path)

    assert summary.covers == 0
    assert reader.extractions == extractions
    assert repository.snapshot().albums[0].cover_path is None
