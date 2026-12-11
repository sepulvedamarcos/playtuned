"""Tareas de fondo: escaneo periódico y consumo de eventos.

El escáner corre en un hilo aparte (abre su propia conexión SQLite) y publica
eventos en una cola. El consumidor corre en el event loop, drena la cola por
lotes y redibuja cada ~150 ms.

Por qué un buzón y no un callback directo: si el escáner llamara a
`page.update()` desde su hilo, Flet tendría que serializar cada cambio con el
hilo de la UI y con 18.000 pistas eso son decenas de miles de round-trips. Se
agrupan y se dibuja una vez por lote.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import queue
from collections.abc import Callable, Iterable
from pathlib import Path

import flet as ft

from playtuned.adapters.covers.file_store import FileCoverStore
from playtuned.adapters.metadata.mutagen_reader import MutagenMetadataReader
from playtuned.adapters.sqlite.connection import connect
from playtuned.adapters.sqlite.library_repository import SqliteLibraryRepository
from playtuned.adapters.sqlite.schema import ensure_schema
from playtuned.application.scan_library import ScanLibrary
from playtuned.domain.events import (
    AlbumIndexed,
    ArtistIndexed,
    LibraryEvent,
    ScanFinished,
    ScanProgress,
    ScanStarted,
    TrackIndexed,
)
from playtuned.domain.models import LibrarySnapshot
from playtuned.ui.formatting import format_album_count, format_artist_count, format_track_count
from playtuned.ui.library_view import LibraryView
from playtuned.ui.widgets.status_bar import set_status

log = logging.getLogger(__name__)

#: Cada cuánto se drena la cola. Bajo para que se sienta inmediato, alto para
#: no redibujar por cada archivo.
CONSUMER_TICK_S = 0.15


def scan_root(
    database: Path,
    root: Path,
    emit: Callable[[LibraryEvent], None],
    covers_dir: Path,
) -> None:
    """Corre un barrido completo de una carpeta en el hilo que la llama.

    La conexión se abre y se cierra acá: SQLite no permite compartir una
    conexión entre hilos, así que el escáner nunca usa la de la UI.
    """
    connection = connect(database)
    try:
        ensure_schema(connection)
        scanner = ScanLibrary(
            MutagenMetadataReader(),
            SqliteLibraryRepository(connection),
            emit,
            covers=FileCoverStore(covers_dir),
        )
        scanner.run(root)
    except Exception:
        log.exception("el barrido de %s falló", root)
        emit(ScanFinished(added=0, updated=0, removed=0, failed=0, duration_s=0.0))
    finally:
        connection.close()


def forget_stale_roots(database: Path, active_roots: tuple[Path, ...]) -> None:
    """Borra de la base lo indexado bajo carpetas que ya no se configuran."""
    connection = connect(database)
    try:
        ensure_schema(connection)
        SqliteLibraryRepository(connection).retain_roots(
            {str(Path(root).expanduser()) for root in active_roots}
        )
    finally:
        connection.close()


async def scanner_loop(
    *,
    database: Path,
    covers_dir: Path,
    roots: Callable[[], tuple[Path, ...]],
    interval_s: int,
    mailbox: queue.Queue[LibraryEvent],
    wake: asyncio.Event,
    start_scan: bool = True,
) -> None:
    """Barre todas las carpetas y duerme hasta el próximo ciclo o el botón."""
    first_round = True

    while True:
        active = roots()
        skip = first_round and not start_scan
        first_round = False

        if active and not skip:
            # Una ronda que falla no puede matar el loop: la app se quedaría
            # sin índices hasta reiniciar. Se registra y se reintenta al rato.
            try:
                await asyncio.to_thread(forget_stale_roots, database, active)
                for root in active:
                    await asyncio.to_thread(scan_root, database, root, mailbox.put, covers_dir)
            except Exception:
                log.exception("la ronda de barrido falló")

        # Sin botón ni cambio de configuración, el timeout es la vía normal.
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(wake.wait(), timeout=max(interval_s, 1))
        wake.clear()


async def consume_events(
    *,
    page: ft.Page,
    mailbox: queue.Queue[LibraryEvent],
    view: LibraryView,
    status: ft.Container,
    read_snapshot: Callable[[], LibrarySnapshot],
) -> None:
    """Drena el buzón, actualiza la vista y redibuja una vez por lote."""
    while True:
        batch = _drain(mailbox)
        if batch:
            await _apply(page, batch, view, status, read_snapshot)
        await asyncio.sleep(CONSUMER_TICK_S)


async def _apply(
    page: ft.Page,
    batch: Iterable[LibraryEvent],
    view: LibraryView,
    status: ft.Container,
    read_snapshot: Callable[[], LibrarySnapshot],
) -> None:
    finished: ScanFinished | None = None

    for event in batch:
        if isinstance(event, TrackIndexed):
            view.add_track(event.track)
        elif isinstance(event, ArtistIndexed):
            view.add_artist(event.artist)
        elif isinstance(event, AlbumIndexed):
            view.add_album(event.album)
        elif isinstance(event, ScanStarted):
            set_status(
                status, f"Indexando {_short(event.root)} · {event.total_files} archivos", busy=True
            )
        elif isinstance(event, ScanProgress):
            set_status(status, f"Indexando {event.processed}/{event.total}…", busy=True)
        elif isinstance(event, ScanFinished):
            finished = event

    if finished is not None:
        # La vista incremental no sabe de pistas borradas ni de años: se
        # recarga desde la base al cerrar el barrido. Si el barrido no cambió
        # nada, no se reconstruyen 18.000 controles para dejarlos igual.
        changed = finished.added or finished.updated or finished.removed or finished.covers
        snapshot = await asyncio.to_thread(read_snapshot)
        if changed:
            view.reload(snapshot)
        set_status(status, _snapshot_label(snapshot, finished), busy=False)

    page.update()


def _drain(mailbox: queue.Queue[LibraryEvent]) -> list[LibraryEvent]:
    events: list[LibraryEvent] = []
    while True:
        try:
            events.append(mailbox.get_nowait())
        except queue.Empty:
            return events


def _snapshot_label(snapshot: LibrarySnapshot, finished: ScanFinished) -> str:
    label = (
        f"{format_track_count(len(snapshot.tracks))} · "
        f"{format_album_count(len(snapshot.albums))} · "
        f"{format_artist_count(len(snapshot.artists))} · {finished.duration_s:.1f} s"
    )
    return f"{label} · {finished.covers} portadas" if finished.covers else label


def _short(path: str) -> str:
    parts = Path(path).parts
    return str(Path(*parts[-2:])) if len(parts) > 2 else path
