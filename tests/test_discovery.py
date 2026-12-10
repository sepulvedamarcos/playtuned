"""Descubrimiento de archivos: barato, silencioso con lo que no es audio."""

from __future__ import annotations

import os
import time
from pathlib import Path

from playtuned.application.discovery import AUDIO_EXTENSIONS, discover_audio_files


def _age(path: Path, seconds: int = 120) -> None:
    stamp = time.time() - seconds
    os.utime(path, (stamp, stamp))


def _touch(path: Path, content: bytes = b"") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def test_returns_empty_for_missing_root(tmp_path: Path) -> None:
    assert discover_audio_files(tmp_path / "no-existe") == []


def test_finds_only_audio_extensions(tmp_path: Path) -> None:
    _age(_touch(tmp_path / "a.mp3"))
    _age(_touch(tmp_path / "b.flac"))
    _age(_touch(tmp_path / "notas.txt"))

    found = {Path(item.path).name for item in discover_audio_files(tmp_path)}

    assert found == {"a.mp3", "b.flac"}
    assert ".mp3" in AUDIO_EXTENSIONS


def test_reports_the_fingerprint_used_to_skip_files(tmp_path: Path) -> None:
    path = _touch(tmp_path / "a.mp3", b"12345")
    _age(path)

    item = discover_audio_files(tmp_path)[0]

    assert item.size_bytes == 5
    assert item.mtime_ns == path.stat().st_mtime_ns


def test_recent_files_are_flagged_as_hot(tmp_path: Path) -> None:
    _touch(tmp_path / "recien-copiado.mp3")

    item = discover_audio_files(tmp_path)[0]

    assert item.is_hot is True


def test_old_files_are_not_hot(tmp_path: Path) -> None:
    _age(_touch(tmp_path / "viejo.mp3"))

    item = discover_audio_files(tmp_path)[0]

    assert item.is_hot is False


def test_walks_artists_and_tracks_in_natural_order(tmp_path: Path) -> None:
    # Sin orden natural, "10" quedaría antes que "2" y la biblioteca
    # aparecería desordenada mientras el barrido todavía corre.
    for name in ("Artista 10/02.mp3", "Artista 2/10.mp3", "Artista 2/2.mp3"):
        _age(_touch(tmp_path / name))

    found = [
        Path(item.path).relative_to(tmp_path).as_posix() for item in discover_audio_files(tmp_path)
    ]

    assert found == ["Artista 2/2.mp3", "Artista 2/10.mp3", "Artista 10/02.mp3"]


def test_skips_hidden_directories(tmp_path: Path) -> None:
    _age(_touch(tmp_path / "visible" / "a.mp3"))
    _age(_touch(tmp_path / ".oculto" / "b.mp3"))

    found = {Path(item.path).name for item in discover_audio_files(tmp_path)}

    assert found == {"a.mp3"}
