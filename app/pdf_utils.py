from __future__ import annotations

from pathlib import Path
import fitz

from app.config import Settings
from app.http_utils import build_session


def download_pdf(settings: Settings, pdf_url: str, target_path: Path) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists():
        return target_path

    session = build_session(settings)
    with session.get(pdf_url, timeout=120, stream=True) as response:
        response.raise_for_status()
        with target_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 64):
                if chunk:
                    handle.write(chunk)
    return target_path


def extract_pdf_excerpt(pdf_path: Path, max_pages: int = 2, max_chars: int = 3000) -> str:
    pieces: list[str] = []
    with fitz.open(pdf_path) as doc:
        for page_index in range(min(max_pages, doc.page_count)):
            pieces.append(doc[page_index].get_text("text"))
    text = "\n".join(pieces)
    compact = " ".join(text.split())
    return compact[:max_chars]
