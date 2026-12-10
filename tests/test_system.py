"""Detección de la carpeta de música sin asumir el idioma del sistema."""

from __future__ import annotations

from pathlib import Path

from playtuned.bootstrap.system import music_dir, platform_name


def test_reads_localized_xdg_music_dir(tmp_path: Path, monkeypatch) -> None:
    """El caso real de esta máquina: ~/Música, no ~/Music."""
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))

    user_dirs = tmp_path / "user-dirs.dirs"
    user_dirs.write_text('XDG_MUSIC_DIR="$HOME/Música"\n', encoding="utf-8")

    assert music_dir(user_dirs) == home / "Música"


def test_ignores_commented_entries(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))

    user_dirs = tmp_path / "user-dirs.dirs"
    user_dirs.write_text('#XDG_MUSIC_DIR="$HOME/Música"\n', encoding="utf-8")

    assert music_dir(user_dirs) == home / "Music"


def test_falls_back_when_user_dirs_is_missing(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))

    assert music_dir(tmp_path / "no-existe") == home / "Music"


def test_platform_name_is_lowercase() -> None:
    assert platform_name() == platform_name().lower()
    assert platform_name() != ""
