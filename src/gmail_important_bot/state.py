from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SeenState:
    """Tracks messages that have already produced a notification."""

    path: Path
    seen_ids: set[str] = field(default_factory=set)

    @classmethod
    def load(cls, path: str | Path) -> "SeenState":
        state_path = Path(path)
        if not state_path.exists():
            return cls(path=state_path)

        with state_path.open("r", encoding="utf-8") as state_file:
            raw_state: Any = json.load(state_file)

        if not isinstance(raw_state, dict):
            raise ValueError(f"{state_path} must contain a JSON object")

        seen_ids = raw_state.get("seen_ids", [])
        if not isinstance(seen_ids, list) or not all(
            isinstance(item, str) for item in seen_ids
        ):
            raise ValueError(f"{state_path} seen_ids must be a list of strings")

        return cls(path=state_path, seen_ids=set(seen_ids))

    def is_seen(self, message_id: str) -> bool:
        return message_id in self.seen_ids

    def mark_seen(self, message_ids: set[str]) -> None:
        self.seen_ids.update(message_ids)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw_state = {"seen_ids": sorted(self.seen_ids)}
        with self.path.open("w", encoding="utf-8") as state_file:
            json.dump(raw_state, state_file, indent=2)
            state_file.write("\n")
