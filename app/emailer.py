from __future__ import annotations

from email.message import EmailMessage
from pathlib import Path
import mimetypes
import smtplib

from app.config import Settings


def build_message(
    settings: Settings,
    subject: str,
    body: str,
    attachments: list[Path],
) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_sender or settings.smtp_username
    msg["To"] = settings.smtp_recipient
    msg.set_content(body)

    for path in attachments:
        mime_type, _ = mimetypes.guess_type(path.name)
        maintype, subtype = (mime_type or "application/octet-stream").split("/", 1)
        with path.open("rb") as handle:
            msg.add_attachment(
                handle.read(),
                maintype=maintype,
                subtype=subtype,
                filename=path.name,
            )
    return msg


def send_message(settings: Settings, msg: EmailMessage) -> str | None:
    if settings.mail_dry_run:
        target = settings.outputs_dir / "last_email_preview.eml"
        target.write_bytes(bytes(msg))
        return str(target)

    if not all([settings.smtp_host, settings.smtp_username, settings.smtp_password, settings.smtp_recipient]):
        raise ValueError("SMTP configuration is incomplete. Please fill .env first.")

    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=60) as server:
            server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=60) as server:
            if settings.smtp_use_starttls:
                server.starttls()
            server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
    return None
