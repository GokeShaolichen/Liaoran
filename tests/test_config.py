import pytest
import config


def test_version():
    assert config.VERSION == '3.1.0'


def test_app_name():
    assert config.APP_NAME == '了然'


def test_database_path_exists():
    assert hasattr(config, 'DATABASE_PATH')


def test_role_permissions():
    assert 'STUDENT' in config.ROLE_PERMISSIONS
    assert 'TEACHER' in config.ROLE_PERMISSIONS
