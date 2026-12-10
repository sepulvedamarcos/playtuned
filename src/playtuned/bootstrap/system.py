"""Detección del sistema operativo y de las carpetas del usuario."""

from __future__ import annotations

import os
import platform
from pathlib import Path

#: Archivo donde XDG publica las carpetas del usuario (Escritorio, Música, ...).
XDG_USER_DIRS = Path.home() / ".config" / "user-dirs.dirs"


def platform_name() -> str:
    """'windows', 'linux', 'darwin' o lo que reporte el sistema."""
    if os.name == "nt":
        return "windows"
    return platform.system().lower()


def music_dir(user_dirs_file: Path | None = None) -> Path:
    """Carpeta de música del usuario sin asumir el idioma del sistema.

    En Linux se lee `XDG_MUSIC_DIR`, porque en un escritorio en español la
    carpeta es `~/Música` y no `~/Music`. En Windows y macOS la convención de
    la plataforma sí es `~/Music`.
    """
    if platform_name() == "windows":
        return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Music"

    configured = _xdg_music_dir(user_dirs_file or XDG_USER_DIRS)
    return configured or Path.home() / "Music"


def _xdg_music_dir(path: Path) -> Path | None:
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None

    for line in raw.splitlines():
        key, separator, value = line.strip().partition("=")
        if separator and key == "XDG_MUSIC_DIR":
            resolved = os.path.expandvars(value.strip().strip('"'))
            if resolved and "$" not in resolved:
                return Path(resolved)
    return None
