# 🎧 PlayTuned

[Español](./README_es.md)

A local-first desktop music player for your own files, built with Python and Flet.

*No account. No cloud. Just your library.*

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Made with Flet](https://img.shields.io/badge/Made%20with-Flet-blue.svg)](https://flet.dev)
[![Made with Python](https://img.shields.io/badge/Made%20with-Python-yellow.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-orange.svg)](https://github.com/sepulvedamarcos/playtuned)

> **Status: early alpha.** The indexing pipeline is wired into the UI: filesystem discovery, mutagen tag reading, a SQLite repository, incremental reconciliation, and progressive rendering as files are indexed. The app shell, navigation, theme, OS path detection, TOML settings, and the in-app settings panel also work. Still missing: the audio engine and the playlists UI.

## Why PlayTuned?

If your music lives in folders, most modern players are a poor fit. They are built around streaming catalogs, accounts, and recommendations. Local files become an afterthought.

PlayTuned starts from the opposite side: a folder of files you already own. It is designed to index that folder once, keep the index in sync with small incremental scans, and open instantly on the next launch.

It also fixes a boring but common bug: assuming the music folder is called `Music`. On a Spanish Linux desktop it is `Música`, and the app should know that.

PlayTuned is a rewrite of an older player the author built in Gambas3, rebuilt with a codebase that is easier to test and extend.

## What makes it different

- **OS-aware music folder detection.** On Linux it reads `XDG_MUSIC_DIR` from `user-dirs.dirs`, so localized folders such as `~/Música` resolve correctly. On Windows it uses `%USERPROFILE%\Music`.
- **A domain with no framework imports.** Models and ports are plain Python. Flet, SQLite, and mutagen live only in the outer layers.
- **An executable dependency rule.** `tests/test_architecture.py` and ruff's `banned-api` rules fail the lint check if the domain starts importing the UI or the database.
- **Designed for background indexing.** The pipeline emits scan events (`ScanStarted`, `ArtistIndexed`, `TrackIndexed`, `AlbumIndexed`, `ScanProgress`, `ScanFinished`). The UI consumes them and draws artists, albums, and tracks as they appear.
- **Incremental reconciliation.** The scanner compares `mtime` and file size against the database, adds new files, and removes entries that no longer exist. The discovery pass is designed for 18,000 files in under a second.
- **Simple on purpose.** A fixed player bar, four library tabs, one TOML file, no plugins, no telemetry, no network calls.

## Why choose PlayTuned instead of other players?

### Where other players fall short

- Streaming-first apps treat a local folder as a secondary feature.
- Lightweight players are fast but often weak with tags, large libraries, or covers.
- Plugin-based players are powerful, but slow to start and hard to reason about.
- Many hardcode `~/Music` and fail on non-English desktops.

### PlayTuned's approach

- The local folder is the product, not an import step.
- SQLite is the index: one repository snapshot feeds every tab, with no query per card.
- The codebase stays small and readable, with explicit boundaries.
- Scope is honest: browse and index first, playback and playlists next.

## Architecture highlights

```text
src/main.py                  entry point, no logic
src/playtuned/domain/        frozen models, ports, domain events
src/playtuned/application/   use cases: discovery and scan orchestration
src/playtuned/bootstrap/     OS detection, per-user paths, TOML settings
src/playtuned/adapters/      SQLite, mutagen metadata, cover cache, demo fixtures
src/playtuned/ui/            Flet shell, views, widgets, composition root
tests/                       pytest suite
```

- **Ports and adapters.** `LibraryQueryPort`, `LibraryWritePort`, `MetadataPort`, and `CoverStorePort` are the contracts. SQLite, mutagen, and the file cache implement them without the UI or the use cases knowing.
- **Use cases outside the UI.** `application/scan_library.py` orchestrates discovery, tag reads, upserts, and pruning without importing Flet or SQLite.
- **Single composition root.** `ui/app.py` wires bootstrap, adapters, and views. Swapping the library backend is a one-file change.
- **One snapshot per render.** `LibrarySnapshot` carries albums, artists, tracks, and year groups together, so the UI does not run N queries while walking tabs.
- **Concurrent reads and writes.** SQLite runs in WAL mode with a busy timeout, so the scanner can write while the UI reads.
- **Blocking work stays off the event loop.** The UI calls filesystem work through `asyncio.to_thread`; the scanner runs the same way.
- **Virtualized lists and grids.** Flet builds only visible controls, which matters once the library reaches five figures.
- **Configuration that cannot brick the app.** TOML is parsed with `tomllib`; a corrupt file logs a warning and falls back to defaults.
- **Per-OS paths via `platformdirs`.** Data, cache, and config directories follow each platform's convention instead of being hardcoded.

## Main features

### Available today

- Native desktop window with a fixed now-playing bar (visual only) and four tabs: Artists, Albums, Tracks, Year.
- Dark Material 3 theme with stable fallback cover colors and a splash screen that reports OS, music root, and database path.
- Automatic music folder detection (`XDG_MUSIC_DIR` on Linux, `%USERPROFILE%\Music` on Windows) and per-user data, cache, and config directories.
- TOML settings for library roots, rescan behavior, volume, and theme mode/seed; created on first run and read back with safe defaults.
- **Incremental indexer.** A stat-only walk compares `mtime` and size against the database, reads tags only for new or changed files, and prunes paths that no longer exist. Measured at about 0.8 s for 18,011 files on a local disk.
- **SQLite repository.** WAL mode, foreign keys, unique paths, deduplicated artists and albums, and one snapshot per render.
- **Tag reader.** Mutagen handles MP3, FLAC, OGG/Opus, M4A/AAC, WAV, WMA, and AIFF; unreadable files are skipped instead of aborting the scan.
- **Embedded cover cache.** The first scanned file of each album yields its embedded art (ID3 `APIC`, FLAC pictures, MP4 `covr`, Ogg Vorbis picture blocks), cropped to a 300×300 JPEG under the user cache directory. Covers already on disk are reused without opening or resizing the image again, and albums indexed before the feature are backfilled on the next sweep.
- **Domain events.** `ScanStarted`, `ArtistIndexed`, `TrackIndexed`, `AlbumIndexed`, `ScanProgress`, and `ScanFinished` describe indexing without depending on Flet.
- **Progressive rendering.** A background thread scans and publishes events to a mailbox; the UI drains it in batches and redraws the tabs as albums and tracks appear.
- **In-app settings panel.** A right-side overlay with two tabs: theme (mode and accent color) and library roots (add, browse, remove, rescan). Changes are persisted to TOML.
- Test suite for bootstrap, SQLite, the scanner, discovery, widgets, the settings panel, and the dependency rule.

### In development

- Audio engine with `flet_audio`: play, pause, seek, volume, queue.
- Playlists window over the player bar.

### Planned

- Full-text search with SQLite FTS5.
- CLI and TUI front ends.
- Packaged builds for Linux and Windows.

## Use cases

- People with a large local collection and no interest in subscriptions.
- Offline machines, home servers, and low-power desktops.
- Non-English desktops where `~/Music` is not the real folder.
- Python and Flet developers looking for a small, layered desktop app to read.

## Screenshots

*Placeholder: no screenshots are committed yet. The current build shows a dark layout with the player bar on top and the library tabs below. Run the app locally to see it.*

## Installation

### Requirements

- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Linux or Windows desktop
- A local music folder (MP3, FLAC, OGG, and other common formats)

```console
git clone https://github.com/sepulvedamarcos/playtuned.git
cd playtuned
uv sync
```

`uv sync` installs runtime and development dependencies in a local `.venv`.

## Running

```console
uv run flet run -d -r
```

`-d` watches the app directory and `-r` watches subdirectories, so edits hot-reload the window. For a one-shot run without the watcher, use `uv run flet run`.

### Tests

```console
uv run pytest
```

The suite includes `tests/test_architecture.py`, which fails if the domain imports Flet, SQLite, mutagen, `platformdirs`, or `asyncio`.

## Contributing

1. Fork the repository.
2. Create a branch: `git checkout -b feature/my-change`.
3. Keep the change focused and run `uv run pytest` before committing.
4. Commit with a clear message.
5. Push the branch.
6. Open a Pull Request describing the problem and the solution.

Bug reports and design discussions are welcome. If you plan to change the architecture, open an issue first so the boundary stays intentional.

## License

PlayTuned is distributed under the GNU General Public License v3.0. See the [GNU GPL v3.0 text](https://www.gnu.org/licenses/gpl-3.0) for the full terms.

## Contact

<p align="center">
  <a href="https://www.linkedin.com/in/sepulvedamarcos">
    <img src="https://img.shields.io/badge/LinkedIn-Marcos%20Sep%C3%BAlveda-blue?logo=linkedin&logoColor=white" />
  </a>
  <a href="mailto:sepulvedamarcos@gmail.com">
    <img src="https://img.shields.io/badge/Email-sepulvedamarcos%40gmail.com-red?logo=gmail&logoColor=white" />
  </a>
  <a href="https://ko-fi.com/sepulvedamarcos">
    <img src="https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-ff5e5b?logo=kofi&logoColor=white" />
  </a>
</p>

---

If you like it, consider starring the repository.
