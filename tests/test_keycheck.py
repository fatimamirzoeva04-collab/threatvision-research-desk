"""Tests for the key check that need no real key and no internet."""

from research_desk.keycheck import check_key, mask


def test_mask_hides_the_middle_of_the_key():
    key = "sk-ant-api03-SECRETSECRETSECRET-ab12"
    masked = mask(key)
    assert "SECRET" not in masked
    assert masked.endswith("ab12")


def test_missing_key_is_reported(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    ok, message = check_key()
    assert not ok
    assert "No key found" in message


def test_wrong_format_key_is_reported_without_showing_it(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "my-secret-password-1234")
    ok, message = check_key()
    assert not ok
    assert "my-secret-password" not in message
