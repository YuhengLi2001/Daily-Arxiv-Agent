from __future__ import annotations

from dataclasses import dataclass
import imaplib
import time
import smtplib
import ssl


@dataclass(slots=True)
class MailProbeConfig:
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    imap_host: str
    imap_port: int
    recipient: str


def probe_smtp_login(config: MailProbeConfig) -> dict:
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(config.smtp_host, config.smtp_port, timeout=20, context=context) as server:
        server.login(config.smtp_username, config.smtp_password)
        return {"smtp_login": True, "smtp_host": config.smtp_host, "smtp_port": config.smtp_port}


def probe_imap_login(config: MailProbeConfig) -> dict:
    with imaplib.IMAP4_SSL(config.imap_host, config.imap_port, timeout=20) as client:
        status, _ = client.login(config.smtp_username, config.smtp_password)
        if status != "OK":
            raise RuntimeError(f"IMAP login failed: {status}")
        client.logout()
    return {"imap_login": True, "imap_host": config.imap_host, "imap_port": config.imap_port}


def send_test_email(config: MailProbeConfig, subject: str, body: str) -> dict:
    message = (
        f"From: {config.smtp_username}\r\n"
        f"To: {config.recipient}\r\n"
        f"Subject: {subject}\r\n"
        "\r\n"
        f"{body}\r\n"
    )
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(config.smtp_host, config.smtp_port, timeout=20, context=context) as server:
        server.login(config.smtp_username, config.smtp_password)
        server.sendmail(config.smtp_username, [config.recipient], message.encode("utf-8"))
    return {"sent": True, "recipient": config.recipient, "subject": subject}


def wait_for_inbox_subject(
    config: MailProbeConfig,
    subject: str,
    mailbox: str = "INBOX",
    timeout_seconds: int = 60,
    poll_interval: int = 5,
) -> dict:
    deadline = time.time() + timeout_seconds
    with imaplib.IMAP4_SSL(config.imap_host, config.imap_port, timeout=20) as client:
        status, _ = client.login(config.smtp_username, config.smtp_password)
        if status != "OK":
            raise RuntimeError(f"IMAP login failed: {status}")

        while time.time() < deadline:
            select_status, _ = client.select(mailbox)
            if select_status != "OK":
                raise RuntimeError(f"Failed to select mailbox: {mailbox}")

            search_status, data = client.search(None, "HEADER", "Subject", f'"{subject}"')
            if search_status == "OK" and data and data[0].strip():
                message_ids = data[0].decode("utf-8").split()
                client.logout()
                return {
                    "found": True,
                    "mailbox": mailbox,
                    "subject": subject,
                    "message_count": len(message_ids),
                }
            time.sleep(poll_interval)

        client.logout()
    return {"found": False, "mailbox": mailbox, "subject": subject}
