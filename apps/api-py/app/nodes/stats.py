from dataclasses import dataclass


@dataclass(frozen=True)
class SubtreeStats:
    folders: int
    files: int


@dataclass(frozen=True)
class ChildStats:
    id: str
    folders: int
    files: int
    bytes: int
