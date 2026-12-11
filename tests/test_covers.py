"""Portadas: nombres deterministas, caché en disco y decisión de extraer."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image

from playtuned.adapters.covers import file_store
from playtuned.adapters.covers.file_store import FileCoverStore, cover_filename
from playtuned.application.covers import CoverCollector
from playtuned.domain.events import AlbumIndexed
from playtuned.domain.models import AlbumSummary, AudioMetadata, CoverlessAlbum


@pytest.fixture
def store(tmp_path: Path) -> FileCoverStore:
    return FileCoverStore(tmp_path / "covers")


def _image(size: tuple[int, int] = (640, 480), mode: str = "RGB") -> bytes:
    color = (0, 0, 0, 0) if mode == "RGBA" else (200, 30, 40)
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def _metadata(artist: str | None = "Artista", album: str | None = "Álbum") -> AudioMetadata:
    return AudioMetadata(
        path="/música/a.mp3",
        title="Tema",
        artist=artist,
        album=album,
        year=2020,
        genre=None,
        track_no=1,
        disc_no=1,
        duration_ms=180_000,
        mtime_ns=1,
        size_bytes=1,
    )


# ------------------------------------------------------------------ nombres


def test_cover_filename_is_stable_and_readable() -> None:
    first = cover_filename("Café Tacvba", "Ré")
    second = cover_filename("Café Tacvba", "Ré")

    assert first == second
    assert first.startswith("cafe-tacvba-re-")
    assert first.endswith(".jpg")


def test_cover_filename_separates_artists_and_albums() -> None:
    assert cover_filename("AC/DC", "Back in Black") != cover_filename("ACDC", "Back in Black")
    assert cover_filename("A", "Uno") != cover_filename("A", "Dos")


def test_cover_filename_stays_short_for_long_titles() -> None:
    name = cover_filename("A" * 300, "B" * 300)

    assert len(name) < 120


# -------------------------------------------------------------------- caché


def test_store_writes_a_300_square_jpeg(store: FileCoverStore) -> None:
    path = store.store("Artista", "Álbum", _image((640, 480)))

    assert path is not None
    with Image.open(path) as cover:
        assert cover.size == (300, 300)
        assert cover.format == "JPEG"


def test_store_reuses_an_existing_cover(
    store: FileCoverStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = store.store("Artista", "Álbum", _image())

    def boom(*_args: object) -> None:
        raise AssertionError("no debía volver a achicar una portada cacheada")

    monkeypatch.setattr(file_store, "_square_jpeg", boom)

    assert store.store("Artista", "Álbum", _image((10, 10))) == path
    assert store.cached("Artista", "Álbum") == path


def test_store_ignores_a_corrupt_image(store: FileCoverStore) -> None:
    assert store.store("Artista", "Álbum", b"no soy una imagen") is None
    assert store.cached("Artista", "Álbum") is None
    assert not list(Path(store._root).glob("*.tmp"))  # no quedan temporales


def test_store_puts_transparent_covers_over_white(store: FileCoverStore) -> None:
    path = store.store("Artista", "Álbum", _image(mode="RGBA"))

    assert path is not None
    with Image.open(path) as cover:
        assert cover.convert("RGB").getpixel((0, 0))[0] > 200


# ---------------------------------------------------------------- collector


class FakeMetadata:
    def __init__(self, image: bytes | None) -> None:
        self.image = image
        self.calls: list[Path] = []

    def cover(self, path: Path) -> bytes | None:
        self.calls.append(path)
        return self.image


class FakeStore:
    def __init__(self, cached: str | None = None) -> None:
        self.cached_value = cached
        self.stored: list[tuple[str, str, bytes]] = []

    def cached(self, artist: str, album: str) -> str | None:
        return self.cached_value

    def store(self, artist: str, album: str, image: bytes) -> str | None:
        self.stored.append((artist, album, image))
        return f"/caché/{artist}-{album}.jpg"


class FakeLibrary:
    def __init__(self, missing: tuple[CoverlessAlbum, ...] = ()) -> None:
        self.missing = missing
        self.covers: dict[int, str] = {}
        self.checked: list[int] = []

    def albums_without_cover(self) -> tuple[CoverlessAlbum, ...]:
        return self.missing

    def set_cover(self, album_id: int, cover_path: str) -> AlbumSummary:
        album = next(item for item in self.missing if item.id == album_id)
        self.covers[album_id] = cover_path
        return AlbumSummary(
            id=album.id,
            title=album.title,
            artist=album.artist,
            cover_path=cover_path,
        )

    def mark_cover_checked(self, album_id: int) -> None:
        self.checked.append(album_id)


def _collector(
    *,
    metadata: FakeMetadata | None = None,
    store: FakeStore | None = None,
    library: FakeLibrary | None = None,
    events: list | None = None,
) -> tuple[CoverCollector, FakeMetadata, FakeStore, FakeLibrary, list]:
    metadata = metadata or FakeMetadata(b"imagen")
    store = store or FakeStore()
    library = library or FakeLibrary()
    events = events if events is not None else []
    collector = CoverCollector(metadata=metadata, library=library, store=store, emit=events.append)
    return collector, metadata, store, library, events


def test_cached_cover_does_not_reopen_the_audio_file() -> None:
    collector, metadata, store, _, _ = _collector(store=FakeStore(cached="/caché/ya.jpg"))

    assert collector.for_metadata(_metadata()) == "/caché/ya.jpg"
    assert metadata.calls == []
    assert store.stored == []


def test_new_cover_is_extracted_once_and_stored() -> None:
    collector, metadata, store, _, _ = _collector()

    assert collector.for_metadata(_metadata()) == "/caché/Artista-Álbum.jpg"
    assert len(metadata.calls) == 1
    assert store.stored == [("Artista", "Álbum", b"imagen")]


def test_missing_tags_fall_back_to_the_same_identity_as_the_database() -> None:
    collector, _, store, _, _ = _collector()

    collector.for_metadata(_metadata(artist=None, album=None))  # type: ignore[arg-type]

    assert store.stored[0][:2] == ("Desconocido", "Sin álbum")


def test_backfill_stores_a_cover_and_announces_the_album() -> None:
    missing = (CoverlessAlbum(id=3, title="Viejo", artist="Artista", sample_path="/m/a.mp3"),)
    collector, metadata, store, library, events = _collector(library=FakeLibrary(missing))

    added = collector.backfill()

    assert added == 1
    assert library.covers == {3: "/caché/Artista-Viejo.jpg"}
    assert metadata.calls == [Path("/m/a.mp3")]
    assert isinstance(events[0], AlbumIndexed)
    assert events[0].album.cover_path == "/caché/Artista-Viejo.jpg"
    assert library.checked == []


def test_backfill_marks_an_album_without_art_to_stop_retrying() -> None:
    missing = (CoverlessAlbum(id=4, title="Sin arte", artist="Artista", sample_path="/m/b.mp3"),)
    collector, _, _, library, events = _collector(
        metadata=FakeMetadata(None), library=FakeLibrary(missing)
    )

    assert collector.backfill() == 0
    assert library.checked == [4]
    assert events == []


def test_backfill_uses_the_cache_before_opening_the_track() -> None:
    missing = (CoverlessAlbum(id=5, title="Con caché", artist="Artista", sample_path="/m/c.mp3"),)
    collector, metadata, _, library, _ = _collector(
        store=FakeStore(cached="/caché/ya.jpg"), library=FakeLibrary(missing)
    )

    assert collector.backfill() == 1
    assert metadata.calls == []
    assert library.covers == {5: "/caché/ya.jpg"}
