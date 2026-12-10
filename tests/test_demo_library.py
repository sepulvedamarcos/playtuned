"""Datos de demostración: deterministas para poder afirmar cantidades."""

from __future__ import annotations

from playtuned.adapters.library.demo_library import demo_snapshot


def test_demo_library_has_expected_shape() -> None:
    snapshot = demo_snapshot()

    assert len(snapshot.artists) == 8
    assert len(snapshot.albums) == 24
    assert len(snapshot.tracks) == 240


def test_ids_are_unique() -> None:
    snapshot = demo_snapshot()

    assert len({album.id for album in snapshot.albums}) == len(snapshot.albums)
    assert len({track.id for track in snapshot.tracks}) == len(snapshot.tracks)


def test_years_are_grouped_in_ascending_order() -> None:
    years = [group.year for group in demo_snapshot().years]

    assert years == sorted(years)
    assert all(year is not None for year in years)
