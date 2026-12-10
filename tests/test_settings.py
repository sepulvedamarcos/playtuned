"""Configuración en TOML: ida y vuelta, archivo roto y valores fuera de rango."""

from __future__ import annotations

from pathlib import Path

from playtuned.bootstrap.settings import (
    Settings,
    default_settings,
    load_settings,
    save_settings,
)


def _fallback(tmp_path: Path) -> Settings:
    return default_settings(tmp_path / "Música")


def test_missing_file_returns_defaults(tmp_path: Path) -> None:
    assert load_settings(tmp_path / "config.toml", _fallback(tmp_path)) == _fallback(tmp_path)


def test_roundtrip_preserves_values(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    original = Settings(music_roots=(Path("/mnt/musica"), Path("/home/marcos/Música")), volume=0.35)

    save_settings(original, config)
    loaded = load_settings(config, _fallback(tmp_path))

    assert loaded == original


def test_written_file_is_human_readable(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    save_settings(_fallback(tmp_path), config)

    content = config.read_text(encoding="utf-8")
    assert "[library]" in content
    assert "[playback]" in content


def test_corrupt_file_falls_back_instead_of_crashing(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text("esto no es toml ===", encoding="utf-8")

    assert load_settings(config, _fallback(tmp_path)) == _fallback(tmp_path)


def test_volume_is_clamped_to_valid_range(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text("[playback]\nvolume = 4.2\n", encoding="utf-8")

    assert load_settings(config, _fallback(tmp_path)).volume == 1.0


def test_empty_roots_fall_back_to_default(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text("[library]\nroots = []\n", encoding="utf-8")

    assert load_settings(config, _fallback(tmp_path)).music_roots == _fallback(tmp_path).music_roots
