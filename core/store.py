from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class LocalStore:
    """
    Local-first JSON storage.

    - Stores files under `data_dir`
    - Keeps app state on-device / on-disk
    - Designed to be swapped with encrypted storage later
    """
    data_dir: Path

    def __post_init__(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, filename: str) -> Path:
        # prevent path traversal
        filename = filename.replace("..", "").lstrip("/\\")
        return self.data_dir / filename

    def load_json(self, filename: str, default: Any) -> Any:
        p = self._path(filename)
        if not p.exists():
            return default
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[store] load failed {filename}: {e}")
            return default

    def save_json(self, filename: str, obj: Any) -> None:
        p = self._path(filename)
        try:
            p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            print(f"[store] save failed {filename}: {e}")

    def delete(self, filename: str) -> None:
        p = self._path(filename)
        try:
            if p.exists():
                p.unlink()
        except Exception as e:
            print(f"[store] delete failed {filename}: {e}")

    def delete_all(self) -> None:
        """
        Delete all json files in the data directory.
        """
        try:
            for p in self.data_dir.glob("*.json"):
                try:
                    p.unlink()
                except Exception:
                    pass
        except Exception as e:
            print(f"[store] delete_all failed: {e}")
