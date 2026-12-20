"""Tests for email sending utility functions in app/utils/email.py."""
import logging
from unittest.mock import MagicMock, patch

import pytest

from app.utils import email


class TestGetEmailProvider:
    """Tests for get_email_provider factory."""

    def test_smtp_provider(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "smtp")
        provider = email.get_email_provider()
        assert isinstance(provider, email.SMTPProvider)

    def test_sendgrid_provider(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "sendgrid")
        monkeypatch.setattr(email.settings, "SENDGRID_API_KEY", "key")

        with patch("app.utils.email.SendGridProvider") as MockProvider:
            provider = email.get_email_provider()
            MockProvider.assert_called_once()

    def test_console_provider(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "console")
        provider = email.get_email_provider()
        assert isinstance(provider, email.ConsoleEmailProvider)

    def test_unknown_provider_raises(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "unknown")
        with pytest.raises(ValueError, match="Unknown email provider"):
            email.get_email_provider()

    def test_sendgrid_without_key_raises(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "sendgrid")
        monkeypatch.setattr(email.settings, "SENDGRID_API_KEY", "")
        with pytest.raises(ValueError, match="SendGrid API key not configured"):
            email.get_email_provider()


class TestConsoleEmailProvider:
    """Tests for console email provider."""

    @pytest.mark.asyncio
    async def test_console_provider_logs_and_returns_true(self, caplog):
        caplog.set_level(logging.INFO)
        provider = email.ConsoleEmailProvider()
        result = await provider.send_email(
            "to@example.com", "Subject", "<p>html</p>", "text"
        )
        assert result is True
        assert "EMAIL TO: to@example.com" in caplog.text
        assert "SUBJECT: Subject" in caplog.text


class TestSendGridProvider:
    """Tests for SendGrid email provider."""

    @pytest.mark.asyncio
    async def test_sendgrid_success(self, monkeypatch):
        import sendgrid as sendgrid_module
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "sendgrid")
        monkeypatch.setattr(email.settings, "SENDGRID_API_KEY", "test-key")
        monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "from@example.com")

        mock_sg = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 202
        mock_sg.send.return_value = mock_response
        monkeypatch.setattr(sendgrid_module, "SendGridAPIClient", MagicMock(return_value=mock_sg))

        provider = email.get_email_provider()
        result = await provider.send_email("to@example.com", "Subject", "<p>html</p>", "text")
        assert result is True

    @pytest.mark.asyncio
    async def test_sendgrid_failure_status(self, monkeypatch):
        import sendgrid as sendgrid_module
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "sendgrid")
        monkeypatch.setattr(email.settings, "SENDGRID_API_KEY", "test-key")
        monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "from@example.com")

        mock_sg = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_sg.send.return_value = mock_response
        monkeypatch.setattr(sendgrid_module, "SendGridAPIClient", MagicMock(return_value=mock_sg))

        provider = email.get_email_provider()
        result = await provider.send_email("to@example.com", "Subject", "<p>html</p>")
        assert result is False

    @pytest.mark.asyncio
    async def test_sendgrid_exception_returns_false(self, monkeypatch, caplog):
        import sendgrid as sendgrid_module
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "sendgrid")
        monkeypatch.setattr(email.settings, "SENDGRID_API_KEY", "test-key")
        monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "from@example.com")

        mock_sg = MagicMock()
        mock_sg.send.side_effect = RuntimeError("API error")
        monkeypatch.setattr(sendgrid_module, "SendGridAPIClient", MagicMock(return_value=mock_sg))

        provider = email.get_email_provider()
        result = await provider.send_email("to@example.com", "Subject", "<p>html</p>")
        assert result is False
        assert "API error" in caplog.text


class TestSMTPProvider:
    """Tests for SMTP email provider."""

    @pytest.mark.asyncio
    async def test_smtp_sends_with_tls(self, monkeypatch):
        monkeypatch.setattr(email.settings, "SMTP_HOST", "smtp.example.com")
        monkeypatch.setattr(email.settings, "SMTP_PORT", 587)
        monkeypatch.setattr(email.settings, "SMTP_USE_TLS", True)
        monkeypatch.setattr(email.settings, "SMTP_USER", "user")
        monkeypatch.setattr(email.settings, "SMTP_PASSWORD", "pass")
        monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "from@example.com")

        smtp = MagicMock()
        server = smtp.return_value.__enter__.return_value
        monkeypatch.setattr(email.smtplib, "SMTP", smtp)

        provider = email.SMTPProvider()
        result = await provider.send_email("to@example.com", "Subject", "<p>html</p>", "text")
        assert result is True
        server.starttls.assert_called_once()
        server.login.assert_called_once_with("user", "pass")

    @pytest.mark.asyncio
    async def test_smtp_without_credentials(self, monkeypatch):
        monkeypatch.setattr(email.settings, "SMTP_HOST", "smtp.example.com")
        monkeypatch.setattr(email.settings, "SMTP_PORT", 587)
        monkeypatch.setattr(email.settings, "SMTP_USE_TLS", False)
        monkeypatch.setattr(email.settings, "SMTP_USER", "")
        monkeypatch.setattr(email.settings, "SMTP_PASSWORD", "")
        monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "from@example.com")

        smtp = MagicMock()
        server = smtp.return_value.__enter__.return_value
        monkeypatch.setattr(email.smtplib, "SMTP", smtp)

        provider = email.SMTPProvider()
        result = await provider.send_email("to@example.com", "Subject", "<p>html</p>")
        assert result is True
        server.login.assert_not_called()

    @pytest.mark.asyncio
    async def test_smtp_exception_returns_false(self, monkeypatch, caplog):
        monkeypatch.setattr(email.settings, "SMTP_HOST", "smtp.example.com")
        monkeypatch.setattr(email.settings, "SMTP_PORT", 587)
        monkeypatch.setattr(email.settings, "SMTP_USE_TLS", True)
        monkeypatch.setattr(email.settings, "EMAILS_FROM_EMAIL", "from@example.com")

        smtp = MagicMock(side_effect=OSError("connection failed"))
        monkeypatch.setattr(email.smtplib, "SMTP", smtp)

        provider = email.SMTPProvider()
        result = await provider.send_email("to@example.com", "Subject", "<p>html</p>")
        assert result is False
        assert "connection failed" in caplog.text


class TestEmailFunctions:
    """Tests for high-level email sending functions."""

    @pytest.mark.asyncio
    async def test_send_verification_code_email(self, monkeypatch, caplog):
        import logging
        caplog.set_level(logging.INFO)
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "console")
        monkeypatch.setattr(email.settings, "EMAIL_VERIFICATION_EXPIRE_MINUTES", 10)

        result = await email.send_verification_code_email("user@example.com", "123456")
        assert result is True
        assert "123456" in caplog.text
        assert "user@example.com" in caplog.text

    @pytest.mark.asyncio
    async def test_send_family_invitation_email(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "console")
        monkeypatch.setattr(email.settings, "FRONTEND_URL", "https://example.com")

        result = await email.send_family_invitation_email(
            "invitee@example.com", "Alice", "Smith Family", "https://example.com/invite/abc"
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_send_invitation_email(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "console")
        monkeypatch.setattr(email.settings, "FRONTEND_URL", "https://example.com")

        result = await email.send_invitation_email("invitee@example.com", "Smith Family", "abc123")
        assert result is True

    @pytest.mark.asyncio
    async def test_get_email_client_caches_instance(self, monkeypatch):
        monkeypatch.setattr(email.settings, "EMAIL_PROVIDER", "console")
        client1 = await email.get_email_client()
        client2 = await email.get_email_client()
        assert client1 is client2
