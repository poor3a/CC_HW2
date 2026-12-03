"""File-backed FIFO shared by the app replicas."""

import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

if os.name == "nt":
    import msvcrt
else:
    import fcntl


@contextmanager
def _locked(path: Path):
    # All replicas lock the same inode, even after queue.txt is replaced.
    with path.with_suffix(".lock").open("a+b") as lock:
        if os.name == "nt":
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        yield  # Closing the descriptor releases the lock, including on exceptions.


def validate_name(name: str) -> str:
    if not isinstance(name, str) or "\n" in name or "\r" in name:
        raise ValueError("invalid name")
    name = name.strip()
    if not 1 <= len(name) <= 40:
        raise ValueError("invalid name")
    return name


def join(path: str | Path, name: str) -> int:
    """Append a name and return the resulting queue length."""
    name = validate_name(name)
    path = Path(path)
    with _locked(path), path.open("a+", encoding="utf-8", newline="") as queue:
        queue.seek(0)
        lines = queue.readlines()
        separator = "\n" if lines and not lines[-1].endswith(("\n", "\r")) else ""
        queue.write(f"{separator}{name}\n")
        return len(lines) + 1


def take(path: str | Path) -> str:
    """Remove and return the oldest name."""
    path = Path(path)
    if not path.parent.exists():
        raise LookupError("empty")
    with _locked(path):
        try:
            with path.open(encoding="utf-8") as queue:
                first = queue.readline()
                remaining = queue.read()
        except FileNotFoundError as error:
            raise LookupError("empty") from error
        if not first:
            raise LookupError("empty")

        temporary_path = None
        try:
            with NamedTemporaryFile(
                dir=path.parent, mode="w", encoding="utf-8", newline="\n", delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(remaining)
            os.replace(temporary_path, path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
        return first.rstrip("\n")
