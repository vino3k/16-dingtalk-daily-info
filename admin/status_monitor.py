"""
服务状态监控模块
提供容器状态、调度器状态、爬取结果等监控信息

v1.4.5 重构：爬取结果/最近爬取时间/今日文章数 全部改读 dedup.db（权威），
JSON 目录（00_new_data/01_old_data）不再被管理后台依赖。
"""
import os
import json
import glob
import sqlite3
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional


class StatusMonitor:
    """服务状态监控器"""

    # 内存缓存：避免每个 /api/status 请求都打一次 DB
    _db_cache: Dict[str, Any] = {}
    _db_cache_lock = threading.Lock()
    _db_cache_ttl_seconds = 5  # 5 秒缓存

    def __init__(self, project_root: str = None):
        if project_root is None:
            self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        else:
            self.project_root = project_root

        self.new_data_dir = os.path.join(self.project_root, '00_new_data')
        self.logs_dir = os.path.join(self.project_root, 'logs')
        # dedup.db 路径（与 dedup_store.py 保持一致）
        self.dedup_db_path = os.path.join(self.project_root, 'data', 'dedup.db')

    # ============================================================
    # dedup.db 读取
    # ============================================================
    def _get_conn(self) -> Optional[sqlite3.Connection]:
        """获取 dedup.db 连接（只读）。"""
        if not os.path.exists(self.dedup_db_path):
            return None
        try:
            uri = f'file:{self.dedup_db_path}?mode=ro'
            conn = sqlite3.connect(uri, uri=True, timeout=5)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception:
            return None

    def _exec_query(self, sql: str, params: tuple = ()) -> List[sqlite3.Row]:
        """执行 SQL 查询并返回 Row 列表；失败返回空。"""
        conn = self._get_conn()
        if conn is None:
            return []
        try:
            cur = conn.execute(sql, params)
            return cur.fetchall()
        except Exception:
            return []
        finally:
            try:
                conn.close()
            except Exception:
                pass

    # ============================================================
    # 对外 API
    # ============================================================
    def get_status(self) -> Dict[str, Any]:
        """
        获取完整服务状态
        """
        return {
            'container_running': self._check_container(),
            'scheduler_process_running': self._check_scheduler(),
            'last_crawl_time': self._get_last_crawl_time(),
            'total_articles_today': self._count_articles_today(),
            'log_file_size_kb': self._get_log_size(),
            'disk_usage': self._get_disk_usage(),
            # v1.4.5 增量：增加总文章数与去重统计
            'total_articles_all': self._count_articles_all(),
            'dedup_db_size_kb': self._get_dedup_db_size(),
        }

    def _check_container(self) -> bool:
        """检查 Docker 容器是否运行"""
        return os.path.exists('/app')  # 在容器内的标志

    def _check_scheduler(self) -> bool:
        """
        检查调度器进程是否运行：
        1) 最近一次爬取时间是否在 30 分钟内
        2) 日志文件 10 分钟内有更新
        """
        try:
            last_crawl = self._get_last_crawl_time()
            if last_crawl:
                try:
                    crawl_time = datetime.strptime(last_crawl, '%Y-%m-%d %H:%M:%S')
                    now = datetime.now()
                    if (now - crawl_time).total_seconds() < 1800:
                        return True
                except ValueError:
                    pass

            log_files = [
                '/app/logs/schedule_task.log',
                '/app/logs/scraper.log',
            ]
            for log_file in log_files:
                if os.path.exists(log_file):
                    mtime = os.path.getmtime(log_file)
                    if (datetime.now().timestamp() - mtime) < 600:
                        return True

            return False
        except Exception:
            # 检测失败时保守返回 True
            return True

    def _get_last_crawl_time(self) -> str:
        """
        获取最近一次爬取时间（v1.4.5：改读 dedup.db 的 MAX(last_seen)）。
        DB 不存在时回退到 JSON 目录 mtime。
        """
        rows = self._exec_query('SELECT MAX(last_seen) AS t FROM crawled_articles')
        if rows and rows[0]['t']:
            return rows[0]['t']
        # 回退：JSON 目录最近修改时间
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
        """
        统计今日爬取的文章数（v1.4.5：改读 dedup.db）。
        """
        today_prefix = datetime.now().strftime('%Y-%m-%d')
        rows = self._exec_query(
            "SELECT COUNT(*) AS c FROM crawled_articles WHERE last_seen LIKE ?",
            (f'{today_prefix}%',)
        )
        if rows:
            return rows[0]['c']
        # 回退：JSON 目录
        if not os.path.exists(self.new_data_dir):
            return 0
        today = datetime.now().strftime('%Y%m%d')
        pattern = os.path.join(self.new_data_dir, f'article_{today}*.json')
        try:
            return len(glob.glob(pattern))
        except Exception:
            return 0

    def _count_articles_all(self) -> int:
        """v1.4.5：累计总文章数。"""
        rows = self._exec_query('SELECT COUNT(*) AS c FROM crawled_articles')
        if rows:
            return rows[0]['c']
        return 0

    def _get_dedup_db_size(self) -> int:
        """v1.4.5：dedup.db 文件大小（KB）。"""
        if os.path.exists(self.dedup_db_path):
            try:
                return os.path.getsize(self.dedup_db_path) // 1024
            except Exception:
                pass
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

    # ============================================================
    # 爬取结果列表（v1.4.5 重写：从 dedup.db 读）
    # ============================================================
    def list_recent_articles(
        self,
        limit: int = 20,
        tag: Optional[str] = None,
        site: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        获取最近爬取的文章列表（v1.4.5：从 dedup.db 读取）。

        Args:
            limit: 最多返回多少条
            tag:   可选筛选；'nightly_crawl' / 'manual_crawl' / 'retry_crawl' / None=全部
            site:  可选站点名模糊筛选

        Returns:
            文章信息列表（与前端 index.html 字段对齐）
        """
        # 1) 优先读 dedup.db
        if os.path.exists(self.dedup_db_path):
            rows = self._query_articles_from_db(limit=limit, tag=tag, site=site)
            if rows is not None:
                return rows

        # 2) 回退到 JSON 目录扫描（兼容历史）
        return self._list_recent_articles_from_json(limit=limit)

    def _query_articles_from_db(
        self,
        limit: int,
        tag: Optional[str] = None,
        site: Optional[str] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        """从 dedup.db 读最近文章。失败返回 None。"""
        conn = self._get_conn()
        if conn is None:
            return None
        try:
            where = []
            params: List[Any] = []
            if tag:
                where.append('tags LIKE ?')
                params.append(f'%{tag}%')
            if site:
                where.append('site LIKE ?')
                params.append(f'%{site}%')
            where_sql = (' WHERE ' + ' AND '.join(where)) if where else ''
            sql = (
                f'SELECT id, url, title, site, category, '
                f'first_crawled, last_seen, crawl_count, tags, file_ref '
                f'FROM crawled_articles{where_sql} '
                f'ORDER BY last_seen DESC, id DESC LIMIT ?'
            )
            params.append(int(limit))
            cur = conn.execute(sql, tuple(params))
            rows = cur.fetchall()
            articles = []
            for r in rows:
                articles.append({
                    'filename': r['file_ref'] or '',
                    'category': r['category'] or '',
                    'title': r['title'] or '',
                    'url': r['url'] or '',
                    'source': r['site'] or '',
                    'created_at': r['last_seen'] or '',
                    'first_crawled': r['first_crawled'] or '',
                    'crawl_count': r['crawl_count'] or 1,
                    'tags': r['tags'] or '',
                    'id': r['id'],
                })
            return articles
        except Exception:
            return None
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _list_recent_articles_from_json(self, limit: int) -> List[Dict[str, Any]]:
        """回退方案：从 00_new_data/*.json 读。"""
        if not os.path.exists(self.new_data_dir):
            return []
        files = glob.glob(os.path.join(self.new_data_dir, 'article_*.json'))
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
                    'created_at': data.get('created_at', ''),
                    'tags': '',
                    'id': 0,
                })
            except Exception:
                continue
        return articles

    def get_article_count_by_tag(self) -> Dict[str, int]:
        """
        v1.4.5 新增：按 tag 统计文章数（用于前端筛选下拉显示数量）。
        """
        result = {
            'all': 0,
            'nightly_crawl': 0,
            'manual_crawl': 0,
            'retry_crawl': 0,
        }
        rows = self._exec_query('SELECT tags, COUNT(*) AS c FROM crawled_articles GROUP BY tags')
        if not rows:
            return result
        for r in rows:
            tags_str = (r['tags'] or '').strip()
            cnt = r['c']
            result['all'] += cnt
            for tag_key in ('nightly_crawl', 'manual_crawl', 'retry_crawl'):
                if tag_key in tags_str:
                    result[tag_key] += cnt
                    break
        return result
