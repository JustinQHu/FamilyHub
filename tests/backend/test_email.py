from unittest.mock import MagicMock

import pytest

from app.utils import email


@pytest.mark.asyncio
async def test_smtp_uses_configured_sender_and_credentials(monkeypatch):
    monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "smtp")
    monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "sender@example.com")
    monkeypatch.setattr(email.settings, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(email.settings, "SMTP_PORT", 587)
    monkeypatch.setattr(email.settings, "SMTP_USE_TLS", True)
    monkeypatch.setattr(email.settings, "SMTP_USER", "smtp-user")
    monkeypatch.setattr(email.settings, "SMTP_PASSWORD", "smtp-password")
    smtp = MagicMock()
    server = smtp.return_value.__enter__.return_value
    monkeypatch.setattr(email.smtplib, "SMTP", smtp)

    provider = email.get_email_provider()
    assert await provider.send_email("recipient@example.com", "Subject", "<p>Hello</p>", "Hello")
    smtp.assert_called_once_with("smtp.example.com", 587)
    server.starttls.assert_called_once()
    server.login.assert_called_once_with("smtp-user", "smtp-password")
    message = server.send_message.call_args.args[0]
    assert message["From"] == "sender@example.com"
    assert message["To"] == "recipient@example.com"


@pytest.mark.asyncio
async def test_smtp_reports_send_failure(monkeypatch, caplog):
    monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "sender@example.com")
    smtp = MagicMock(side_effect=OSError("connection failed"))
    monkeypatch.setattr(email.smtplib, "SMTP", smtp)

    assert not await email.SMTPProvider().send_email("recipient@example.com", "Subject", "<p>Hello</p>")
    assert "connection failed" in caplog.text


@pytest.mark.asyncio
async def test_sendgrid_uses_configured_key_and_sender(monkeypatch):
    import sendgrid

    monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "sendgrid")
    monkeypatch.setattr(email.settings, "SENDGRID_API_KEY", "sendgrid-test-key")
    monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "sender@example.com")
    client = MagicMock()
    client.send.return_value.status_code = 202
    factory = MagicMock(return_value=client)
    monkeypatch.setattr(sendgrid, "SendGridAPIClient", factory)

    provider = email.get_email_provider()
    assert await provider.send_email("recipient@example.com", "Subject", "<p>Hello</p>", "Hello")
    factory.assert_called_once_with("sendgrid-test-key")
    message = client.send.call_args.args[0].get()
    assert message["from"]["email"] == "sender@example.com"
    assert message["personalizations"][0]["to"][0]["email"] == "recipient@example.com"
