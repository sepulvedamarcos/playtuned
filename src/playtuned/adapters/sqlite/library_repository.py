"""Repositorio SQLite de la biblioteca: escritura del escáner y lectura de la UI.

Una sola clase implementa los dos puertos porque comparten conexión y esquema.
Si mañana hacen falta conexiones distintas por hilo, se instancian dos
repositorios con conexiones separadas.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from playtuned.domain.models import (
    UNKNOWN_ALBUM,
    UNKNOWN_ARTIST,
    AlbumSummary,
    ArtistSummary,
    AudioMetadata,
    CoverlessAlbum,
    LibrarySnapshot,
    TrackSummary,
    UpsertResult,
    group_by_year,
)


class SqliteLibraryRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    @property
    def connection(self) -> sqlite3.Connection:
        """La conexión subyacente, para diagnósticos y tests."""
        return self._db

    # ------------------------------------------------------------------ raíces

    def ensure_root(self, root: Path) -> int:
        path = str(Path(root).expanduser())
        row = self._db.execute("SELECT id FROM library_roots WHERE path = ?", (path,)).fetchone()
        if row is not None:
            return int(row["id"])

        cursor = self._db.execute(
            "INSERT INTO library_roots (path, added_at) VALUES (?, ?)",
            (path, _now()),
        )
        self._db.commit()
        return int(cursor.lastrowid)

    def known(self, root_id: int) -> dict[str, tuple[int, int]]:
        rows = self._db.execute(
            "SELECT path, mtime_ns, size_bytes FROM tracks WHERE library_root_id = ?",
            (root_id,),
        )
        return {row["path"]: (row["mtime_ns"], row["size_bytes"]) for row in rows}

    # --------------------------------------------------------------- escritura

    def upsert(
        self, metadata: AudioMetadata, root_id: int, cover_path: str | None = None
    ) -> UpsertResult:
        artist_name = metadata.artist or UNKNOWN_ARTIST
        artist_id, artist_is_new = self._artist_id(artist_name)
        album_id, album_is_new = self._album_id(
            metadata.album or UNKNOWN_ALBUM, artist_id, metadata.year, cover_path
        )

        row = self._db.execute(
            """
            INSERT INTO tracks (
                path, library_root_id, album_id, artist_id, title,
                track_no, disc_no, duration_ms, genre, mtime_ns, size_bytes, added_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                library_root_id = excluded.library_root_id,
                album_id        = excluded.album_id,
                artist_id       = excluded.artist_id,
                title           = excluded.title,
                track_no        = excluded.track_no,
                disc_no         = excluded.disc_no,
                duration_ms     = excluded.duration_ms,
                genre           = excluded.genre,
                mtime_ns        = excluded.mtime_ns,
                size_bytes      = excluded.size_bytes
            RETURNING id
            """,
            (
                metadata.path,
                root_id,
                album_id,
                artist_id,
                metadata.title,
                metadata.track_no,
                metadata.disc_no,
                metadata.duration_ms,
                metadata.genre,
                metadata.mtime_ns,
                metadata.size_bytes,
                _now(),
            ),
        ).fetchone()
        self._db.commit()

        track = TrackSummary(
            id=int(row["id"]),
            title=metadata.title,
            artist=artist_name,
            album=metadata.album or UNKNOWN_ALBUM,
            duration_ms=metadata.duration_ms,
            path=metadata.path,
            track_no=metadata.track_no,
            album_id=album_id,
        )
        return UpsertResult(
            track=track,
            album=self._album_summary(album_id),
            album_is_new=album_is_new,
            artist=self._artist_summary(artist_id),
            artist_is_new=artist_is_new,
        )

    def prune(self, root_id: int, keep: set[str]) -> int:
        """Borra lo que ya no está en disco y limpia los huérfanos.

        Se usa una tabla temporal en vez de un `IN (...)` gigante: SQLite
        limita la cantidad de parámetros y con 18.000 rutas eso explota.
        """
        self._db.execute("CREATE TEMP TABLE IF NOT EXISTS seen_paths (path TEXT PRIMARY KEY)")
        self._db.execute("DELETE FROM seen_paths")
        if keep:
            self._db.executemany(
                "INSERT OR IGNORE INTO seen_paths (path) VALUES (?)",
                ((path,) for path in keep),
            )

        cursor = self._db.execute(
            """
            DELETE FROM tracks
            WHERE library_root_id = ?
              AND NOT EXISTS (SELECT 1 FROM seen_paths s WHERE s.path = tracks.path)
            """,
            (root_id,),
        )
        removed = int(cursor.rowcount)
        self._cleanup_orphans()
        self._db.commit()
        return removed

    def retain_roots(self, active_paths: set[str]) -> int:
        """Olvida las raíces que ya no están configuradas.

        Se niega a ejecutarse con un conjunto vacío: una configuración
        ilegible no puede borrar la biblioteca entera. El `ON DELETE CASCADE`
        del esquema se lleva las pistas de esas raíces.
        """
        if not active_paths:
            return 0

        placeholders = ", ".join("?" for _ in active_paths)
        cursor = self._db.execute(
            f"DELETE FROM library_roots WHERE path NOT IN ({placeholders})",
            tuple(sorted(active_paths)),
        )
        removed = int(cursor.rowcount)
        self._cleanup_orphans()
        self._db.commit()
        return removed

    def set_cover(self, album_id: int, cover_path: str) -> AlbumSummary:
        self._db.execute(
            "UPDATE albums SET cover_path = ?, cover_checked = 1 WHERE id = ?",
            (cover_path, album_id),
        )
        self._db.commit()
        return self._album_summary(album_id)

    def mark_cover_checked(self, album_id: int) -> None:
        self._db.execute("UPDATE albums SET cover_checked = 1 WHERE id = ?", (album_id,))
        self._db.commit()

    # ---------------------------------------------------------------- lectura

    def snapshot(self) -> LibrarySnapshot:
        albums = tuple(self._album_rows())
        return LibrarySnapshot(
            albums=albums,
            artists=tuple(self._artist_rows()),
            tracks=tuple(self._track_rows()),
            years=group_by_year(albums),
        )

    def albums_without_cover(self) -> tuple[CoverlessAlbum, ...]:
        rows = self._db.execute(
            """
            SELECT al.id, al.title, ar.name AS artist, t.path
            FROM albums al
            JOIN artists ar ON ar.id = al.album_artist_id
            JOIN tracks t ON t.id = (
                SELECT t2.id
                FROM tracks t2
                WHERE t2.album_id = al.id
                ORDER BY t2.disc_no IS NULL, t2.disc_no,
                         t2.track_no IS NULL, t2.track_no, t2.title
                LIMIT 1
            )
            WHERE al.cover_path IS NULL AND al.cover_checked = 0
            ORDER BY ar.sort_name, al.year, al.title
            """
        )
        return tuple(
            CoverlessAlbum(
                id=int(row["id"]),
                title=row["title"],
                artist=row["artist"],
                sample_path=row["path"],
            )
            for row in rows
        )

    # --------------------------------------------------------------- internos

    def _cleanup_orphans(self) -> None:
        # NOT EXISTS y no NOT IN: con un NULL en la subconsulta, NOT IN
        # devuelve cero filas y los huérfanos nunca se borrarían.
        self._db.execute(
            """
            DELETE FROM albums
            WHERE NOT EXISTS (SELECT 1 FROM tracks t WHERE t.album_id = albums.id)
            """
        )
        self._db.execute(
            """
            DELETE FROM artists
            WHERE NOT EXISTS (SELECT 1 FROM albums a WHERE a.album_artist_id = artists.id)
              AND NOT EXISTS (SELECT 1 FROM tracks t WHERE t.artist_id = artists.id)
            """
        )

    def _artist_id(self, name: str) -> tuple[int, bool]:
        row = self._db.execute("SELECT id FROM artists WHERE name = ?", (name,)).fetchone()
        if row is not None:
            return int(row["id"]), False

        cursor = self._db.execute(
            "INSERT INTO artists (name, sort_name) VALUES (?, ?)",
            (name, _sort_name(name)),
        )
        return int(cursor.lastrowid), True

    def _album_id(
        self, title: str, artist_id: int, year: int | None, cover_path: str | None
    ) -> tuple[int, bool]:
        row = self._db.execute(
            "SELECT id, year, cover_path FROM albums WHERE album_artist_id = ? AND title = ?",
            (artist_id, title),
        ).fetchone()

        if row is not None:
            # El año se completa con el primero que aparezca: hay discos donde
            # sólo una pista trae el tag y no queremos partir el álbum en dos.
            if row["year"] is None and year is not None:
                self._db.execute("UPDATE albums SET year = ? WHERE id = ?", (year, row["id"]))
            # Sólo se completa una portada faltante: una pista agregada
            # después no puede pisar la que el usuario ya está viendo.
            if cover_path and row["cover_path"] != cover_path:
                self._db.execute(
                    "UPDATE albums SET cover_path = ?, cover_checked = 1 WHERE id = ?",
                    (cover_path, row["id"]),
                )
            return int(row["id"]), False

        cursor = self._db.execute(
            """
            INSERT INTO albums (title, year, album_artist_id, cover_path, cover_checked)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title, year, artist_id, cover_path, 1 if cover_path else 0),
        )
        return int(cursor.lastrowid), True

    def _album_summary(self, album_id: int) -> AlbumSummary:
        row = self._db.execute(
            """
            SELECT al.id, al.title, al.year, al.cover_path, ar.name AS artist,
                   (SELECT COUNT(*) FROM tracks t WHERE t.album_id = al.id) AS track_count
            FROM albums al
            JOIN artists ar ON ar.id = al.album_artist_id
            WHERE al.id = ?
            """,
            (album_id,),
        ).fetchone()
        return AlbumSummary(
            id=int(row["id"]),
            title=row["title"],
            artist=row["artist"],
            year=row["year"],
            cover_path=row["cover_path"],
            track_count=int(row["track_count"]),
        )

    def _artist_summary(self, artist_id: int) -> ArtistSummary:
        row = self._db.execute(
            """
            SELECT ar.id, ar.name, COUNT(DISTINCT al.id) AS album_count
            FROM artists ar
            LEFT JOIN albums al ON al.album_artist_id = ar.id
            WHERE ar.id = ?
            GROUP BY ar.id
            """,
            (artist_id,),
        ).fetchone()
        return ArtistSummary(
            id=int(row["id"]),
            name=row["name"],
            album_count=int(row["album_count"]),
        )

    def _album_rows(self) -> list[AlbumSummary]:
        rows = self._db.execute(
            """
            SELECT al.id, al.title, al.year, al.cover_path, ar.name AS artist,
                   COUNT(t.id) AS track_count
            FROM albums al
            JOIN artists ar ON ar.id = al.album_artist_id
            LEFT JOIN tracks t ON t.album_id = al.id
            GROUP BY al.id
            ORDER BY ar.sort_name, al.year, al.title
            """
        )
        return [
            AlbumSummary(
                id=int(row["id"]),
                title=row["title"],
                artist=row["artist"],
                year=row["year"],
                cover_path=row["cover_path"],
                track_count=int(row["track_count"]),
            )
            for row in rows
        ]

    def _artist_rows(self) -> list[ArtistSummary]:
        rows = self._db.execute(
            """
            SELECT ar.id, ar.name, COUNT(DISTINCT al.id) AS album_count
            FROM artists ar
            LEFT JOIN albums al ON al.album_artist_id = ar.id
            GROUP BY ar.id
            ORDER BY ar.sort_name
            """
        )
        return [
            ArtistSummary(id=int(row["id"]), name=row["name"], album_count=int(row["album_count"]))
            for row in rows
        ]

    def _track_rows(self) -> list[TrackSummary]:
        rows = self._db.execute(
            """
            SELECT t.id, t.title, t.duration_ms, t.path, t.track_no, t.album_id,
                   ar.name AS artist, al.title AS album
            FROM tracks t
            LEFT JOIN artists ar ON ar.id = t.artist_id
            LEFT JOIN albums al  ON al.id = t.album_id
            ORDER BY ar.sort_name, al.title, t.disc_no, t.track_no
            """
        )
        return [
            TrackSummary(
                id=int(row["id"]),
                title=row["title"],
                artist=row["artist"] or UNKNOWN_ARTIST,
                album=row["album"] or UNKNOWN_ALBUM,
                duration_ms=row["duration_ms"] or 0,
                path=row["path"],
                track_no=row["track_no"],
                album_id=row["album_id"],
            )
            for row in rows
        ]


def _sort_name(name: str) -> str:
    lowered = name.lower()
    if lowered.startswith("the "):
        return name[4:]
    return name


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
