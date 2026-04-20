from __future__ import annotations

import json

from app.config import Settings
from app.modeling import build_summary_prompt, generate_text, load_model


REQUIRED_SECTIONS = [
    "一句话结论",
    "研究问题",
    "方法亮点",
    "适用场景",
    "局限与风险",
    "是否值得关注",
]
INVALID_SNIPPETS = ["...", "：...", "高/中/低", "并说明原因"]


def run_eval(settings: Settings) -> dict:
    bundle = load_model(settings, use_adapter=True)
    cases = [json.loads(line) for line in settings.eval_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    results = []

    for case in cases:
        prompt = build_summary_prompt(
            title=case["title"],
            abstract=case["abstract"],
            pdf_excerpt=case["pdf_excerpt"],
        )
        text = generate_text(
            bundle,
            prompt,
            max_new_tokens=settings.generation_max_new_tokens,
            temperature=settings.generation_temperature,
        )
        missing = [section for section in REQUIRED_SECTIONS if section not in text]
        has_placeholder = any(snippet in text for snippet in INVALID_SNIPPETS)
        passed = len(text) >= 120 and not missing and not has_placeholder
        results.append(
            {
                "title": case["title"],
                "passed": passed,
                "missing_sections": missing,
                "has_placeholder": has_placeholder,
                "preview": text[:500],
            }
        )

    report = {
        "passed": all(item["passed"] for item in results),
        "case_count": len(results),
        "results": results,
    }
    settings.eval_report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
