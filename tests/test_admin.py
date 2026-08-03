import os
import sys
import json
import pytest
import tempfile
import shutil

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from admin.config_editor import ConfigEditor
from admin.site_tester import SiteTester
from admin.crawler_runner import CrawlerRunner
from admin.status_monitor import StatusMonitor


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


def test_validate_url_invalid():
    """测试无效 URL 验证"""
    tester = SiteTester()
    assert tester.validate_url("not_a_url") is False
    assert tester.validate_url("ftp://example.com") is False
    assert tester.validate_url("https://example.com") is True
    assert tester.validate_url("http://example.com/path") is True


def test_classify_page_static():
    """测试静态页面识别"""
    tester = SiteTester()
    html = '''
    <html>
    <head><title>新闻列表</title></head>
    <body>
        <a href="/article/1">文章1</a>
        <a href="/article/2">文章2</a>
        <a href="/article/3">文章3</a>
        <a href="/article/4">文章4</a>
        <a href="/article/5">文章5</a>
    </body>
    </html>
    '''
    result = tester.classify_page(html)
    assert result['is_simple_page'] is True
    assert result['link_count'] >= 5
    assert result['is_dynamic'] is False


def test_classify_page_dynamic():
    """测试动态页面识别"""
    tester = SiteTester()
    html = '''
    <html>
    <head>
        <title>JS加载页面</title>
        <script src="app.js"></script>
    </head>
    <body>
        <div id="content"></div>
    </body>
    </html>
    '''
    result = tester.classify_page(html)
    assert result['is_simple_page'] is False
    assert result['is_dynamic'] is True


def test_crawler_runner_init():
    """测试爬虫运行器初始化"""
    runner = CrawlerRunner()
    assert runner.logs_dir is not None
    assert runner.project_root is not None


def test_get_task_status_not_found():
    """测试获取不存在的任务状态"""
    runner = CrawlerRunner()
    status = runner.get_task_status("non_existent_task")
    assert status['status'] == 'not_found'


def test_status_monitor_init():
    """测试状态监控器初始化"""
    monitor = StatusMonitor()
    assert monitor.project_root is not None
    assert monitor.new_data_dir is not None


def test_list_articles_empty():
    """测试空目录的文章列表"""
    monitor = StatusMonitor()
    # 使用一个肯定为空的目录
    monitor.new_data_dir = os.path.join(tempfile.gettempdir(), 'empty_dir_for_test')
    os.makedirs(monitor.new_data_dir, exist_ok=True)
    articles = monitor.list_recent_articles(limit=10)
    assert isinstance(articles, list)


def test_get_allowed_domains_from_spider_node():
    """测试从 spider.allowed_domains 读取白名单（实际位置）"""
    tmpdir = tempfile.mkdtemp()
    try:
        config_path = os.path.join(tmpdir, 'config.json')
        config_data = {
            "spider": {
                "allowed_domains": ["www.cnipa.gov.cn", "www.miit.gov.cn"]
            }
        }
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f)
        editor = ConfigEditor(config_path)
        domains = editor.get_allowed_domains()
        assert domains == ["www.cnipa.gov.cn", "www.miit.gov.cn"]
    finally:
        shutil.rmtree(tmpdir)


def test_set_allowed_domains_writes_to_spider_node():
    """测试写入白名单到 spider.allowed_domains"""
    tmpdir = tempfile.mkdtemp()
    try:
        config_path = os.path.join(tmpdir, 'config.json')
        config_data = {"spider": {"time_range_hours": 24}}
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f)
        editor = ConfigEditor(config_path)
        editor.set_allowed_domains(["example.com", "test.com"])
        # 重新加载验证
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        assert data['spider']['allowed_domains'] == ["example.com", "test.com"]
        # 不应该在根级别创建
        assert 'allowed_domains' not in data
    finally:
        shutil.rmtree(tmpdir)


def test_get_allowed_domains_empty():
    """测试白名单为空时返回空列表"""
    tmpdir = tempfile.mkdtemp()
    try:
        config_path = os.path.join(tmpdir, 'config.json')
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump({}, f)
        editor = ConfigEditor(config_path)
        domains = editor.get_allowed_domains()
        assert domains == []
    finally:
        shutil.rmtree(tmpdir)
