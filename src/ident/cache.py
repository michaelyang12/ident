from __future__ import annotations

import hashlib
import json
from pathlib import Path

DEFAULT_CACHE_DIR = Path.home() / ".cache" / "ident"


def make_cache_key(content: bytes, deep: bool, model: str) -> str:
    h = hashlib.sha256()
    h.update(content)
    h.update(b"\x00deep\x00" if deep else b"\x00default\x00")
    h.update(model.encode())
    return h.hexdigest()


class ResponseCache:
    def __init__(self, cache_dir: Path = DEFAULT_CACHE_DIR):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def get(self, key: str) -> str | None:
        p = self._path(key)
        if not p.exists():
            return None
        data = json.loads(p.read_text())
        return data.get("response")

    def set(self, key: str, response: str) -> None:
        p = self._path(key)
        p.write_text(json.dumps({"response": response}) + "\n")
