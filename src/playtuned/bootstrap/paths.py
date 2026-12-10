"""Rutas de la aplicación, resueltas por sistema operativo.

`platformdirs` traduce a las convenciones de cada plataforma:

    Linux    ~/.local/share/playtuned   ~/.cache/playtuned
    Windows  %LOCALAPPDATA%\\playtuned   %LOCALAPPDATA%\\playtuned\\Cache
    macOS    ~/Library/Application Support/playtuned

`appauthor=False` evita que en Windows la ruta quede duplicada como
`AppData\\Local\\playtuned\\playtuned`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from platformdirs import user_cache_dir, user_config_dir, user_data_dir

APP_NAME = "playtuned"


@dataclass(frozen=True, slots=True)
class AppPaths:
    data_dir: Path
    cache_dir: Path
    config_dir: Path

    @classmethod
    def for_user(cls, app_name: str = APP_NAME) -> AppPaths:
        return cls(
            data_dir=Path(user_data_dir(app_name, appauthor=False)),
            cache_dir=Path(user_cache_dir(app_name, appauthor=False)),
            config_dir=Path(user_config_dir(app_name, appauthor=False)),
        )

    @property
    def database(self) -> Path:
        return self.data_dir / "library.db"

    @property
    def covers_dir(self) -> Path:
        return self.cache_dir / "covers"

    @property
    def settings_file(self) -> Path:
        return self.config_dir / "config.toml"

    def ensure(self) -> AppPaths:
        """Crea las carpetas necesarias y se devuelve a sí mismo."""
        for directory in (self.data_dir, self.cache_dir, self.config_dir, self.covers_dir):
            directory.mkdir(parents=True, exist_ok=True)
        return self
