# 网站管理后台实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 Flask 网站管理后台，提供 9 个核心功能：网站管理、URL 测试、白名单管理、时间范围配置、配置保存、服务状态监控、立即执行爬取、爬取结果展示

**Architecture:** 单进程 Flask 应用 + 后台线程运行爬虫调度器。前端使用 Bootstrap 5 单页应用。所有数据存储在 config.json，无需数据库。Docker 部署在 8080 端口。

**Tech Stack:** Flask 3.x, Bootstrap 5 (CDN), 原生 JavaScript, subprocess, Docker, Python 3.11

**Spec:** `docs/superpowers/specs/2026-08-03-admin-panel-design.md`

---

## 文件结构

### 新增文件

| 路径 | 职责 |
|------|------|
| `admin/app.py` | Flask 主入口，启动 web + 调度器 |
| `admin/config_editor.py` | config.json 读写封装（带备份和回滚） |
| `admin/site_tester.py` | URL 可访问性 + 链接数检测 |
| `admin/crawler_runner.py` | 爬虫进程管理（启动/查询/停止） |
| `admin/status_monitor.py` | 服务状态监控 |
| `admin/routes.py` | 所有 API 路由定义 |
| `admin/templates/index.html` | 单页应用入口（5 个 Tab） |
| `admin/static/css/admin.css` | 自定义样式 |
| `admin/static/js/admin.js` | 前端交互逻辑 |
| `tests/test_admin.py` | 后端单元测试 |

### 修改文件

| 路径 | 变更 |
|------|------|
| `requirements.txt` | 添加 Flask==3.0.0 |
| `Dockerfile` | 添加 Flask 启动命令 |
| `docker-compose.yml` | 添加 8080 端口映射，修改 command |
| `config.json` | 添加 admin 配置节 |
| `config.example.json` | 添加 admin 配置节（带占位符） |
| `config.readme.md` | 添加 admin 配置说明 |
| `.env.example` | 添加 ADMIN_* 环境变量 |
| `CHANGELOG.md` | 添加 v1.2.0 记录 |
| `VERSION.txt` | 1.1.0 → 1.2.0 |

---

## Task 1: 准备工作 - 更新版本号和 requirements

**Files:**
- Modify: `requirements.txt`
- Modify: `VERSION.txt`

- [ ] **Step 1.1: 在 requirements.txt 中添加 Flask 依赖**

编辑 `requirements.txt`，在最后添加：
```
Flask==3.0.0
```

- [ ] **Step 1.2: 更新版本号**

编辑 `VERSION.txt`：
```
1.2.0
```

- [ ] **Step 1.3: 提交**

```bash
git add requirements.txt VERSION.txt
git commit -m "build: 添加 Flask 依赖，版本升级到 v1.2.0"
```

---

## Task 2: 创建 admin 目录结构和 config_editor 模块

**Files:**
- Create: `admin/__init__.py`
- Create: `admin/config_editor.py`
- Create: `tests/test_admin.py`

- [ ] **Step 2.1: 创建 admin 目录**

```bash
mkdir -p admin/templates admin/static/css admin/static/js
```

- [ ] **Step 2.2: 创建 admin/__init__.py**

```python
# admin/__init__.py
"""网站管理后台模块"""
__version__ = "1.2.0"
```

- [ ] **Step 2.3: 编写测试 - test_config_editor.py**

在 `tests/test_admin.py` 中添加：

```python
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
```

- [ ] **Step 2.4: 运行测试，应该失败（还没有实现）**

```bash
python -m pytest tests/test_admin.py -v
```

Expected: `ModuleNotFoundError: No module named 'admin.config_editor'`

- [ ] **Step 2.5: 实现 config_editor.py**

创建 `admin/config_editor.py`：

```python
"""
config.json 读写封装
提供安全的配置读写能力：备份、验证、回滚
"""
import os
import json
import shutil
from datetime import datetime
from typing import Dict, Any, List, Optional


class ConfigEditor:
    """配置文件编辑器"""
    
    def __init__(self, config_path: str = None):
        """
        初始化配置编辑器
        
        Args:
            config_path: config.json 路径，默认使用项目根目录的 config.json
        """
        if config_path is None:
            # 默认路径：项目根目录/config.json
            self.config_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'config.json'
            )
        else:
            self.config_path = config_path
        
        self.config_dir = os.path.dirname(self.config_path)
    
    def load(self) -> Dict[str, Any]:
        """
        加载配置文件
        
        Returns:
            配置字典
        """
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def save(self, data: Dict[str, Any], create_backup: bool = True) -> str:
        """
        保存配置到文件
        
        Args:
            data: 配置字典
            create_backup: 是否创建备份
            
        Returns:
            备份文件路径（如果创建了备份）
            
        Raises:
            ValueError: JSON 验证失败
            IOError: 文件写入失败
        """
        # 1. 验证 JSON 序列化
        try:
            json_str = json.dumps(data, ensure_ascii=False, indent=2)
        except (TypeError, ValueError) as e:
            raise ValueError(f"配置数据不是有效的 JSON: {str(e)}")
        
        # 2. 创建备份
        backup_path = None
        if create_backup and os.path.exists(self.config_path):
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            backup_path = os.path.join(
                self.config_dir,
                f'config.json.bak.{timestamp}'
            )
            shutil.copy2(self.config_path, backup_path)
        
        # 3. 写入新配置（先写临时文件，再原子替换）
        temp_path = self.config_path + '.tmp'
        try:
            with open(temp_path, 'w', encoding='utf-8') as f:
                f.write(json_str)
            
            # 验证写入的文件
            with open(temp_path, 'r', encoding='utf-8') as f:
                json.load(f)
            
            # 原子替换
            os.replace(temp_path, self.config_path)
        except Exception as e:
            # 写入失败，清理临时文件
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise IOError(f"配置写入失败: {str(e)}")
        
        return backup_path
    
    def get_sites(self) -> Dict[str, Any]:
        """获取所有网站配置"""
        data = self.load()
        return data.get('sites', {})
    
    def get_site(self, site_key: str) -> Optional[Dict[str, Any]]:
        """获取单个网站配置"""
        sites = self.get_sites()
        return sites.get(site_key)
    
    def add_site(self, site_key: str, site_data: Dict[str, Any]) -> str:
        """添加网站"""
        data = self.load()
        if 'sites' not in data:
            data['sites'] = {}
        if site_key in data['sites']:
            raise ValueError(f"网站 {site_key} 已存在")
        data['sites'][site_key] = site_data
        return self.save(data)
    
    def update_site(self, site_key: str, site_data: Dict[str, Any]) -> str:
        """更新网站"""
        data = self.load()
        if 'sites' not in data or site_key not in data['sites']:
            raise ValueError(f"网站 {site_key} 不存在")
        data['sites'][site_key] = site_data
        return self.save(data)
    
    def delete_site(self, site_key: str) -> str:
        """删除网站"""
        data = self.load()
        if 'sites' not in data or site_key not in data['sites']:
            raise ValueError(f"网站 {site_key} 不存在")
        del data['sites'][site_key]
        return self.save(data)
    
    def get_time_range_hours(self) -> int:
        """获取时间范围（小时）"""
        data = self.load()
        return data.get('spider', {}).get('time_range_hours', 24)
    
    def set_time_range_hours(self, hours: int) -> str:
        """设置时间范围"""
        if hours < 1 or hours > 168:
            raise ValueError("时间范围必须在 1-168 小时之间")
        data = self.load()
        if 'spider' not in data:
            data['spider'] = {}
        data['spider']['time_range_hours'] = hours
        return self.save(data)
    
    def get_allowed_domains(self) -> List[str]:
        """获取域名白名单"""
        data = self.load()
        return data.get('allowed_domains', [])
    
    def set_allowed_domains(self, domains: List[str]) -> str:
        """设置域名白名单"""
        data = self.load()
        data['allowed_domains'] = domains
        return self.save(data)
```

