"""La regla de dependencia, verificada por un test y no por buena voluntad.

El dominio no puede conocer Flet ni asyncio. Si alguien lo importa desde la UI
esto no falla; si alguien lo importa *dentro* del dominio, falla acá.
"""

from __future__ import annotations

from pathlib import Path

import pytest

DOMAIN_DIR = Path(__file__).resolve().parents[1] / "src" / "playtuned" / "domain"

FORBIDDEN = ("import flet", "import asyncio", "import sqlite3", "import mutagen", "platformdirs")


@pytest.mark.parametrize("module_path", sorted(DOMAIN_DIR.glob("*.py")), ids=lambda p: p.name)
def test_domain_has_no_framework_or_infrastructure_imports(module_path: Path) -> None:
    source = module_path.read_text(encoding="utf-8")

    for forbidden in FORBIDDEN:
        assert forbidden not in source, f"{module_path.name} no puede usar '{forbidden}'"
