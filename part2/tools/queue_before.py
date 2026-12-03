"""Unprotected baseline for the 200-request experiment only."""

from pathlib import Path
from time import sleep


def validate_name(name):
    if not isinstance(name, str) or "\n" in name or "\r" in name:
        raise ValueError("invalid name")
    name = name.strip()
    if not 1 <= len(name) <= 40:
        raise ValueError("invalid name")
    return name


def join(path, name):
    name = validate_name(name)
    path = Path(path)
    with path.open("a+", encoding="utf-8") as queue:
        queue.seek(0)
        ticket = len(queue.readlines()) + 1
        sleep(0.02)  # Make competing reads visible in the experiment.
        queue.write(f"{name}\n")
        return ticket


def take(path):
    path = Path(path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as error:
        raise LookupError("empty") from error
    if not lines:
        raise LookupError("empty")
    path.write_text("".join(f"{line}\n" for line in lines[1:]), encoding="utf-8")
    return lines[0]
