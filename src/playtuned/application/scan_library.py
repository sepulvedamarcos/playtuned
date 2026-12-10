"""Caso de uso: indexar una carpeta de música.

El algoritmo es una reconciliación, no un escaneo ciego:

1. se recorre la carpeta (barato: sólo stat)
2. se compara contra lo que ya está en la base
3. sólo los archivos nuevos o modificados se abren para leer tags
4. lo que está en la base y ya no está en disco se borra

Con 18.000 archivos, el paso 1 tarda ~0.8 s y el paso 3 sólo corre para las
novedades. Ese es el motivo por el que el segundo arranque es instantáneo.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from playtuned.application.discovery import DiscoveredFile, discover_audio_files
from playtuned.domain.events import (
    AlbumIndexed,
    ArtistIndexed,
    LibraryEvent,
    ScanFinished,
    ScanProgress,
    ScanStarted,
    TrackIndexed,
)
from playtuned.domain.ports import LibraryWritePort, MetadataPort

log = logging.getLogger(__name__)

EventSink = Callable[[LibraryEvent], None]


@dataclass(frozen=True, slots=True)
class ScanSummary:
    added: int = 0
    updated: int = 0
    removed: int = 0
    failed: int = 0
    duration_s: float = 0.0


class ScanLibrary:
    def __init__(
        self,
        metadata: MetadataPort,
        library: LibraryWritePort,
        emit: EventSink,
        *,
        progress_every: int = 100,
    ) -> None:
        self._metadata = metadata
        self._library = library
        self._emit = emit
        self._progress_every = max(progress_every, 1)

    def run(self, root: Path) -> ScanSummary:
        started = time.monotonic()
        root = Path(root).expanduser()

        files = discover_audio_files(root)
        self._emit(ScanStarted(root=str(root), total_files=len(files)))

        root_id = self._library.ensure_root(root)
        known = self._library.known(root_id)

        added = updated = failed = 0

        for index, item in enumerate(files, start=1):
            previous = known.get(item.path)
            if previous == (item.mtime_ns, item.size_bytes) or item.is_hot:
                continue

            if self._index_one(item, root_id):
                if previous is None:
                    added += 1
                else:
                    updated += 1
            else:
                failed += 1

            if index % self._progress_every == 0:
                self._emit(ScanProgress(processed=index, total=len(files)))

        self._emit(ScanProgress(processed=len(files), total=len(files)))

        removed = self._library.prune(root_id, {item.path for item in files})
        summary = ScanSummary(
            added=added,
            updated=updated,
            removed=removed,
            failed=failed,
            duration_s=round(time.monotonic() - started, 2),
        )

        log.info(
            "barrido de %s: +%d ~%d -%d (%d fallos) en %.2fs",
            root,
            summary.added,
            summary.updated,
            summary.removed,
            summary.failed,
            summary.duration_s,
        )
        self._emit(
            ScanFinished(
                added=summary.added,
                updated=summary.updated,
                removed=summary.removed,
                failed=summary.failed,
                duration_s=summary.duration_s,
            )
        )
        return summary

    def _index_one(self, item: DiscoveredFile, root_id: int) -> bool:
        path = Path(item.path)
        metadata = self._metadata.read(path)
        if metadata is None:
            return False

        try:
            result = self._library.upsert(metadata, root_id)
        except Exception:  # un archivo raro no puede cortar el barrido entero
            log.exception("no se pudo guardar %s", path)
            return False

        self._emit(TrackIndexed(result.track))
        if result.artist_is_new:
            # Sin este evento la pestaña de artistas queda vacía hasta el
            # reload final, aunque el álbum ya esté visible.
            self._emit(ArtistIndexed(result.artist))
        if result.album_is_new:
            self._emit(AlbumIndexed(result.album))
        return True
