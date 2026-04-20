from __future__ import annotations

import requests

from app.config import Settings


def build_session(settings: Settings) -> requests.Session:
    session = requests.Session()
    session.verify = settings.http_verify
    session.headers.update({"User-Agent": "local-rag-paper-digest/1.0"})
    return session
