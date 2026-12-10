"""Configuración en TOML: ida y vuelta, archivo roto y valores fuera de rango."""

from __future__ import annotations

from pathlib import Path

from playtuned.bootstrap.settings import (
    Settings,
    default_settings,
    load_settings,
    save_settings,
    with_roots,
    with_theme,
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


def test_theme_and_interval_roundtrip(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    original = Settings(
        music_roots=(tmp_path / "Música",),
        theme_mode="light",
        theme_seed="#ff9800",
        rescan_interval_s=300,
    )

    save_settings(original, config)

    assert load_settings(config, _fallback(tmp_path)) == original


def test_unknown_theme_mode_falls_back(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text('[ui]\ntheme_mode = "neon"\n', encoding="utf-8")

    assert load_settings(config, _fallback(tmp_path)).theme_mode == "dark"


def test_negative_interval_is_clamped_to_zero(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text("[library]\nrescan_interval_s = -10\n", encoding="utf-8")

    assert load_settings(config, _fallback(tmp_path)).rescan_interval_s == 0


def test_with_roots_keeps_the_rest_of_the_settings(tmp_path: Path) -> None:
    original = Settings(music_roots=(tmp_path / "viejo",), theme_mode="light")
    updated = with_roots(original, (tmp_path / "nuevo",))

    assert updated.music_roots == (tmp_path / "nuevo",)
    assert updated.theme_mode == "light"
    assert updated.volume == original.volume


def test_with_roots_ignores_an_empty_tuple(tmp_path: Path) -> None:
    original = default_settings(tmp_path / "Música")

    assert with_roots(original, ()).music_roots == original.music_roots


def test_with_theme_rejects_unknown_modes(tmp_path: Path) -> None:
    original = default_settings(tmp_path / "Música")

    assert with_theme(original, mode="neon").theme_mode == original.theme_mode
    assert with_theme(original, mode="light", seed="#ff9800").theme_mode == "light"
    assert with_theme(original, mode="light", seed="#ff9800").theme_seed == "#ff9800"
