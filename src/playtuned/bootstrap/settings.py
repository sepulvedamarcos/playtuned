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


@dataclass(frozen=True, slots=True)
class Settings:
    music_roots: tuple[Path, ...]
    volume: float = 0.8
    rescan_on_start: bool = True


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
        },
        "playback": {"volume": round(settings.volume, 2)},
    }
    path.write_text(tomli_w.dumps(payload), encoding="utf-8")


def _from_mapping(raw: dict, fallback: Settings) -> Settings:
    library = raw.get("library", {})
    playback = raw.get("playback", {})

    roots = tuple(Path(value) for value in library.get("roots", []) if value)
    volume = _clamp(float(playback.get("volume", fallback.volume)))

    return Settings(
        music_roots=roots or fallback.music_roots,
        volume=volume,
        rescan_on_start=bool(library.get("rescan_on_start", fallback.rescan_on_start)),
    )


def _clamp(value: float) -> float:
    return min(max(value, 0.0), 1.0)
