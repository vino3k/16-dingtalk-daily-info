"""
服务状态监控模块
提供容器状态、调度器状态、爬取结果等监控信息
"""
import os
import json
import glob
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
