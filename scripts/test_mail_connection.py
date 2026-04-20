from __future__ import annotations

from pathlib import Path
import json
import os
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

from app.mail_probe import (
    MailProbeConfig,
    probe_imap_login,
    probe_smtp_login,
    send_test_email,
    wait_for_inbox_subject,
)


def main() -> None:
    load_dotenv(ROOT / ".env")
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    recipient = os.getenv("SMTP_RECIPIENT", "").strip()
    smtp_host = os.getenv("SMTP_HOST", "smtp.163.com").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    imap_host = os.getenv("IMAP_HOST", "imap.163.com").strip()
    imap_port = int(os.getenv("IMAP_PORT", "993"))
    self_recipient = os.getenv("SELF_TEST_RECIPIENT", username).strip() or username
    external_recipient = os.getenv("EXTERNAL_TEST_RECIPIENT", "").strip()

    if not username:
        raise ValueError("SMTP_USERNAME is required.")
    if not password:
        raise ValueError("SMTP_PASSWORD is required.")
    if not recipient:
        raise ValueError("SMTP_RECIPIENT is required.")

    config = MailProbeConfig(
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_username=username,
        smtp_password=password,
        imap_host=imap_host,
        imap_port=imap_port,
        recipient=recipient,
    )

    result = {
        "smtp": probe_smtp_login(config),
        "imap": probe_imap_login(config),
    }

    self_subject = f"NETEASE-SELF-PROBE-{uuid4().hex[:10]}"
    self_body = "This is a self-delivery test email sent by local-rag-paper-digest."
    self_config = MailProbeConfig(
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_username=username,
        smtp_password=password,
        imap_host=imap_host,
        imap_port=imap_port,
        recipient=self_recipient,
    )
    result["self_send"] = send_test_email(self_config, subject=self_subject, body=self_body)
    result["self_verify"] = wait_for_inbox_subject(self_config, subject=self_subject)

    if external_recipient:
        external_subject = f"NETEASE-EXT-PROBE-{uuid4().hex[:10]}"
        external_body = "This is an external delivery test email sent by local-rag-paper-digest."
        external_config = MailProbeConfig(
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_username=username,
            smtp_password=password,
            imap_host=imap_host,
            imap_port=imap_port,
            recipient=external_recipient,
        )
        result["external_send"] = send_test_email(
            external_config,
            subject=external_subject,
            body=external_body,
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
