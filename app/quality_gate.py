from __future__ import annotations

import json

from app.config import Settings
from app.eval_model import run_eval


def ensure_model_qualified(settings: Settings) -> dict:
    if settings.eval_report_file.exists():
        report = json.loads(settings.eval_report_file.read_text(encoding="utf-8"))
        if report.get("passed") is True:
            return report

    report = run_eval(settings)
    if not report.get("passed"):
        raise RuntimeError("Model quality gate failed. Refusing to send digest email.")
    return report