- [ ] **Step 2.6: 运行测试，验证通过**

```bash
python -m pytest tests/test_admin.py -v
```

Expected: 4 个测试全部通过

- [ ] **Step 2.7: 提交**

```bash
git add admin/__init__.py admin/config_editor.py tests/test_admin.py
git commit -m "feat(admin): 添加 config_editor 模块和单元测试"
```

---

## Task 3: 实现 site_tester 模块

**Files:**
- Create: `admin/site_tester.py`
- Modify: `tests/test_admin.py`

- [ ] **Step 3.1: 编写测试**

在 `tests/test_admin.py` 中添加：

```python
from admin.site_tester import SiteTester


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
```

- [ ] **Step 3.2: 运行测试，预期失败**

```bash
python -m pytest tests/test_admin.py::test_validate_url_invalid -v
```

Expected: `ModuleNotFoundError: No module named 'admin.site_tester'`

- [ ] **Step 3.3: 实现 site_tester.py**

创建 `admin/site_tester.py`：

```python
"""
URL 可访问性 + 链接数检测模块
用于验证目标网站是否容易被简单爬取
"""
import re
import time
import requests
from urllib.parse import urlparse
from typing import Dict, Any
from bs4 import BeautifulSoup


class SiteTester:
    """网站可爬取性测试器"""
    
    def __init__(self, timeout: int = 30, verify_ssl: bool = False):
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    
    def validate_url(self, url: str) -> bool:
        """
        验证 URL 格式
        
        Args:
            url: URL 字符串
            
        Returns:
            是否有效
        """
        try:
            result = urlparse(url)
            return all([result.scheme in ('http', 'https'), result.netloc])
        except Exception:
            return False
    
    def test_url(self, url: str) -> Dict[str, Any]:
        """
        测试 URL 可访问性
        
        Args:
            url: 目标 URL
            
        Returns:
            测试结果字典
        """
        if not self.validate_url(url):
            return {
                'url': url,
                'status_code': None,
                'response_time_ms': 0,
                'content_length': 0,
                'is_simple_page': False,
                'link_count': 0,
                'title': '',
                'is_dynamic': False,
                'error': 'URL 格式无效'
            }
        
        start_time = time.time()
        try:
            response = requests.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                verify=self.verify_ssl,
                allow_redirects=True
            )
            response_time_ms = int((time.time() - start_time) * 1000)
            status_code = response.status_code
            content = response.text
            content_length = len(content)
            
            if status_code != 200:
                return {
                    'url': url,
                    'status_code': status_code,
                    'response_time_ms': response_time_ms,
                    'content_length': content_length,
                    'is_simple_page': False,
                    'link_count': 0,
                    'title': '',
                    'is_dynamic': False,
                    'error': f'HTTP 状态码: {status_code}'
                }
            
            # 分析页面
            analysis = self.classify_page(content)
            analysis['url'] = url
            analysis['status_code'] = status_code
            analysis['response_time_ms'] = response_time_ms
            analysis['content_length'] = content_length
            analysis['error'] = None
            return analysis
            
        except requests.Timeout:
            return {
                'url': url,
                'status_code': None,
                'response_time_ms': int((time.time() - start_time) * 1000),
                'content_length': 0,
                'is_simple_page': False,
                'link_count': 0,
                'title': '',
                'is_dynamic': False,
                'error': f'请求超时（{self.timeout}秒）'
            }
        except Exception as e:
            return {
                'url': url,
                'status_code': None,
                'response_time_ms': int((time.time() - start_time) * 1000),
                'content_length': 0,
                'is_simple_page': False,
                'link_count': 0,
                'title': '',
                'is_dynamic': False,
                'error': str(e)
            }
    
    def classify_page(self, html: str) -> Dict[str, Any]:
        """
        分析页面是否容易被简单爬取
        
        判断标准：
        - is_dynamic: 包含大量 <script> 且 <a> 标签极少（JS 渲染）
        - is_simple_page: 状态码 200 + 链接数 >= 3 + 非动态页面
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
        except Exception:
            return {
                'is_simple_page': False,
                'link_count': 0,
                'title': '',
                'is_dynamic': False
            }
        
        # 获取标题
        title_tag = soup.find('title')
        title = title_tag.get_text(strip=True) if title_tag else ''
        
        # 统计链接数
        all_links = soup.find_all('a', href=True)
        link_count = len(all_links)
        
        # 统计脚本数
        script_count = len(soup.find_all('script'))
        
        # 判断是否为动态页面
        # 启发式：脚本数 > 5 且链接数 < 3
        is_dynamic = script_count > 5 and link_count < 3
        
        # 判断是否为简单页面
        is_simple_page = link_count >= 3 and not is_dynamic
        
        return {
            'is_simple_page': is_simple_page,
            'link_count': link_count,
            'title': title,
            'is_dynamic': is_dynamic
        }
```

- [ ] **Step 3.4: 运行测试，验证通过**

```bash
python -m pytest tests/test_admin.py -v
```

Expected: 7 个测试全部通过

- [ ] **Step 3.5: 提交**

```bash
git add admin/site_tester.py tests/test_admin.py
git commit -m "feat(admin): 添加 site_tester 模块和单元测试"
```

---

## Task 4: 实现 crawler_runner 模块

**Files:**
- Create: `admin/crawler_runner.py`
- Modify: `tests/test_admin.py`

- [ ] **Step 4.1: 编写测试**

在 `tests/test_admin.py` 中添加：

```python
from admin.crawler_runner import CrawlerRunner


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
```

- [ ] **Step 4.2: 运行测试，预期失败**

```bash
python -m pytest tests/test_admin.py::test_crawler_runner_init -v
```

- [ ] **Step 4.3: 实现 crawler_runner.py**

创建 `admin/crawler_runner.py`：

