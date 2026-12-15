"""Discovery of Dexed .syx cartridge files on disk."""

from __future__ import annotations

import pathlib
from typing import List


def find_cartridges(directory: "pathlib.Path | str") -> List[pathlib.Path]:
    """Return all ``.syx`` cartridge files under ``directory``, deterministically ordered.

    Cartridges may be nested in subdirectories, so files are sorted by their
    full path relative to ``directory`` to give a stable, repeatable index
    for CC30 to map onto.
    """
    directory = pathlib.Path(directory)
    if not directory.is_dir():
        return []
    return sorted(
        (path for path in directory.rglob("*.syx") if path.is_file()),
        key=lambda path: path.relative_to(directory).as_posix(),
    )
