from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

SAVE_EXTENSIONS = {".gm1", ".cgm", ".tut"}


@dataclass
class SaveEntry:
    path: Path
    modified: datetime
    snapshot: dict | None = None
    error: str | None = None

    @property
    def label(self) -> str:
        state = "⚠ No analizado" if self.error else ("✓ Analizado" if self.snapshot else "Pendiente")
        return f"{self.path.name}  ·  {self.modified:%Y-%m-%d %H:%M}  ·  {state}"


def discover_saves(folder: str | Path) -> list[SaveEntry]:
    root = Path(folder)
    files = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SAVE_EXTENSIONS]
    return [SaveEntry(p, datetime.fromtimestamp(p.stat().st_mtime)) for p in sorted(files, key=lambda x: x.stat().st_mtime)]


def parse_save(path: str | Path) -> dict:
    """Export h3sed hero data as JSON and attach file metadata.

    h3sed currently exports hero records; date/map metadata is not consistently
    exposed by that export, so those fields remain unset until a save fixture
    can validate the format-specific extraction.
    """
    executable = shutil.which("h3sed")
    if not executable and getattr(sys, "frozen", False):
        companion = Path(sys.executable).resolve().with_name("h3sed")
        if companion.is_file():
            executable = str(companion)
    if not executable:
        raise RuntimeError("No se encontró h3sed. Instálalo con: pip install h3sed")
    result = subprocess.run(
        [executable, "export", "--format", "json", str(path)],
        check=True, capture_output=True, text=True, timeout=90,
    )
    try:
        exported = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("h3sed no devolvió JSON válido: " + result.stderr[-500:]) from exc
    return {
        "file": Path(path).name,
        "modified": datetime.fromtimestamp(Path(path).stat().st_mtime).isoformat(),
        "game_date": None,
        "map_name": None,
        "heroes": exported,
        "resources": {},
        "towns": [],
    }
