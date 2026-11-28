import re

import pytest
import config


def test_version():
    assert re.fullmatch(r'\d+\.\d+(?:\.\d+)?', config.VERSION)


def test_app_name():
    assert config.APP_NAME == '了然'


def test_database_path_exists():
    assert hasattr(config, 'DATABASE_PATH')


def test_role_permissions():
    assert 'STUDENT' in config.ROLE_PERMISSIONS
    assert 'TEACHER' in config.ROLE_PERMISSIONS
