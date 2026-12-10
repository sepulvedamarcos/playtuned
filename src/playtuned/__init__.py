"""PlayTuned: a local music library player built with Flet."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("playtuned")
except PackageNotFoundError:  # ejecución sin `uv sync`, p. ej. desde un bundle
    __version__ = "0.0.0+unknown"

__all__ = ["__version__"]
