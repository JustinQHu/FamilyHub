"""Tests for ADMIN_EMAILS parsing in app.config.Settings (comma-separated form)."""
from app.config import Settings


def make_settings(admin_emails):
    # _env_file=None keeps the test independent of any local .env file.
    return Settings(_env_file=None, ADMIN_EMAILS=admin_emails)


class TestAdminEmailsParsing:
    def test_comma_separated_string(self):
        settings = make_settings("admin@example.com,ops@example.com")
        assert settings.ADMIN_EMAILS == ["admin@example.com", "ops@example.com"]
        assert settings.get_admin_emails() == ["admin@example.com", "ops@example.com"]

    def test_whitespace_and_case_normalized(self):
        settings = make_settings("  Admin@Example.COM ,  Member@Example.com  ")
        assert settings.ADMIN_EMAILS == ["admin@example.com", "member@example.com"]

    def test_empty_string_is_fail_closed(self):
        settings = make_settings("")
        assert settings.ADMIN_EMAILS == []
        assert settings.get_admin_emails() == []

    def test_whitespace_only_is_fail_closed(self):
        settings = make_settings("   ,  , ")
        assert settings.ADMIN_EMAILS == []
        assert settings.get_admin_emails() == []

    def test_empty_entries_dropped(self):
        settings = make_settings("admin@example.com,,ops@example.com,")
        assert settings.ADMIN_EMAILS == ["admin@example.com", "ops@example.com"]

    def test_list_input_normalized(self):
        settings = make_settings([" Admin@Example.com ", "", "ops@example.com"])
        assert settings.ADMIN_EMAILS == ["admin@example.com", "ops@example.com"]
        assert settings.get_admin_emails() == ["admin@example.com", "ops@example.com"]

    def test_default_is_empty(self):
        settings = Settings(_env_file=None)
        assert settings.ADMIN_EMAILS == []
        assert settings.get_admin_emails() == []
