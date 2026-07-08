import pytest
import os
import tempfile
import json
from utils import activation


def test_is_trial_code():
    assert activation.is_trial_code('#0000') is True
    assert activation.is_trial_code('#1234') is True
    assert activation.is_trial_code('ABCDE') is False
    assert activation.is_trial_code('') is False


def test_trial_code_format():
    # 验证试用码格式
    import re
    assert re.match(r'^#\d{4}$', '#0000')
    assert not re.match(r'^#\d{4}$', '#000')
    assert not re.match(r'^#\d{4}$', '0000')


def test_activation_info_empty():
    info = activation.get_activation_info()
    assert isinstance(info, dict)
