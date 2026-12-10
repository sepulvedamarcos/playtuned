"""Rutas de datos, caché y configuración."""

from __future__ import annotations

from pathlib import Path

from playtuned.bootstrap.paths import AppPaths


def _paths(tmp_path: Path) -> AppPaths:
    return AppPaths(
        data_dir=tmp_path / "data",
        cache_dir=tmp_path / "cache",
        config_dir=tmp_path / "config",
    )


def test_derived_files_live_where_expected(tmp_path: Path) -> None:
    paths = _paths(tmp_path)

    assert paths.database == tmp_path / "data" / "library.db"
    assert paths.covers_dir == tmp_path / "cache" / "covers"
    assert paths.settings_file == tmp_path / "config" / "config.toml"


def test_ensure_creates_every_directory(tmp_path: Path) -> None:
    paths = _paths(tmp_path).ensure()

    assert paths.data_dir.is_dir()
    assert paths.cache_dir.is_dir()
    assert paths.config_dir.is_dir()
    assert paths.covers_dir.is_dir()


def test_for_user_uses_platform_conventions() -> None:
    paths = AppPaths.for_user("playtuned")

    assert paths.data_dir.name == "playtuned"
    assert paths.cache_dir.name == "playtuned"
    assert paths.data_dir != paths.cache_dir
