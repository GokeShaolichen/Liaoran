import pytest
from utils import security


def test_sanitize_input():
    assert security.sanitize_input("hello") == "hello"
    assert security.sanitize_input("<script>") != "<script>"
    assert "eval" not in security.sanitize_input("evaluate")


def test_verify_developer(monkeypatch):
    bcrypt = pytest.importorskip('bcrypt')
    password = 'unit-test-password'
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    monkeypatch.setattr(security.config, 'DEVELOPER_PASSWORD_HASH', password_hash)

    assert security.verify_developer(password) is True
    assert security.verify_developer('wrong') is False
