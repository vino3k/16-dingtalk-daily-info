"""
爬虫进程管理模块
负责启动、查询、停止爬取任务
"""
import os
import sys
import subprocess
import threading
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
        # 标记本次为手动触发：写入 dedup.db 时使用 manual_crawl 标签
        env['CRAWL_TAG'] = 'manual_crawl'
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