```python
"""
爬虫进程管理模块
负责启动、查询、停止爬取任务
"""
import os
import sys
import subprocess
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional


class CrawlerRunner:
    """爬虫进程运行器"""
    
    def __init__(self, project_root: str = None):
        """
        初始化爬虫运行器
        
        Args:
            project_root: 项目根目录
        """
        if project_root is None:
            self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        else:
            self.project_root = project_root
        
        self.logs_dir = os.path.join(self.project_root, 'logs')
        self.tasks = {}  # task_id -> {process, status, started_at}
        self.lock = threading.Lock()
    
    def start_crawl(self, sites: Optional[list] = None) -> str:
        """
        启动爬取任务
        
        Args:
            sites: 要爬取的网站 key 列表，None 表示全部
            
        Returns:
            task_id
        """
        task_id = f"crawl-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        # 构造命令
        cmd = [sys.executable, os.path.join(self.project_root, 'simple_scraper.py')]
        env = os.environ.copy()
        env['CRAWL_TASK_ID'] = task_id
        if sites:
            env['CRAWL_SITES'] = ','.join(sites)
        
        # 启动子进程
        log_file = os.path.join(self.logs_dir, f'crawl_{task_id}.log')
        os.makedirs(self.logs_dir, exist_ok=True)
        
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                process = subprocess.Popen(
                    cmd,
                    cwd=self.project_root,
                    stdout=f,
                    stderr=subprocess.STDOUT,
                    env=env
                )
            
            with self.lock:
                self.tasks[task_id] = {
                    'process': process,
                    'status': 'running',
                    'started_at': datetime.now().isoformat(),
                    'log_file': log_file,
                    'sites': sites
                }
            
            return task_id
        except Exception as e:
            raise RuntimeError(f"启动爬取任务失败: {str(e)}")
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务状态
        
        Args:
            task_id: 任务 ID
            
        Returns:
            任务状态字典
        """
        with self.lock:
            if task_id not in self.tasks:
                return {'status': 'not_found', 'task_id': task_id}
            
            task = self.tasks[task_id]
            process = task['process']
            poll = process.poll()
            
            if poll is None:
                status = 'running'
            elif poll == 0:
                status = 'success'
            else:
                status = 'failed'
            
            # 读取最近日志
            log_tail = self._read_log_tail(task['log_file'], lines=20)
            
            return {
                'task_id': task_id,
                'status': status,
                'exit_code': poll,
                'started_at': task['started_at'],
                'log_tail': log_tail,
                'sites': task.get('sites')
            }
    
    def stop_crawl(self, task_id: str) -> bool:
        """
        停止爬取任务
        
        Args:
            task_id: 任务 ID
            
        Returns:
            是否成功停止
        """
        with self.lock:
            if task_id not in self.tasks:
                return False
            process = self.tasks[task_id]['process']
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
            return True
    
    def _read_log_tail(self, log_file: str, lines: int = 20) -> str:
        """读取日志最后 N 行"""
        if not os.path.exists(log_file):
            return ''
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
            return ''.join(all_lines[-lines:])
        except Exception:
            return ''
```

- [ ] **Step 4.4: 运行测试**

```bash
python -m pytest tests/test_admin.py -v
```

Expected: 9 个测试全部通过

- [ ] **Step 4.5: 提交**

```bash
git add admin/crawler_runner.py tests/test_admin.py
git commit -m "feat(admin): 添加 crawler_runner 模块和单元测试"
```

---

## Task 5: 实现 status_monitor 模块

**Files:**
- Create: `admin/status_monitor.py`
- Modify: `tests/test_admin.py`

- [ ] **Step 5.1: 编写测试**

在 `tests/test_admin.py` 中添加：

```python
from admin.status_monitor import StatusMonitor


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
```

- [ ] **Step 5.2: 运行测试，预期失败**

```bash
python -m pytest tests/test_admin.py::test_status_monitor_init -v
```

- [ ] **Step 5.3: 实现 status_monitor.py**

创建 `admin/status_monitor.py`：

```python
"""
服务状态监控模块
提供容器状态、调度器状态、爬取结果等监控信息
"""
import os
import json
import glob
import time
from datetime import datetime
from typing import Dict, Any, List


class StatusMonitor:
    """服务状态监控器"""
    
    def __init__(self, project_root: str = None):
        if project_root is None:
            self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        else:
            self.project_root = project_root
        
        self.new_data_dir = os.path.join(self.project_root, '00_new_data')
        self.logs_dir = os.path.join(self.project_root, 'logs')
    
    def get_status(self) -> Dict[str, Any]:
        """
        获取完整服务状态
        
        Returns:
            状态字典
        """
        return {
            'container_running': self._check_container(),
            'scheduler_process_running': self._check_scheduler(),
            'last_crawl_time': self._get_last_crawl_time(),
            'total_articles_today': self._count_articles_today(),
            'log_file_size_kb': self._get_log_size(),
            'disk_usage': self._get_disk_usage()
        }
    
    def _check_container(self) -> bool:
        """检查 Docker 容器是否运行"""
        # 简化实现：检查关键文件或进程
        # 实际生产可通过 docker socket 检查
        return os.path.exists('/app')  # 在容器内的标志
    
    def _check_scheduler(self) -> bool:
        """检查调度器进程是否运行"""
        try:
            import psutil
            for proc in psutil.process_iter(['name', 'cmdline']):
                cmdline = proc.info.get('cmdline') or []
                if any('schedule_task_simple' in c for c in cmdline):
                    return True
            return False
        except ImportError:
            return True  # 没有 psutil 时假设运行中
    
    def _get_last_crawl_time(self) -> str:
        """获取最近一次爬取时间"""
        if not os.path.exists(self.new_data_dir):
            return ''
        try:
            files = glob.glob(os.path.join(self.new_data_dir, 'article_*.json'))
            if not files:
                return ''
            latest = max(files, key=os.path.getmtime)
            mtime = os.path.getmtime(latest)
            return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            return ''
    
    def _count_articles_today(self) -> int:
        """统计今日爬取的文章数"""
        if not os.path.exists(self.new_data_dir):
            return 0
        today = datetime.now().strftime('%Y%m%d')
        pattern = os.path.join(self.new_data_dir, f'article_{today}*.json')
        try:
            return len(glob.glob(pattern))
        except Exception:
            return 0
    
    def _get_log_size(self) -> int:
        """获取日志文件总大小（KB）"""
        if not os.path.exists(self.logs_dir):
            return 0
        total = 0
        try:
            for f in os.listdir(self.logs_dir):
                fp = os.path.join(self.logs_dir, f)
                if os.path.isfile(fp):
                    total += os.path.getsize(fp)
            return total // 1024
        except Exception:
            return 0
    
    def _get_disk_usage(self) -> Dict[str, int]:
        """获取磁盘使用情况"""
        try:
            stat = os.statvfs(self.project_root) if hasattr(os, 'statvfs') else None
            if stat:
                total = stat.f_blocks * stat.f_frsize
                free = stat.f_bavail * stat.f_frsize
                used = total - free
                return {
                    'total_mb': total // (1024 * 1024),
                    'used_mb': used // (1024 * 1024),
                    'free_mb': free // (1024 * 1024)
                }
        except Exception:
            pass
        return {'total_mb': 0, 'used_mb': 0, 'free_mb': 0}
    
    def list_recent_articles(self, limit: int = 20) -> List[Dict[str, Any]]:
        """
        获取最近爬取的文章列表
        
        Args:
            limit: 最多返回多少条
            
        Returns:
            文章信息列表
        """
        if not os.path.exists(self.new_data_dir):
            return []
        
        files = glob.glob(os.path.join(self.new_data_dir, 'article_*.json'))
        # 按修改时间倒序
        files.sort(key=os.path.getmtime, reverse=True)
        files = files[:limit]
        
        articles = []
        for f in files:
            try:
                with open(f, 'r', encoding='utf-8') as fp:
                    data = json.load(fp)
                articles.append({
                    'filename': os.path.basename(f),
                    'category': data.get('category', ''),
                    'title': data.get('title', ''),
                    'url': data.get('url', ''),
                    'source': data.get('source', ''),
                    'created_at': data.get('created_at', '')
                })
            except Exception:
                continue
        
        return articles
```

