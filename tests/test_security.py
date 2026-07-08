import pytest
from utils import security


def test_sanitize_input():
    assert security.sanitize_input("hello") == "hello"
    assert security.sanitize_input("<script>") != "<script>"
    assert "eval" not in security.sanitize_input("evaluate")


def test_verify_developer():
    # 使用正确的密码应该返回 True
    assert security.verify_developer('985211kaliloveskivybutkylinisnothappy3.1415926') is True
    assert security.verify_developer('wrong') is False
