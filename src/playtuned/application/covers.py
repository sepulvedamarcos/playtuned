"""Extracción y caché de portadas.

La identidad de una portada es el par artista/álbum, no la ruta del MP3: un
álbum de doce pistas comparte una sola imagen. Por eso el archivo de caché se
nombra con un slug legible más un hash corto de esa identidad, y por eso la
segunda pista del mismo álbum no vuelve a abrir la imagen embebida.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from playtuned.domain.events import AlbumIndexed, LibraryEvent
from playtuned.domain.models import UNKNOWN_ALBUM, UNKNOWN_ARTIST, AudioMetadata
from playtuned.domain.ports import CoverStorePort, LibraryWritePort, MetadataPort


class CoverCollector:
    """Decide cuándo vale la pena abrir, achicar y guardar una portada."""

    def __init__(
        self,
        *,
        metadata: MetadataPort,
        library: LibraryWritePort,
        store: CoverStorePort,
        emit: Callable[[LibraryEvent], None],
    ) -> None:
        self._metadata = metadata
        self._library = library
        self._store = store
        self._emit = emit

    def for_metadata(self, metadata: AudioMetadata) -> str | None:
        """Portada del álbum al que pertenece la pista, si se puede resolver.

        Primero pregunta por la caché: si el archivo ya existe, el MP3 no se
        vuelve a abrir para buscar la imagen.
        """
        artist = metadata.artist or UNKNOWN_ARTIST
        album = metadata.album or UNKNOWN_ALBUM
        return self._store.cached(artist, album) or self._extract(
            artist, album, Path(metadata.path)
        )

    def backfill(self) -> int:
        """Busca portada para los álbumes que quedaron de barridos anteriores.

        Sin este paso, una biblioteca ya indexada nunca estrenaría carátulas:
        el escáner salta los archivos sin cambios y jamás los vuelve a abrir.
        """
        added = 0
        for album in self._library.albums_without_cover():
            stored = self._store.cached(album.artist, album.title) or self._extract(
                album.artist, album.title, Path(album.sample_path)
            )
            if stored is None:
                # Revisado y sin imagen: no se reintenta en cada barrido.
                self._library.mark_cover_checked(album.id)
                continue

            summary = self._library.set_cover(album.id, stored)
            self._emit(AlbumIndexed(summary))
            added += 1
        return added

    def _extract(self, artist: str, album: str, path: Path) -> str | None:
        image = self._metadata.cover(path)
        if image is None:
            return None
        return self._store.store(artist, album, image)