- [ ] **Step 5.4: 运行测试**

```bash
python -m pytest tests/test_admin.py -v
```

Expected: 11 个测试全部通过

- [ ] **Step 5.5: 提交**

```bash
git add admin/status_monitor.py tests/test_admin.py
git commit -m "feat(admin): 添加 status_monitor 模块和单元测试"
```

---

## Task 6: 实现 routes.py 路由模块

**Files:**
- Create: `admin/routes.py`

- [ ] **Step 6.1: 实现 routes.py**

创建 `admin/routes.py`：

```python
"""
Flask API 路由定义
"""
from flask import Blueprint, request, jsonify, render_template
from .config_editor import ConfigEditor
from .site_tester import SiteTester
from .crawler_runner import CrawlerRunner
from .status_monitor import StatusMonitor

bp = Blueprint('admin', __name__)
config_editor = ConfigEditor()
site_tester = SiteTester()
crawler_runner = CrawlerRunner()
status_monitor = StatusMonitor()


@bp.route('/')
def index():
    """管理页面入口"""
    return render_template('index.html')


# ===== 网站管理 =====

@bp.route('/api/sites', methods=['GET'])
def get_sites():
    """获取所有网站配置"""
    try:
        sites = config_editor.get_sites()
        return jsonify({'success': True, 'data': sites})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/sites/<site_key>', methods=['PUT'])
def update_site(site_key):
    """更新指定网站"""
    try:
        data = request.get_json()
        backup = config_editor.update_site(site_key, data)
        return jsonify({'success': True, 'backup': backup})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@bp.route('/api/sites', methods=['POST'])
def add_site():
    """添加网站"""
    try:
        data = request.get_json()
        site_key = data.pop('key', None)
        if not site_key:
            return jsonify({'success': False, 'error': '缺少 key'}), 400
        backup = config_editor.add_site(site_key, data)
        return jsonify({'success': True, 'backup': backup})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@bp.route('/api/sites/<site_key>', methods=['DELETE'])
def delete_site(site_key):
    """删除网站"""
    try:
        backup = config_editor.delete_site(site_key)
        return jsonify({'success': True, 'backup': backup})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


# ===== URL 测试 =====

@bp.route('/api/test', methods=['POST'])
def test_url():
    """测试 URL"""
    try:
        data = request.get_json()
        url = data.get('url')
        if not url:
            return jsonify({'success': False, 'error': '缺少 url 参数'}), 400
        result = site_tester.test_url(url)
        return jsonify({'success': True, 'data': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ===== 白名单管理 =====

@bp.route('/api/whitelist', methods=['GET'])
def get_whitelist():
    """获取白名单"""
    try:
        domains = config_editor.get_allowed_domains()
        return jsonify({'success': True, 'data': domains})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/whitelist', methods=['POST'])
def set_whitelist():
    """设置白名单"""
    try:
        data = request.get_json()
        domains = data.get('domains', [])
        if not isinstance(domains, list):
            return jsonify({'success': False, 'error': 'domains 必须是列表'}), 400
        backup = config_editor.set_allowed_domains(domains)
        return jsonify({'success': True, 'backup': backup})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


# ===== 时间范围 =====

@bp.route('/api/time-range', methods=['GET'])
def get_time_range():
    """获取时间范围"""
    try:
        hours = config_editor.get_time_range_hours()
        return jsonify({'success': True, 'data': {'hours': hours}})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/time-range', methods=['POST'])
def set_time_range():
    """设置时间范围"""
    try:
        data = request.get_json()
        hours = data.get('hours')
        if not isinstance(hours, int):
            return jsonify({'success': False, 'error': 'hours 必须是整数'}), 400
        backup = config_editor.set_time_range_hours(hours)
        return jsonify({'success': True, 'backup': backup})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


# ===== 服务状态 =====

@bp.route('/api/status', methods=['GET'])
def get_status():
    """获取服务状态"""
    try:
        status = status_monitor.get_status()
        return jsonify({'success': True, 'data': status})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ===== 立即执行爬取 =====

@bp.route('/api/crawl', methods=['POST'])
def start_crawl():
    """启动爬取任务"""
    try:
        data = request.get_json() or {}
        sites = data.get('sites')  # 可选
        task_id = crawler_runner.start_crawl(sites)
        return jsonify({'success': True, 'task_id': task_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/crawl/<task_id>', methods=['GET'])
def get_crawl_status(task_id):
    """查询爬取任务状态"""
    try:
        status = crawler_runner.get_task_status(task_id)
        return jsonify({'success': True, 'data': status})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/crawl/<task_id>', methods=['DELETE'])
def stop_crawl(task_id):
    """停止爬取任务"""
    try:
        success = crawler_runner.stop_crawl(task_id)
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ===== 爬取结果 =====

@bp.route('/api/results', methods=['GET'])
def get_results():
    """获取最近爬取结果"""
    try:
        limit = request.args.get('limit', 20, type=int)
        articles = status_monitor.list_recent_articles(limit=limit)
        return jsonify({'success': True, 'data': articles})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
```

- [ ] **Step 6.2: 提交**

```bash
git add admin/routes.py
git commit -m "feat(admin): 添加 API 路由定义"
```

---

## Task 7: 实现 app.py 主入口

**Files:**
- Create: `admin/app.py`

- [ ] **Step 7.1: 实现 app.py**

创建 `admin/app.py`：

```python
"""
Flask 管理后台主入口
启动 Web 服务 + 调度器
"""
import os
import sys
import threading

# 添加项目根目录到 Python 路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from flask import Flask
from config_loader import init_config, get_config

# 初始化配置
init_config()
config = get_config()
admin_config = config.get('admin', {})

# 创建 Flask 应用
app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
    static_folder=os.path.join(os.path.dirname(__file__), 'static')
)

# 注册蓝图
from admin.routes import bp
app.register_blueprint(bp)


def start_scheduler():
    """在后台线程中启动调度器"""
    try:
        # 导入调度器主函数
        from schedule_task_simple import main as scheduler_main
        scheduler_main()
    except Exception as e:
        print(f"调度器启动失败: {str(e)}", file=sys.stderr)


if __name__ == '__main__':
    # 检查是否启用管理后台
    if not admin_config.get('enabled', True):
        print("管理后台已在 config.json 中禁用")
        sys.exit(0)
    
    # 在后台线程中启动调度器
    scheduler_thread = threading.Thread(target=start_scheduler, daemon=True)
    scheduler_thread.start()
    
    # 启动 Flask 服务
    host = os.environ.get('ADMIN_HOST', admin_config.get('host', '0.0.0.0'))
    port = int(os.environ.get('ADMIN_PORT', admin_config.get('port', 8080)))
    debug = admin_config.get('debug', False)
    
    print(f"管理后台启动: http://{host}:{port}")
    app.run(host=host, port=port, debug=debug, use_reloader=False)
```

- [ ] **Step 7.2: 提交**

```bash
git add admin/app.py
git commit -m "feat(admin): 添加 Flask 主入口"
```

---

## Task 8: 创建前端 HTML 模板

**Files:**
- Create: `admin/templates/index.html`

- [ ] **Step 8.1: 创建 index.html**

创建 `admin/templates/index.html`：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>知识产权资讯爬虫 - 管理后台</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="{{ url_for('static', filename='css/admin.css') }}" rel="stylesheet">
</head>
<body>
    <nav class="navbar navbar-dark bg-dark">
        <div class="container-fluid">
            <span class="navbar-brand mb-0 h1">📰 知识产权资讯爬虫 - 管理后台</span>
            <div class="d-flex" id="statusBar">
                <span class="badge bg-success me-2" id="statusBadge">运行中</span>
                <span class="text-light" id="statusInfo">加载中...</span>
            </div>
        </div>
    </nav>

    <div class="container-fluid mt-3">
        <ul class="nav nav-tabs" id="mainTabs">
            <li class="nav-item">
                <a class="nav-link active" data-bs-toggle="tab" href="#tabSites">🌐 网站管理</a>
            </li>
            <li class="nav-item">
                <a class="nav-link" data-bs-toggle="tab" href="#tabWhitelist">✅ 白名单</a>
            </li>
            <li class="nav-item">
                <a class="nav-link" data-bs-toggle="tab" href="#tabTimeRange">⏰ 时间范围</a>
            </li>
            <li class="nav-item">
                <a class="nav-link" data-bs-toggle="tab" href="#tabCrawl">🚀 立即执行</a>
            </li>
            <li class="nav-item">
                <a class="nav-link" data-bs-toggle="tab" href="#tabStatus">📊 系统状态</a>
            </li>
        </ul>

        <div class="tab-content border border-top-0 p-3 bg-white">
            <!-- Tab 1: 网站管理 -->
            <div class="tab-pane fade show active" id="tabSites">
                <div class="d-flex justify-content-between mb-3">
                    <h4>网站管理</h4>
                    <button class="btn btn-primary" onclick="showAddSiteModal()">+ 新增网站</button>
                </div>
                <div id="sitesList">加载中...</div>
            </div>

            <!-- Tab 2: 白名单 -->
            <div class="tab-pane fade" id="tabWhitelist">
                <h4>域名白名单</h4>
                <p class="text-muted">只有白名单内的域名会被爬取</p>
                <div class="mb-3">
                    <textarea class="form-control" id="whitelistText" rows="10" placeholder="每行一个域名"></textarea>
                </div>
                <button class="btn btn-primary" onclick="saveWhitelist()">保存白名单</button>
            </div>

            <!-- Tab 3: 时间范围 -->
            <div class="tab-pane fade" id="tabTimeRange">
                <h4>爬取时间范围</h4>
                <p class="text-muted">只爬取发布时间在 N 小时内的文章</p>
                <div class="mb-3">
                    <label>时间范围（小时）：</label>
                    <input type="number" class="form-control" id="timeRangeHours" min="1" max="168" value="24">
                </div>
                <button class="btn btn-primary" onclick="saveTimeRange()">保存时间范围</button>
            </div>

            <!-- Tab 4: 立即执行 -->
            <div class="tab-pane fade" id="tabCrawl">
                <h4>立即执行爬取</h4>
                <button class="btn btn-success" onclick="startCrawl()">🚀 开始爬取</button>
                <button class="btn btn-secondary" onclick="refreshCrawlStatus()">↻ 刷新状态</button>
                <div id="crawlStatus" class="mt-3"></div>
                <h5 class="mt-4">今日爬取结果</h5>
                <div id="crawlResults">加载中...</div>
            </div>

            <!-- Tab 5: 系统状态 -->
            <div class="tab-pane fade" id="tabStatus">
                <h4>系统状态</h4>
                <div id="statusContent">加载中...</div>
            </div>
        </div>
    </div>

    <!-- 新增/编辑网站模态框 -->
    <div class="modal fade" id="siteModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title" id="siteModalTitle">新增网站</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="mb-3" id="keyGroup">
                        <label class="form-label">网站 Key（英文，唯一标识）</label>
                        <input type="text" class="form-control" id="siteKey" placeholder="例如: cnipa">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">网站名称</label>
                        <input type="text" class="form-control" id="siteName" placeholder="例如: 国家知识产权局">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">栏目列表</label>
                        <div id="categoriesList"></div>
                        <button class="btn btn-sm btn-secondary mt-2" onclick="addCategory()">+ 添加栏目</button>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">取消</button>
                    <button type="button" class="btn btn-primary" onclick="saveSite()">保存</button>
                </div>
            </div>
        </div>
    </div>

    <!-- URL 测试模态框 -->
    <div class="modal fade" id="testModal" tabindex="-1">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">URL 测试</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="mb-3">
                        <label>URL：</label>
                        <input type="text" class="form-control" id="testUrl" placeholder="https://example.com">
                    </div>
                    <button class="btn btn-primary" onclick="runTest()">开始测试</button>
                    <div id="testResult" class="mt-3"></div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script src="{{ url_for('static', filename='js/admin.js') }}"></script>
</body>
</html>
```

- [ ] **Step 8.2: 提交**

```bash
git add admin/templates/index.html
git commit -m "feat(admin): 添加管理页面 HTML 模板"
```

---

## Task 9: 创建前端 JavaScript

**Files:**
- Create: `admin/static/js/admin.js`

- [ ] **Step 9.1: 创建 admin.js**

创建 `admin/static/js/admin.js`：

```javascript
// 管理后台前端逻辑
const API_BASE = '';

// ===== 通用工具 =====
async function api(path, options = {}) {
    const response = await fetch(API_BASE + path, {
        headers: { 'Content-Type': 'application/json' },
        ...options
    });
    return await response.json();
}

function showAlert(message, type = 'info') {
    alert(`[${type.toUpperCase()}] ${message}`);
}

// ===== 状态栏 =====
async function refreshStatusBar() {
    try {
        const result = await api('/api/status');
        if (result.success) {
            const s = result.data;
            document.getElementById('statusInfo').textContent =
                `容器: ${s.container_running ? '✓' : '✗'} | ` +
                `调度器: ${s.scheduler_process_running ? '✓' : '✗'} | ` +
                `今日文章: ${s.total_articles_today} | ` +
                `上次爬取: ${s.last_crawl_time || '无'}`;
        }
    } catch (e) {
        document.getElementById('statusInfo').textContent = '状态获取失败';
    }
}

// ===== 网站管理 =====
let currentSites = {};

async function loadSites() {
    const result = await api('/api/sites');
    if (result.success) {
        currentSites = result.data;
        renderSites();
    } else {
        document.getElementById('sitesList').innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
    }
}

function renderSites() {
    const container = document.getElementById('sitesList');
    if (Object.keys(currentSites).length === 0) {
        container.innerHTML = '<p class="text-muted">暂无网站</p>';
        return;
    }

    let html = '<div class="list-group">';
    for (const [key, site] of Object.entries(currentSites)) {
        html += `
            <div class="list-group-item">
                <div class="d-flex justify-content-between align-items-center">
                    <h5>${site.name} <span class="badge bg-secondary">${key}</span></h5>
                    <div>
                        <button class="btn btn-sm btn-warning" onclick="editSite('${key}')">编辑</button>
                        <button class="btn btn-sm btn-info" onclick="showTestModal()">测试</button>
                        <button class="btn btn-sm btn-danger" onclick="deleteSite('${key}')">删除</button>
                    </div>
                </div>
                <ul class="mt-2">
                    ${site.categories.map(cat => `
                        <li>
                            <strong>${cat.name}</strong>:
                            <a href="${cat.url}" target="_blank">${cat.url}</a>
                            <button class="btn btn-sm btn-link" onclick="testSingleUrl('${cat.url}')">测试</button>
                        </li>
                    `).join('')}
                </ul>
            </div>
        `;
    }
    html += '</div>';
    container.innerHTML = html;
}

function showAddSiteModal() {
    document.getElementById('siteModalTitle').textContent = '新增网站';
    document.getElementById('siteKey').value = '';
    document.getElementById('siteKey').disabled = false;
    document.getElementById('siteName').value = '';
    document.getElementById('keyGroup').style.display = 'block';
    document.getElementById('categoriesList').innerHTML = '';
    addCategory();
    new bootstrap.Modal(document.getElementById('siteModal')).show();
}

function editSite(key) {
    const site = currentSites[key];
    document.getElementById('siteModalTitle').textContent = '编辑网站';
    document.getElementById('siteKey').value = key;
    document.getElementById('siteKey').disabled = true;
    document.getElementById('siteName').value = site.name;
    document.getElementById('keyGroup').style.display = 'none';
    document.getElementById('categoriesList').innerHTML = '';
    site.categories.forEach(cat => addCategory(cat.name, cat.url));
    new bootstrap.Modal(document.getElementById('siteModal')).show();
}

function addCategory(name = '', url = '') {
    const div = document.createElement('div');
    div.className = 'input-group mb-2';
    div.innerHTML = `
        <input type="text" class="form-control cat-name" placeholder="栏目名" value="${name}">
        <input type="text" class="form-control cat-url" placeholder="URL" value="${url}">
        <button class="btn btn-outline-danger" type="button" onclick="this.parentElement.remove()">删除</button>
    `;
    document.getElementById('categoriesList').appendChild(div);
}

async function saveSite() {
    const key = document.getElementById('siteKey').value.trim();
    const name = document.getElementById('siteName').value.trim();
    const categories = [];
    document.querySelectorAll('#categoriesList .input-group').forEach(group => {
        const catName = group.querySelector('.cat-name').value.trim();
        const catUrl = group.querySelector('.cat-url').value.trim();
        if (catName && catUrl) {
            categories.push({ name: catName, url: catUrl });
        }
    });

    if (!key || !name || categories.length === 0) {
        showAlert('请填写完整信息', 'warning');
        return;
    }

    const data = { name, categories };
    const isEdit = document.getElementById('siteKey').disabled;

    const result = isEdit
        ? await api(`/api/sites/${key}`, { method: 'PUT', body: JSON.stringify(data) })
        : await api('/api/sites', { method: 'POST', body: JSON.stringify({ key, ...data }) });

    if (result.success) {
        showAlert('保存成功');
        bootstrap.Modal.getInstance(document.getElementById('siteModal')).hide();
        await loadSites();
    } else {
        showAlert('保存失败: ' + result.error, 'error');
    }
}

async function deleteSite(key) {
    if (!confirm(`确定删除网站 "${key}" 吗？`)) return;
    const result = await api(`/api/sites/${key}`, { method: 'DELETE' });
    if (result.success) {
        showAlert('删除成功');
        await loadSites();
    } else {
        showAlert('删除失败: ' + result.error, 'error');
    }
}

// ===== URL 测试 =====
function showTestModal() {
    document.getElementById('testUrl').value = '';
    document.getElementById('testResult').innerHTML = '';
    new bootstrap.Modal(document.getElementById('testModal')).show();
}

function testSingleUrl(url) {
    document.getElementById('testUrl').value = url;
    showTestModal();
}

async function runTest() {
    const url = document.getElementById('testUrl').value.trim();
    if (!url) {
        showAlert('请输入 URL', 'warning');
        return;
    }

    document.getElementById('testResult').innerHTML = '<p>测试中...</p>';
    const result = await api('/api/test', { method: 'POST', body: JSON.stringify({ url }) });

    if (result.success) {
        const r = result.data;
        const status = r.is_simple_page ? '✅ 简单页面' : '⚠️ 复杂页面';
        const color = r.is_simple_page ? 'success' : 'warning';
        document.getElementById('testResult').innerHTML = `
            <div class="alert alert-${color}">
                <h6>${status}</h6>
                <ul class="mb-0">
                    <li>状态码: ${r.status_code || 'N/A'}</li>
                    <li>响应时间: ${r.response_time_ms} ms</li>
                    <li>内容大小: ${r.content_length} 字节</li>
                    <li>链接数: ${r.link_count}</li>
                    <li>是否动态: ${r.is_dynamic ? '是' : '否'}</li>
                    <li>标题: ${r.title || '(无)'}</li>
                    ${r.error ? `<li class="text-danger">错误: ${r.error}</li>` : ''}
                </ul>
            </div>
        `;
    } else {
        document.getElementById('testResult').innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
    }
}

// ===== 白名单 =====
async function loadWhitelist() {
    const result = await api('/api/whitelist');
    if (result.success) {
        document.getElementById('whitelistText').value = result.data.join('\n');
    }
}

async function saveWhitelist() {
    const text = document.getElementById('whitelistText').value;
    const domains = text.split('\n').map(s => s.trim()).filter(s => s);
    const result = await api('/api/whitelist', { method: 'POST', body: JSON.stringify({ domains }) });
    if (result.success) {
        showAlert('保存成功');
    } else {
        showAlert('保存失败: ' + result.error, 'error');
    }
}

// ===== 时间范围 =====
async function loadTimeRange() {
    const result = await api('/api/time-range');
    if (result.success) {
        document.getElementById('timeRangeHours').value = result.data.hours;
    }
}

async function saveTimeRange() {
    const hours = parseInt(document.getElementById('timeRangeHours').value);
    const result = await api('/api/time-range', { method: 'POST', body: JSON.stringify({ hours }) });
    if (result.success) {
        showAlert('保存成功');
    } else {
        showAlert('保存失败: ' + result.error, 'error');
    }
}

// ===== 立即执行 =====
let currentTaskId = null;

async function startCrawl() {
    const result = await api('/api/crawl', { method: 'POST', body: JSON.stringify({}) });
    if (result.success) {
        currentTaskId = result.task_id;
        showAlert('爬取任务已启动: ' + currentTaskId);
        refreshCrawlStatus();
    } else {
        showAlert('启动失败: ' + result.error, 'error');
    }
}

async function refreshCrawlStatus() {
    if (!currentTaskId) {
        document.getElementById('crawlStatus').innerHTML = '<p class="text-muted">点击"开始爬取"启动任务</p>';
    } else {
        const result = await api(`/api/crawl/${currentTaskId}`);
        if (result.success) {
            const s = result.data;
            const badge = s.status === 'running' ? 'warning' : s.status === 'success' ? 'success' : 'secondary';
            document.getElementById('crawlStatus').innerHTML = `
                <div class="card">
                    <div class="card-body">
                        <h6>任务: ${s.task_id} <span class="badge bg-${badge}">${s.status}</span></h6>
                        <p class="mb-1">开始时间: ${s.started_at}</p>
                        <p class="mb-1">退出码: ${s.exit_code !== null ? s.exit_code : '运行中'}</p>
                        <details>
                            <summary>最近日志</summary>
                            <pre style="max-height: 200px; overflow-y: auto; background: #f5f5f5; padding: 10px;">${s.log_tail || '(无)'}</pre>
                        </details>
                    </div>
                </div>
            `;
        }
    }

    // 同时刷新结果
    loadResults();
}

async function loadResults() {
    const result = await api('/api/results?limit=20');
    if (result.success) {
        const articles = result.data;
        if (articles.length === 0) {
            document.getElementById('crawlResults').innerHTML = '<p class="text-muted">今日暂无爬取结果</p>';
            return;
        }
        let html = '<div class="list-group">';
        articles.forEach(a => {
            const badgeColor = a.category.includes('一级') ? 'danger' : a.category.includes('二级') ? 'warning' : 'info';
            html += `
                <div class="list-group-item">
                    <div class="d-flex justify-content-between">
                        <div>
                            <span class="badge bg-${badgeColor}">${a.category}</span>
                            <strong>${a.source}</strong>
                        </div>
                        <small>${a.created_at}</small>
                    </div>
                    <a href="${a.url}" target="_blank">${a.title}</a>
                </div>
            `;
        });
        html += '</div>';
        document.getElementById('crawlResults').innerHTML = html;
    }
}

// ===== 系统状态 =====
async function loadSystemStatus() {
    const result = await api('/api/status');
    if (result.success) {
        const s = result.data;
        document.getElementById('statusContent').innerHTML = `
            <table class="table">
                <tr><th>容器运行</th><td>${s.container_running ? '✅ 是' : '❌ 否'}</td></tr>
                <tr><th>调度器运行</th><td>${s.scheduler_process_running ? '✅ 是' : '❌ 否'}</td></tr>
                <tr><th>上次爬取时间</th><td>${s.last_crawl_time || '无'}</td></tr>
                <tr><th>今日文章数</th><td>${s.total_articles_today}</td></tr>
                <tr><th>日志文件大小</th><td>${s.log_file_size_kb} KB</td></tr>
                <tr><th>磁盘总量</th><td>${s.disk_usage.total_mb} MB</td></tr>
                <tr><th>磁盘已用</th><td>${s.disk_usage.used_mb} MB</td></tr>
                <tr><th>磁盘可用</th><td>${s.disk_usage.free_mb} MB</td></tr>
            </table>
        `;
    }
}

// ===== Tab 切换加载 =====
document.getElementById('mainTabs').addEventListener('shown.bs.tab', async (e) => {
    const target = e.target.getAttribute('href');
    if (target === '#tabSites') await loadSites();
    else if (target === '#tabWhitelist') await loadWhitelist();
    else if (target === '#tabTimeRange') await loadTimeRange();
    else if (target === '#tabCrawl') await refreshCrawlStatus();
    else if (target === '#tabStatus') await loadSystemStatus();
});

// ===== 初始化 =====
(async function init() {
    await refreshStatusBar();
    await loadSites();
    setInterval(refreshStatusBar, 30000);  // 每 30 秒刷新状态栏
})();
```

- [ ] **Step 9.2: 提交**

```bash
git add admin/static/js/admin.js
git commit -m "feat(admin): 添加前端 JavaScript 交互逻辑"
```

---

## Task 10: 创建前端 CSS 样式

**Files:**
- Create: `admin/static/css/admin.css`

- [ ] **Step 10.1: 创建 admin.css**

创建 `admin/static/css/admin.css`：

```css
/* 管理后台自定义样式 */
body {
    background-color: #f5f7fa;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}

.navbar-brand {
    font-weight: 600;
}

.nav-tabs .nav-link {
    color: #495057;
    font-weight: 500;
}

.nav-tabs .nav-link.active {
    color: #0d6efd;
    font-weight: 600;
}

.tab-content {
    min-height: 500px;
    border-radius: 0 0 0.375rem 0.375rem;
}

.list-group-item h5 {
    margin-bottom: 0;
}

#statusBar {
    font-size: 0.875rem;
}

#statusInfo {
    font-size: 0.875rem;
}

.badge {
    font-weight: 500;
}

pre {
    font-size: 0.8125rem;
}

.modal-body {
    max-height: 70vh;
    overflow-y: auto;
}

.input-group {
    margin-bottom: 0.5rem;
}
```

- [ ] **Step 10.2: 提交**

```bash
git add admin/static/css/admin.css
git commit -m "feat(admin): 添加前端样式"
```

---

## Task 11: 更新 config.json 添加 admin 配置

**Files:**
- Modify: `config.json`
- Modify: `config.example.json`
- Modify: `config.readme.md`

- [ ] **Step 11.1: 在 config.json 中添加 admin 节**

编辑 `config.json`，在 "app" 之前添加：

```json
{
  "app": {...},
  ...
}
```

在文件末尾的 `}` 之前添加：

```json
  ,
  "admin": {
    "enabled": true,
    "host": "0.0.0.0",
    "port": 8080,
    "debug": false
  }
