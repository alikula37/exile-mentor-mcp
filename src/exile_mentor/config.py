"""Runtime paths and settings.

Data lives outside the repository by default (OS user-data directory) because it
contains derived game data and a generated SQLite database. Override with the
``EXILE_MENTOR_DATA_DIR`` environment variable or ``--data-dir`` on the CLI.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "exile-mentor"
ENV_DATA_DIR = "EXILE_MENTOR_DATA_DIR"


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def raw_repoe(self) -> Path:
        return self.root / "raw" / "repoe"

    @property
    def manifest(self) -> Path:
        return self.root / "raw" / "manifest.json"

    @property
    def db(self) -> Path:
        return self.root / "exile_mentor.sqlite"


def resolve_paths(data_dir: str | os.PathLike[str] | None = None) -> Paths:
    if data_dir is not None:
        root = Path(data_dir)
    elif os.environ.get(ENV_DATA_DIR):
        root = Path(os.environ[ENV_DATA_DIR])
    else:
        root = Path(user_data_dir(APP_NAME))
    return Paths(root=root.expanduser().resolve())
