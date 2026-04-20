from __future__ import annotations

import json

from app.config import Settings


def load_sent_ids(settings: Settings) -> set[str]:
    if not settings.state_file.exists():
        return set()
    data = json.loads(settings.state_file.read_text(encoding="utf-8"))
    return set(data.get("paper_ids", []))


def save_sent_ids(settings: Settings, paper_ids: set[str]) -> None:
    payload = {"paper_ids": sorted(paper_ids)}
    settings.state_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