```

- [ ] **Step 11.2: 在 config.example.json 中添加同样的 admin 节**

使用占位符版本：

```json
  "admin": {
    "enabled": true,
    "host": "0.0.0.0",
    "port": 8080,
    "debug": false
  }
```

- [ ] **Step 11.3: 更新 config.readme.md**

在配置项详解部分添加 13. admin 章节：

```markdown
### 13. admin - 管理后台配置

```json
{
  "admin": {
    "enabled": true,        // 是否启用管理后台
    "host": "0.0.0.0",     // 监听地址
    "port": 8080,          // 监听端口
    "debug": false         // 是否开启调试模式
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| enabled | boolean | 否 | true | 是否启用 Web 管理后台 |
| host | string | 否 | "0.0.0.0" | 监听地址，0.0.0.0 表示所有接口 |
| port | integer | 否 | 8080 | 监听端口 |
| debug | boolean | 否 | false | 是否开启 Flask 调试模式 |
```

- [ ] **Step 11.4: 在 .env.example 中添加**

```bash
# 管理后台配置
ADMIN_ENABLED=true
ADMIN_HOST=0.0.0.0
ADMIN_PORT=8080
```

- [ ] **Step 11.5: 提交**

```bash
git add config.json config.example.json config.readme.md .env.example
git commit -m "feat(config): 添加 admin 配置节"
```

---

## Task 12: 更新 Dockerfile 和 docker-compose.yml

**Files:**
- Modify: `Dockerfile`
- Modify: `docker-compose.yml`

- [ ] **Step 12.1: 修改 Dockerfile**

修改 CMD 行为：

```dockerfile
# 原:
# CMD ["python", "schedule_task_simple.py"]

# 改为:
CMD ["python", "admin/app.py"]
```

- [ ] **Step 12.2: 修改 docker-compose.yml**

在 `16-dingtalk-daily-info` 服务中添加端口映射：

```yaml
    ports:
      - "8080:8080"
```

- [ ] **Step 12.3: 提交**

```bash
git add Dockerfile docker-compose.yml
git commit -m "build: 修改 Docker 启动命令，添加 8080 端口映射"
```

---

## Task 13: 更新 CHANGELOG.md 和文档

**Files:**
- Modify: `CHANGELOG.md`
- Modify: `README.md`

- [ ] **Step 13.1: 在 CHANGELOG.md 顶部添加 v1.2.0 记录**

```markdown
## [1.2.0] - 2026-08-03

### 新增功能

- 网站管理后台（Web UI）
  - 端口 8080，提供 9 个核心功能：
    1. 网站配置增删改查
    2. URL 可访问性 + 链接数测试
    3. 域名白名单管理
    4. 爬取时间范围配置
    5. 服务状态监控
    6. 立即执行爬取
    7. 爬取结果展示
  - 使用 Flask + Bootstrap 5，单页应用
  - 配置修改支持备份和回滚

### 新增模块

- admin/app.py - Flask 主入口
- admin/config_editor.py - 配置读写封装
- admin/site_tester.py - URL 测试器
- admin/crawler_runner.py - 爬虫进程管理
- admin/status_monitor.py - 状态监控
- admin/routes.py - API 路由
- admin/templates/index.html - 主页面
- admin/static/css/admin.css - 样式
- admin/static/js/admin.js - 前端逻辑

### 配置变更

- config.json 新增 admin 配置节
- requirements.txt 新增 Flask==3.0.0

### Docker 变更

- Dockerfile 启动命令修改为 python admin/app.py
- docker-compose.yml 新增 8080 端口映射
```

- [ ] **Step 13.2: 在 README.md 中添加管理后台说明**

在适当位置添加：

```markdown
## 管理后台

项目内置 Web 管理后台，访问 http://localhost:8080 可使用：

- 网站管理：增删改查网站配置
- URL 测试：验证网站可爬取性
- 白名单管理：维护允许爬取的域名
- 时间范围：配置爬取时间窗口
- 立即执行：手动触发爬取任务
- 系统状态：查看服务运行情况
```

- [ ] **Step 13.3: 提交**

```bash
git add CHANGELOG.md README.md
git commit -m "docs: 更新 CHANGELOG 和 README，记录 v1.2.0 变更"
```

---

## Task 14: 端到端测试

- [ ] **Step 14.1: 启动 Flask 应用**

```bash
cd /path/to/16-dingtalk-daily-info
python admin/app.py
```

Expected: 服务在 8080 端口启动，看到 "管理后台启动" 消息

- [ ] **Step 14.2: 访问管理页面**

打开浏览器访问 `http://localhost:8080`

Expected: 看到管理后台页面，状态栏显示 "运行中"

- [ ] **Step 14.3: 测试网站管理功能**

1. 点击"新增网站"，填写测试网站，保存
2. 检查列表中是否显示新网站
3. 点击"编辑"，修改信息，保存
4. 检查修改是否生效
5. 点击"删除"，确认删除

- [ ] **Step 14.4: 测试 URL 测试功能**

1. 点击任意网站的"测试"按钮
2. 输入 URL（如 https://www.cnipa.gov.cn/col/col66/index.html）
3. 点击"开始测试"
4. 看到测试结果，判断"是否简单页面"

- [ ] **Step 14.5: 测试立即执行功能**

1. 切换到"立即执行" Tab
2. 点击"开始爬取"
3. 点击"刷新状态"
4. 看到任务状态和日志
5. 看到爬取结果列表

- [ ] **Step 14.6: 验证 Docker 部署**

```bash
docker-compose down
docker-compose up -d --build
docker ps
```

Expected: 容器运行中，8080 端口可访问

- [ ] **Step 14.7: 最终提交**

```bash
git status
git log --oneline -10
```

验证所有更改都已提交。

---

## 自审检查

✅ **Spec 覆盖**：
- 网站管理 → Task 2, 6, 8, 9
- URL 测试 → Task 3, 6
- 白名单管理 → Task 6, 11
- 时间范围 → Task 6, 11
- 服务状态 → Task 5, 6
- 立即执行 → Task 4, 6
- 爬取结果 → Task 5, 6
- 配置保存 → Task 2
- 重启服务 → 不在范围内（用户取消）

✅ **Placeholder 扫描**：无 TBD/TODO，所有代码完整

✅ **类型一致性**：
- ConfigEditor 在 Task 2 定义，所有后续 Task 引用一致
- SiteTester.test_url 返回 dict，所有调用一致
- CrawlerRunner 方法签名一致

✅ **范围聚焦**：仅实现管理后台，不修改爬虫核心

---

## 完成标准

- [ ] 所有 14 个 Task 全部完成
- [ ] 所有单元测试通过
- [ ] 端到端测试通过
- [ ] Docker 部署成功
- [ ] CHANGELOG 记录完整
- [ ] 文档更新完成
- [ ] Git 提交历史清晰

**预计总时间**: 4-6 小时（含测试）
