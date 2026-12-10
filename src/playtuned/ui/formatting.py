"""Formato de valores para la UI."""

from __future__ import annotations


def format_duration(duration_ms: int) -> str:
    """279000 -> '4:39'. Nunca muestra horas: una canción no las tiene."""
    total_seconds = max(duration_ms, 0) // 1000
    minutes, seconds = divmod(total_seconds, 60)
    return f"{minutes}:{seconds:02d}"


def format_track_count(count: int) -> str:
    return "1 tema" if count == 1 else f"{count} temas"


def format_album_count(count: int) -> str:
    return "1 álbum" if count == 1 else f"{count} álbumes"


def format_artist_count(count: int) -> str:
    return "1 artista" if count == 1 else f"{count} artistas"
