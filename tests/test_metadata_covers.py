"""Extracción de portadas embebidas, sin depender de archivos reales."""

from __future__ import annotations

import base64
from types import SimpleNamespace
from typing import Any

import pytest

from playtuned.adapters.metadata import mutagen_reader
from playtuned.adapters.metadata.mutagen_reader import MutagenMetadataReader

_PICTURE = b"\xff\xd8\xff\xe0imagen"


class FakeAudio:
    def __init__(self, tags: Any, pictures: list[Any] | None = None) -> None:
        self.tags = tags
        self.pictures = pictures or []


def _reader(monkeypatch: pytest.MonkeyPatch, audio: FakeAudio | None) -> MutagenMetadataReader:
    monkeypatch.setattr(mutagen_reader.mutagen, "File", lambda _path: audio)
    return MutagenMetadataReader()


def _flac_block(data: bytes) -> bytes:
    mime = b"image/jpeg"
    description = b""
    return (
        (3).to_bytes(4, "big")
        + len(mime).to_bytes(4, "big")
        + mime
        + len(description).to_bytes(4, "big")
        + description
        + len(data).to_bytes(4, "big")
        + data
    )


def test_reads_an_id3_apic_frame(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    tags = {"APIC:": SimpleNamespace(data=_PICTURE), "TIT2": SimpleNamespace(data=b"x")}
    reader = _reader(monkeypatch, FakeAudio(tags))

    assert reader.cover(tmp_path / "a.mp3") == _PICTURE


def test_reads_an_mp4_covr_atom(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    reader = _reader(monkeypatch, FakeAudio({"covr": [_PICTURE]}))

    assert reader.cover(tmp_path / "a.m4a") == _PICTURE


def test_reads_flac_pictures(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    audio = FakeAudio({}, pictures=[SimpleNamespace(data=_PICTURE)])
    reader = _reader(monkeypatch, audio)

    assert reader.cover(tmp_path / "a.flac") == _PICTURE


def test_reads_an_ogg_vorbis_picture_block(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    encoded = base64.b64encode(_flac_block(_PICTURE)).decode("ascii")
    reader = _reader(monkeypatch, FakeAudio({"metadata_block_picture": [encoded]}))

    assert reader.cover(tmp_path / "a.ogg") == _PICTURE


def test_returns_none_when_there_is_no_art(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    reader = _reader(monkeypatch, FakeAudio({"TIT2": SimpleNamespace(data=b"x")}))

    assert reader.cover(tmp_path / "a.mp3") is None


def test_returns_none_when_the_file_has_no_tags(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    reader = _reader(monkeypatch, FakeAudio(None))

    assert reader.cover(tmp_path / "a.mp3") is None


def test_returns_none_when_mutagen_explodes(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    def explode(_path: object) -> None:
        raise RuntimeError("archivo roto")

    monkeypatch.setattr(mutagen_reader.mutagen, "File", explode)

    assert MutagenMetadataReader().cover(tmp_path / "roto.mp3") is None


def test_returns_none_for_a_truncated_flac_block(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    encoded = base64.b64encode(b"\x00\x00").decode("ascii")
    reader = _reader(monkeypatch, FakeAudio({"metadata_block_picture": [encoded]}))

    assert reader.cover(tmp_path / "a.ogg") is None
