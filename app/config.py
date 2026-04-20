from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class Settings:
    root: Path = ROOT
    model_id: str = os.getenv("MODEL_ID", "Qwen/Qwen2.5-0.5B-Instruct")
    force_cpu: bool = _as_bool(os.getenv("FORCE_CPU"), True)
    arxiv_query: str = os.getenv(
        "ARXIV_QUERY",
        '(all:"retrieval augmented generation" OR all:"retrieval-augmented generation" OR all:"retrieval augmented" OR all:"retrieval-augmented" OR all:graphrag OR all:"graph rag" OR ti:RAG OR abs:RAG) AND (cat:cs.AI OR cat:cs.CL OR cat:cs.IR OR cat:cs.LG)',
    )
    arxiv_max_results: int = int(os.getenv("ARXIV_MAX_RESULTS", "8"))
    arxiv_lookback_days: int = int(os.getenv("ARXIV_LOOKBACK_DAYS", "1"))
    http_verify: bool = _as_bool(os.getenv("HTTP_VERIFY"), False)
    email_max_attach_mb: int = int(os.getenv("EMAIL_MAX_ATTACH_MB", "22"))
    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_port: int = int(os.getenv("SMTP_PORT", "465"))
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_sender: str = os.getenv("SMTP_SENDER", "")
    smtp_recipient: str = os.getenv("SMTP_RECIPIENT", "")
    smtp_use_ssl: bool = _as_bool(os.getenv("SMTP_USE_SSL"), True)
    smtp_use_starttls: bool = _as_bool(os.getenv("SMTP_USE_STARTTLS"), False)
    mail_dry_run: bool = _as_bool(os.getenv("MAIL_DRY_RUN"), True)
    summary_max_chars: int = int(os.getenv("SUMMARY_MAX_CHARS", "6000"))
    generation_max_new_tokens: int = int(os.getenv("GENERATION_MAX_NEW_TOKENS", "420"))
    generation_temperature: float = float(os.getenv("GENERATION_TEMPERATURE", "0.2"))

    @property
    def third_party_dir(self) -> Path:
        return self.root / "third_party"

    @property
    def models_dir(self) -> Path:
        return self.root / "models"

    @property
    def base_model_dir(self) -> Path:
        return self.models_dir / "base" / self.model_id.replace("/", "__")

    @property
    def adapter_dir(self) -> Path:
        return self.models_dir / "adapters" / "rag_digest_lora"

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def train_file(self) -> Path:
        return self.data_dir / "finetune" / "rag_digest_train.jsonl"

    @property
    def eval_file(self) -> Path:
        return self.data_dir / "finetune" / "rag_digest_eval.jsonl"

    @property
    def downloads_dir(self) -> Path:
        return self.root / "downloads" / "papers"

    @property
    def outputs_dir(self) -> Path:
        return self.root / "outputs"

    @property
    def state_dir(self) -> Path:
        return self.root / "state"

    @property
    def state_file(self) -> Path:
        return self.state_dir / "sent_papers.json"

    @property
    def eval_report_file(self) -> Path:
        return self.outputs_dir / "eval_report.json"

    def ensure_dirs(self) -> None:
        for path in [
            self.third_party_dir,
            self.models_dir,
            self.base_model_dir.parent,
            self.adapter_dir.parent,
            self.data_dir / "finetune",
            self.downloads_dir,
            self.outputs_dir,
            self.state_dir,
            self.root / "configs" / "llamafactory",
            self.root / "scripts",
        ]:
            path.mkdir(parents=True, exist_ok=True)


def load_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
