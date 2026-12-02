"""Result of inventorying the configured raw market universe."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DownloadPlan:
    """The full ordered artifact set and the symbols each venue still needs to fetch."""

    files: tuple[Path, ...]
    requested: dict[str, tuple[str, ...]]
