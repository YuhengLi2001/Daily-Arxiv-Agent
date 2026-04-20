from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import re
from urllib.parse import quote
import xml.etree.ElementTree as ET

from app.config import Settings
from app.http_utils import build_session


ARXIV_API = "https://export.arxiv.org/api/query"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
RAG_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"retrieval[- ]augmented",
        r"retrieval augmented generation",
        r"\brag\b",
        r"\bgraphrag\b",
        r"graph rag",
    ]
]


@dataclass(slots=True)
class Paper:
    paper_id: str
    title: str
    summary: str
    authors: list[str]
    published: str
    updated: str
    pdf_url: str
    entry_url: str


def _parse_arxiv_date(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def _looks_like_rag_paper(title: str, summary: str) -> bool:
    haystack = f"{title}\n{summary}"
    return any(pattern.search(haystack) for pattern in RAG_PATTERNS)


def fetch_rag_papers(settings: Settings, target_date: date | None = None) -> list[Paper]:
    session = build_session(settings)
    target_date = target_date or date.today()
    earliest = target_date - timedelta(days=max(settings.arxiv_lookback_days - 1, 0))
    query = quote(settings.arxiv_query, safe="():\" ")
    url = (
        f"{ARXIV_API}?search_query={query}"
        f"&sortBy=submittedDate&sortOrder=descending&start=0&max_results={settings.arxiv_max_results}"
    )
    response = session.get(url, timeout=60)
    response.raise_for_status()

    root = ET.fromstring(response.text)
    papers: list[Paper] = []
    for entry in root.findall("atom:entry", ATOM_NS):
        published = entry.findtext("atom:published", default="", namespaces=ATOM_NS)
        updated = entry.findtext("atom:updated", default="", namespaces=ATOM_NS)
        published_dt = _parse_arxiv_date(published)
        if published_dt.date() < earliest or published_dt.date() > target_date:
            continue

        links = entry.findall("atom:link", ATOM_NS)
        pdf_url = ""
        entry_url = entry.findtext("atom:id", default="", namespaces=ATOM_NS)
        for link in links:
            href = link.attrib.get("href", "")
            title = link.attrib.get("title", "")
            if title == "pdf" or href.endswith(".pdf"):
                pdf_url = href if href.endswith(".pdf") else f"{href}.pdf"
        if not pdf_url and entry_url:
            pdf_url = entry_url.replace("/abs/", "/pdf/") + ".pdf"

        papers.append(
            Paper(
                paper_id=(entry_url.rsplit("/", 1)[-1] or "").replace("v1", ""),
                title=" ".join(entry.findtext("atom:title", default="", namespaces=ATOM_NS).split()),
                summary=" ".join(entry.findtext("atom:summary", default="", namespaces=ATOM_NS).split()),
                authors=[
                    author.findtext("atom:name", default="", namespaces=ATOM_NS)
                    for author in entry.findall("atom:author", ATOM_NS)
                ],
                published=published,
                updated=updated,
                pdf_url=pdf_url,
                entry_url=entry_url,
            )
        )
    return [paper for paper in papers if _looks_like_rag_paper(paper.title, paper.summary)]
