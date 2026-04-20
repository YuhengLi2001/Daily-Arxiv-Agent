from __future__ import annotations

from datetime import date
from pathlib import Path

from app.agent_flow import WorkflowTrace
from app.arxiv_client import Paper, fetch_rag_papers
from app.config import Settings
from app.emailer import build_message, send_message
from app.modeling import build_summary_prompt, generate_text, load_model
from app.pdf_utils import download_pdf, extract_pdf_excerpt
from app.quality_gate import ensure_model_qualified
from app.state import load_sent_ids, save_sent_ids


def _safe_name(name: str) -> str:
    bad = '<>:"/\\|?*'
    table = str.maketrans({char: "_" for char in bad})
    return name.translate(table)


def _build_email_body(target_date: date, items: list[tuple[Paper, str]]) -> str:
    blocks = [f"arXiv RAG 日报 - {target_date.isoformat()}", ""]
    for index, (paper, summary) in enumerate(items, start=1):
        blocks.append(f"{index}. {paper.title}")
        blocks.append(f"作者：{', '.join(paper.authors[:6])}")
        blocks.append(f"论文链接：{paper.entry_url}")
        blocks.append(f"PDF：{paper.pdf_url}")
        blocks.append(summary)
        blocks.append("")
    return "\n".join(blocks).strip()


def _maybe_trim_attachments(settings: Settings, attachments: list[Path]) -> list[Path]:
    budget = settings.email_max_attach_mb * 1024 * 1024
    chosen: list[Path] = []
    total = 0
    for path in attachments:
        size = path.stat().st_size
        if total + size > budget:
            break
        chosen.append(path)
        total += size
    return chosen


def run_daily_digest(settings: Settings, target_date: date | None = None) -> dict:
    target_date = target_date or date.today()
    trace = WorkflowTrace(workflow_name="daily_rag_digest")

    gate_step = trace.start_step("quality-gate-agent", "ensure_model_qualified")
    gate_report = ensure_model_qualified(settings)
    gate_step.finish("completed", passed=gate_report.get("passed"), case_count=gate_report.get("case_count"))

    scout_step = trace.start_step("paper-scout-agent", "fetch_and_filter_papers", target_date=target_date.isoformat())
    sent_ids = load_sent_ids(settings)
    papers = [paper for paper in fetch_rag_papers(settings, target_date=target_date) if paper.paper_id not in sent_ids]
    papers = papers[: settings.arxiv_max_results]
    scout_step.finish("completed", discovered=len(papers), skipped=len(sent_ids))

    model_step = trace.start_step("summary-agent", "load_local_model")
    bundle = load_model(settings, use_adapter=True)
    model_step.finish("completed", model_id=settings.model_id, adapter_dir=str(settings.adapter_dir))
    day_dir = settings.downloads_dir / target_date.isoformat()
    day_dir.mkdir(parents=True, exist_ok=True)

    summarized: list[tuple[Paper, str]] = []
    attachments: list[Path] = []

    for paper in papers:
        ingest_step = trace.start_step("pdf-ingest-agent", "download_and_extract_pdf", paper_id=paper.paper_id, title=paper.title)
        pdf_path = day_dir / f"{paper.paper_id}_{_safe_name(paper.title)[:80]}.pdf"
        pdf_path = download_pdf(settings, paper.pdf_url, pdf_path)
        excerpt = extract_pdf_excerpt(pdf_path)
        ingest_step.finish("completed", pdf_path=str(pdf_path), excerpt_chars=len(excerpt))

        summary_step = trace.start_step("summary-agent", "summarize_paper", paper_id=paper.paper_id, title=paper.title)
        prompt = build_summary_prompt(paper.title, paper.summary, excerpt[: settings.summary_max_chars])
        summary = generate_text(
            bundle,
            prompt,
            max_new_tokens=settings.generation_max_new_tokens,
            temperature=settings.generation_temperature,
        )
        summary_step.finish("completed", summary_chars=len(summary))
        summarized.append((paper, summary))
        attachments.append(pdf_path)

    compose_step = trace.start_step("mailer-agent", "compose_digest_email")
    body = _build_email_body(target_date, summarized)
    subject = f"arXiv RAG 日报 {target_date.isoformat()} ({len(summarized)} 篇)"
    used_attachments = _maybe_trim_attachments(settings, attachments)
    message = build_message(
        settings,
        subject=subject,
        body=body or f"{target_date.isoformat()} 没有检索到新的 RAG 论文。",
        attachments=used_attachments,
    )
    compose_step.finish("completed", paper_count=len(summarized), attachment_count=len(used_attachments), subject=subject)

    send_step = trace.start_step("mailer-agent", "send_digest_email")
    preview_path = send_message(settings, message)
    send_step.finish("completed", dry_run=settings.mail_dry_run, preview_path=preview_path)

    report_path = settings.outputs_dir / f"digest_{target_date.isoformat()}.md"
    report_path.write_text(
        body if body else f"{target_date.isoformat()} 没有检索到新的 RAG 论文。",
        encoding="utf-8",
    )
    save_sent_ids(settings, sent_ids | {paper.paper_id for paper, _ in summarized})
    workflow_path = trace.save(settings.outputs_dir / f"workflow_{target_date.isoformat()}.json")

    return {
        "target_date": target_date.isoformat(),
        "paper_count": len(summarized),
        "report_path": str(report_path),
        "email_preview_path": preview_path,
        "attachments_used": [str(path) for path in used_attachments],
        "workflow_path": str(workflow_path),
    }
