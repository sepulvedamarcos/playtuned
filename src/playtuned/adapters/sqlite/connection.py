"""Conexión a SQLite con los PRAGMA que importan.

WAL permite un escritor y varios lectores en paralelo: el escáner escribe
mientras la UI consulta, sin bloquearse mutuamente.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

MEMORY = ":memory:"


def connect(
    database: Path | str,
    *,
    check_same_thread: bool = True,
) -> sqlite3.Connection:
    """Abre una conexión.

    El escáner usa el valor por defecto: abre su conexión dentro del hilo que
    la usa. La UI necesita `check_same_thread=False` porque `asyncio.to_thread`
    puede despachar cada lectura a un hilo distinto del pool; como es una
    conexión de sólo lectura y WAL permite lectores concurrentes, es seguro.
    """
    target = str(database)
    if target != MEMORY:
        Path(target).parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(target, timeout=5.0, check_same_thread=check_same_thread)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection
