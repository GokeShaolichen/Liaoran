import pytest
import os
import tempfile
import json
import config
from utils.export_helper import ExportHelper


@pytest.fixture(autouse=True)
def isolate_export_dirs(tmp_path, monkeypatch):
    """测试文件写入临时目录，不访问真实用户数据目录。"""
    monkeypatch.setattr(config, 'OUTPUT_DIR', str(tmp_path / 'output'))
    monkeypatch.setattr(config, 'EXPORT_DIR', str(tmp_path / 'export'))


def test_safe_filename():
    helper = ExportHelper()
    assert helper._safe_filename('test/file') == 'test_file'
    assert helper._safe_filename('test:file') == 'test_file'
    assert helper._safe_filename('normal') == 'normal'


def test_export_to_json():
    helper = ExportHelper()
    data = {'name': '张三', 'score': 95}
    filepath = helper.export_to_json(data)
    assert os.path.exists(filepath)
    with open(filepath, 'r', encoding='utf-8') as f:
        loaded = json.load(f)
    assert loaded == data
    os.remove(filepath)


def test_export_to_csv():
    helper = ExportHelper()
    data = [{'name': '张三', 'score': 95}, {'name': '李四', 'score': 88}]
    filepath = helper.export_to_csv(data)
    assert os.path.exists(filepath)
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    assert '张三' in content
    assert '李四' in content
    os.remove(filepath)
