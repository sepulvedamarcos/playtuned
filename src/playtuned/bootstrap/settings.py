"""Configuración de la aplicación en TOML.

TOML y no JSON porque el archivo se lee a mano cuando algo falla: admite
comentarios y no obliga a escapar rutas. La lectura usa `tomllib` (stdlib) y
la escritura `tomli_w`, que es la única dependencia extra.

Si el archivo está corrupto se cae a los valores por defecto en lugar de
impedir el arranque: la configuración nunca debe ser un punto de falla duro.
"""

from __future__ import annotations

import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path

import tomli_w

log = logging.getLogger(__name__)

THEME_MODES = ("system", "dark", "light")
DEFAULT_THEME_MODE = "dark"
DEFAULT_THEME_SEED = "#4c8bf5"
DEFAULT_RESCAN_INTERVAL_S = 60


@dataclass(frozen=True, slots=True)
class Settings:
    music_roots: tuple[Path, ...]
    volume: float = 0.8
    rescan_on_start: bool = True
    rescan_interval_s: int = DEFAULT_RESCAN_INTERVAL_S
    theme_mode: str = DEFAULT_THEME_MODE
    theme_seed: str = DEFAULT_THEME_SEED


def default_settings(music_root: Path) -> Settings:
    return Settings(music_roots=(music_root,))


def load_settings(path: Path, fallback: Settings) -> Settings:
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return fallback
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        log.warning("configuración ilegible en %s: %s", path, exc)
        return fallback
    return _from_mapping(raw, fallback)


def save_settings(settings: Settings, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "library": {
            "roots": [str(root) for root in settings.music_roots],
            "rescan_on_start": settings.rescan_on_start,
            "rescan_interval_s": settings.rescan_interval_s,
        },
        "playback": {"volume": round(settings.volume, 2)},
        "ui": {"theme_mode": settings.theme_mode, "theme_seed": settings.theme_seed},
    }
    path.write_text(tomli_w.dumps(payload), encoding="utf-8")


def with_roots(settings: Settings, roots: tuple[Path, ...]) -> Settings:
    """Copia la configuración cambiando sólo las carpetas de la biblioteca."""
    return Settings(
        music_roots=roots or settings.music_roots,
        volume=settings.volume,
        rescan_on_start=settings.rescan_on_start,
        rescan_interval_s=settings.rescan_interval_s,
        theme_mode=settings.theme_mode,
        theme_seed=settings.theme_seed,
    )


def with_theme(settings: Settings, *, mode: str | None = None, seed: str | None = None) -> Settings:
    return Settings(
        music_roots=settings.music_roots,
        volume=settings.volume,
        rescan_on_start=settings.rescan_on_start,
        rescan_interval_s=settings.rescan_interval_s,
        theme_mode=mode if mode in THEME_MODES else settings.theme_mode,
        theme_seed=seed or settings.theme_seed,
    )


def _from_mapping(raw: dict, fallback: Settings) -> Settings:
    library = raw.get("library", {})
    playback = raw.get("playback", {})
    ui = raw.get("ui", {})

    roots = tuple(Path(value) for value in library.get("roots", []) if value)
    volume = _clamp(float(playback.get("volume", fallback.volume)))
    theme_mode = str(ui.get("theme_mode", fallback.theme_mode))

    return Settings(
        music_roots=roots or fallback.music_roots,
        volume=volume,
        rescan_on_start=bool(library.get("rescan_on_start", fallback.rescan_on_start)),
        rescan_interval_s=max(int(library.get("rescan_interval_s", fallback.rescan_interval_s)), 0),
        theme_mode=theme_mode if theme_mode in THEME_MODES else fallback.theme_mode,
        theme_seed=str(ui.get("theme_seed", fallback.theme_seed)),
    )


def _clamp(value: float) -> float:
    return min(max(value, 0.0), 1.0)
