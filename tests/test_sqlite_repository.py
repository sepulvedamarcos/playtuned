"""Adaptador SQLite: idempotencia, poda y borrado en cascada."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from playtuned.adapters.sqlite.connection import connect
from playtuned.adapters.sqlite.library_repository import (
    UNKNOWN_ALBUM,
    UNKNOWN_ARTIST,
    SqliteLibraryRepository,
)
from playtuned.adapters.sqlite.schema import SCHEMA_VERSION, ensure_schema, schema_version
from playtuned.domain.models import AudioMetadata


@pytest.fixture
def repo() -> Iterator[SqliteLibraryRepository]:
    connection = connect(":memory:")
    ensure_schema(connection)
    yield SqliteLibraryRepository(connection)
    connection.close()


def _metadata(
    path: str,
    *,
    title: str = "Tema",
    artist: str | None = "Artista",
    album: str | None = "Álbum",
    year: int | None = 2020,
    track_no: int = 1,
    mtime_ns: int = 1_000,
    size_bytes: int = 100,
) -> AudioMetadata:
    return AudioMetadata(
        path=path,
        title=title,
        artist=artist,
        album=album,
        year=year,
        genre=None,
        track_no=track_no,
        disc_no=1,
        duration_ms=180_000,
        mtime_ns=mtime_ns,
        size_bytes=size_bytes,
    )


def test_schema_version_is_recorded(repo: SqliteLibraryRepository) -> None:
    assert schema_version(repo.connection) == SCHEMA_VERSION


def test_ensure_schema_is_idempotent() -> None:
    connection = connect(":memory:")
    ensure_schema(connection)
    ensure_schema(connection)
    assert schema_version(connection) == SCHEMA_VERSION
    connection.close()


def test_ensure_schema_migrates_an_albums_table_without_cover_checked() -> None:
    connection = connect(":memory:")
    connection.executescript(
        """
        CREATE TABLE albums (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            title           TEXT NOT NULL,
            year            INTEGER,
            album_artist_id INTEGER NOT NULL REFERENCES artists(id) ON DELETE RESTRICT,
            cover_path      TEXT
        );
        """
    )

    ensure_schema(connection)

    columns = {row[1] for row in connection.execute("PRAGMA table_info(albums)")}
    assert "cover_checked" in columns
    assert schema_version(connection) == SCHEMA_VERSION
    connection.close()


def test_upsert_creates_track_and_album(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    result = repo.upsert(_metadata("/música/a.mp3"), root)

    assert result.track.title == "Tema"
    assert result.album.title == "Álbum"
    assert result.album_is_new is True
    assert len(repo.snapshot().tracks) == 1


def test_upsert_same_path_updates_instead_of_duplicating(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3", title="Viejo"), root)
    result = repo.upsert(_metadata("/música/a.mp3", title="Nuevo", mtime_ns=2_000), root)

    snapshot = repo.snapshot()
    assert len(snapshot.tracks) == 1
    assert snapshot.tracks[0].title == "Nuevo"
    assert result.album_is_new is False


def test_second_track_of_same_album_is_not_new(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root)
    second = repo.upsert(_metadata("/música/b.mp3", track_no=2), root)

    assert second.album_is_new is False
    assert second.album.track_count == 2


def test_prune_removes_tracks_missing_from_disk(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root)
    repo.upsert(_metadata("/música/b.mp3", track_no=2), root)

    removed = repo.prune(root, {"/música/a.mp3"})

    assert removed == 1
    assert [track.path for track in repo.snapshot().tracks] == ["/música/a.mp3"]


def test_prune_cleans_orphan_album_and_artist() -> None:
    connection = connect(":memory:")
    ensure_schema(connection)
    repo = SqliteLibraryRepository(connection)
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root)

    repo.prune(root, set())

    assert connection.execute("SELECT COUNT(*) FROM albums").fetchone()[0] == 0
    assert connection.execute("SELECT COUNT(*) FROM artists").fetchone()[0] == 0
    connection.close()


def test_retain_roots_drops_unconfigured_roots(repo: SqliteLibraryRepository) -> None:
    kept = repo.ensure_root(Path("/música"))
    dropped = repo.ensure_root(Path("/otros"))
    repo.upsert(_metadata("/música/a.mp3"), kept)
    repo.upsert(_metadata("/otros/b.mp3"), dropped)

    removed = repo.retain_roots({"/música"})

    assert removed == 1
    assert [track.path for track in repo.snapshot().tracks] == ["/música/a.mp3"]


def test_retain_roots_refuses_to_wipe_everything(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root)

    assert repo.retain_roots(set()) == 0
    assert len(repo.snapshot().tracks) == 1


def test_missing_tags_fall_back_to_placeholders(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    result = repo.upsert(_metadata("/música/a.mp3", artist=None, album=None, year=None), root)

    assert result.track.artist == UNKNOWN_ARTIST
    assert result.track.album == UNKNOWN_ALBUM
    assert result.album.year is None


def test_year_is_backfilled_when_a_later_track_brings_it(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3", year=None), root)
    result = repo.upsert(_metadata("/música/b.mp3", year=1999, track_no=2), root)

    assert result.album.year == 1999


def test_snapshot_groups_albums_by_year(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3", album="A", year=1999), root)
    repo.upsert(_metadata("/música/b.mp3", album="B", year=2005), root)

    years = [group.year for group in repo.snapshot().years]
    assert years == [1999, 2005]


def test_upsert_stores_the_cover_of_a_new_album(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    result = repo.upsert(_metadata("/música/a.mp3"), root, cover_path="/caché/a.jpg")

    assert result.album.cover_path == "/caché/a.jpg"
    assert repo.albums_without_cover() == ()


def test_a_new_track_cannot_clear_an_existing_cover(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root, cover_path="/caché/a.jpg")
    second = repo.upsert(_metadata("/música/b.mp3", track_no=2), root)

    assert second.album.cover_path == "/caché/a.jpg"


def test_albums_without_cover_uses_the_first_track_as_sample(
    repo: SqliteLibraryRepository,
) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/02.mp3", track_no=2), root)
    repo.upsert(_metadata("/música/01.mp3", track_no=1), root)

    missing = repo.albums_without_cover()

    assert [album.sample_path for album in missing] == ["/música/01.mp3"]
    assert missing[0].artist == "Artista"
    assert missing[0].title == "Álbum"


def test_set_cover_updates_the_album_and_stops_listing_it(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root)
    album = repo.snapshot().albums[0]

    summary = repo.set_cover(album.id, "/caché/x.jpg")

    assert summary.cover_path == "/caché/x.jpg"
    assert repo.albums_without_cover() == ()


def test_mark_cover_checked_removes_it_from_the_pending_list(
    repo: SqliteLibraryRepository,
) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3"), root)
    album = repo.snapshot().albums[0]

    repo.mark_cover_checked(album.id)

    assert repo.albums_without_cover() == ()


def test_known_reports_the_fingerprint_used_by_the_scanner(repo: SqliteLibraryRepository) -> None:
    root = repo.ensure_root(Path("/música"))
    repo.upsert(_metadata("/música/a.mp3", mtime_ns=777, size_bytes=42), root)

    assert repo.known(root) == {"/música/a.mp3": (777, 42)}
