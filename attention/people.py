"""Work out which names and addresses belong to the same person."""
import re
import unicodedata
from typing import Iterable

_SHARED_EMAILS = {"", "noreply@github.com"}


def _fold(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name)
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return " ".join(re.sub(r"\(.*?\)\s*$", "", plain).casefold().split())


def merge(pairs: Iterable[tuple[str, str]]) -> dict[tuple[str, str], int]:
    """Give each (name, email) an id, shared when the name or address matches."""
    parent: dict[str, str] = {}

    def find(key: str) -> str:
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    unique = list(dict.fromkeys(pairs))
    keys = []
    for name, email in unique:
        named, mailed = "n:" + _fold(name), "e:" + email.strip().casefold()
        usable = mailed[2:] not in _SHARED_EMAILS
        if named == "n:":
            keys.append(mailed)
            find(mailed)
            continue
        keys.append(named)
        find(named)
        if usable:
            parent[find(mailed)] = find(named)
    ids: dict[str, int] = {}
    return {pair: ids.setdefault(find(key), len(ids)) for pair, key in zip(unique, keys)}
