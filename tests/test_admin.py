import os
import sys
import json
import pytest
import tempfile
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from admin.config_editor import ConfigEditor


@pytest.fixture
def temp_config():
    """创建临时配置文件"""
    tmpdir = tempfile.mkdtemp()
    config_path = os.path.join(tmpdir, 'config.json')
    config_data = {
        "app": {"name": "test", "version": "1.0.0"},
        "sites": {
            "test_site": {
                "name": "Test Site",
                "categories": [{"name": "Cat1", "url": "https://example.com"}]
            }
        },
        "spider": {"time_range_hours": 24}
    }
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config_data, f)
    yield config_path, config_data
    shutil.rmtree(tmpdir)


def test_load_config(temp_config):
    """测试加载配置"""
    config_path, expected = temp_config
    editor = ConfigEditor(config_path)
    data = editor.load()
    assert data == expected


def test_save_config_creates_backup(temp_config):
    """测试保存配置时创建备份"""
    config_path, _ = temp_config
    editor = ConfigEditor(config_path)
    new_data = {"app": {"name": "modified"}}
    editor.save(new_data)

    # 检查备份文件存在
    backup_files = [f for f in os.listdir(os.path.dirname(config_path)) if f.startswith('config.json.bak')]
    assert len(backup_files) >= 1


def test_save_invalid_json_raises_error(temp_config):
    """测试保存非法 JSON 时抛出错误"""
    config_path, _ = temp_config
    editor = ConfigEditor(config_path)
    # 模拟写入失败
    with pytest.raises(Exception):
        editor.save({"invalid": set()})  # set 不是 JSON 可序列化的


def test_get_sites(temp_config):
    """测试获取网站配置"""
    config_path, _ = temp_config
    editor = ConfigEditor(config_path)
    sites = editor.get_sites()
    assert "test_site" in sites
    assert sites["test_site"]["name"] == "Test Site"
