"""Esquema de la biblioteca.

Diferencias deliberadas con la versión Gambas del proyecto:

- relaciones por `id`, no por nombre (renombrar un artista no rompe nada)
- `UNIQUE(path)` en `tracks` para que el guardado sea idempotente
- `PRAGMA foreign_keys = ON` y `ON DELETE CASCADE` en lugar de limpieza manual
- `library_roots` como tabla: mover una carpeta es un UPDATE, no 18.000
- índices en las columnas por las que realmente se consulta
"""

from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS artists (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    sort_name TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_artists_name ON artists(name);

CREATE TABLE IF NOT EXISTS albums (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    year            INTEGER,
    album_artist_id INTEGER NOT NULL REFERENCES artists(id) ON DELETE RESTRICT,
    cover_path      TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_albums ON albums(album_artist_id, title);

CREATE TABLE IF NOT EXISTS library_roots (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    path     TEXT NOT NULL,
    added_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_library_roots_path ON library_roots(path);

CREATE TABLE IF NOT EXISTS tracks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    path            TEXT    NOT NULL,
    library_root_id INTEGER NOT NULL REFERENCES library_roots(id) ON DELETE CASCADE,
    album_id        INTEGER REFERENCES albums(id)  ON DELETE CASCADE,
    artist_id       INTEGER REFERENCES artists(id) ON DELETE SET NULL,
    title           TEXT    NOT NULL,
    track_no        INTEGER,
    disc_no         INTEGER,
    duration_ms     INTEGER,
    genre           TEXT,
    mtime_ns        INTEGER NOT NULL,
    size_bytes      INTEGER NOT NULL,
    added_at        TEXT    NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_tracks_path ON tracks(path);
CREATE INDEX IF NOT EXISTS ix_tracks_album  ON tracks(album_id, disc_no, track_no);
CREATE INDEX IF NOT EXISTS ix_tracks_artist ON tracks(artist_id);
CREATE INDEX IF NOT EXISTS ix_tracks_root   ON tracks(library_root_id);
"""


def ensure_schema(connection: sqlite3.Connection) -> None:
    """Crea el esquema si falta y registra la versión."""
    connection.executescript(_SCHEMA)
    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    connection.commit()


def schema_version(connection: sqlite3.Connection) -> int:
    return int(connection.execute("PRAGMA user_version").fetchone()[0])
