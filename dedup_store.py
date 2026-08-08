#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
去重存储模块（SQLite 指纹表）
- 单一权威：判断一篇文章是否已爬过，只看 DB，不再依赖文件名
- 标签 + 次数：每次爬取写入 tags + crawl_count
- 不迁移历史：启动时只读 DB，不会去扫 00_new_data/01_old_data 做初始化

设计要点：
- url_hash (sha1) UNIQUE 约束，DB 层兜底
- title_hash (sha1) 做标题级去重
- tags 字段用枚举字符串，便于后续按 tag 过滤：
    nightly_crawl   - 定时调度器触发
    manual_crawl    - 管理后台手动触发
    retry_crawl     - 失败重试
    dup_url         - 同一 URL 重复命中（仅做统计，不入主表）
    dup_title       - 同标题重复命中（仅做统计，不入主表）
- 00_new_data/*.json 仍作为"内容快照"写入，但文件名不再用于查重
"""

import os
import sqlite3
import hashlib
import threading
import logging
from datetime import datetime
from typing import Tuple, Set, Optional, Dict, Any

logger = logging.getLogger(__name__)

# ============================================================
# 路径
# ============================================================
# 解析 PROJECT_ROOT（项目根），与 simple_scraper.py 保持一致
# 兼容直接 import dedup_store 与作为子进程运行两种场景
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.environ.get('PROJECT_ROOT') or _THIS_DIR

DEFAULT_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'dedup.db')

# ============================================================
# 标签枚举（写死在代码里，方便统一引用）
# ============================================================
TAG_NIGHTLY = 'nightly_crawl'
TAG_MANUAL = 'manual_crawl'
TAG_RETRY = 'retry_crawl'
TAG_DUP_URL = 'dup_url'
TAG_DUP_TITLE = 'dup_title'

ALL_TAGS = (TAG_NIGHTLY, TAG_MANUAL, TAG_RETRY, TAG_DUP_URL, TAG_DUP_TITLE)


# ============================================================
# 哈希工具
# ============================================================
def _hash(text: str) -> str:
    """sha1 hex 摘要，32 字符"""
    if not text:
        return ''
    return hashlib.sha1(text.encode('utf-8', errors='ignore')).hexdigest()


def _normalize_title(title: str) -> str:
    """标题归一化：去首尾空白、统一小写"""
    return (title or '').strip().lower()


def url_hash(url: str) -> str:
    return _hash(url or '')


def title_hash(title: str) -> str:
    return _hash(_normalize_title(title))


# ============================================================
# 连接管理（线程安全，进程内单例）
# ============================================================
_local = threading.local()
_db_path = None
_init_lock = threading.Lock()
_initialized = False


def configure(db_path: str = None):
    """
    指定 DB 路径（不指定则用默认 data/dedup.db）。
    通常在 main 入口调用一次即可。
    """
    global _db_path
    _db_path = db_path or DEFAULT_DB_PATH


def _get_conn() -> sqlite3.Connection:
    """每个线程获取一个 sqlite3 连接，check_same_thread=False 共享同一文件"""
    conn = getattr(_local, 'conn', None)
    path = _db_path or DEFAULT_DB_PATH
    if conn is not None:
        try:
            # 轻量校验连接是否还活着
            conn.execute('SELECT 1').fetchone()
            return conn
        except Exception:
            conn = None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path, timeout=10, check_same_thread=False)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA synchronous=NORMAL')
    conn.row_factory = sqlite3.Row
    _local.conn = conn
    return conn


def init_db(db_path: str = None) -> None:
    """
    初始化：建表 + 建索引。幂等可重复调用。
    """
    global _initialized
    if db_path:
        configure(db_path)

    with _init_lock:
        if _initialized:
            return
        conn = _get_conn()
        try:
            conn.executescript('''
                CREATE TABLE IF NOT EXISTS crawled_articles (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    url             TEXT NOT NULL,
                    url_hash        TEXT NOT NULL UNIQUE,
                    title           TEXT,
                    title_hash      TEXT NOT NULL,
                    site            TEXT,
                    category        TEXT,
                    first_crawled   TEXT NOT NULL,
                    last_seen       TEXT NOT NULL,
                    crawl_count     INTEGER NOT NULL DEFAULT 1,
                    tags            TEXT NOT NULL DEFAULT '',
                    file_ref        TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_url_hash
                    ON crawled_articles(url_hash);

                CREATE INDEX IF NOT EXISTS idx_title_hash
                    ON crawled_articles(title_hash);

                CREATE INDEX IF NOT EXISTS idx_first_crawled
                    ON crawled_articles(first_crawled);
            ''')
            conn.commit()
            _initialized = True
            logger.info(f'dedup.db 初始化完成: {_db_path or DEFAULT_DB_PATH}')
        except Exception as e:
            logger.error(f'dedup.db 初始化失败: {e}')
            raise


def _now_iso() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


# ============================================================
# 核心 API
# ============================================================
def is_known(url: str, title: str) -> Dict[str, Any]:
    """
    检查 URL 或 标题是否已经在 DB 里。

    Returns:
        {
            'known': bool,
            'by':    'url' | 'title' | None,
            'record_id': int | None,
            'crawl_count': int | None
        }
    """
    init_db()
    conn = _get_conn()
    u_hash = url_hash(url)
    t_hash = title_hash(title)

    if u_hash:
        row = conn.execute(
            'SELECT id, crawl_count FROM crawled_articles WHERE url_hash = ?',
            (u_hash,)
        ).fetchone()
        if row:
            return {
                'known': True,
                'by': 'url',
                'record_id': row['id'],
                'crawl_count': row['crawl_count']
            }

    if t_hash:
        row = conn.execute(
            'SELECT id, crawl_count FROM crawled_articles WHERE title_hash = ?',
            (t_hash,)
        ).fetchone()
        if row:
            return {
                'known': True,
                'by': 'title',
                'record_id': row['id'],
                'crawl_count': row['crawl_count']
            }

    return {'known': False, 'by': None, 'record_id': None, 'crawl_count': None}


def record_crawl(
    item: Dict[str, Any],
    tag: str,
    file_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    记录一次爬取。

    Args:
        item: 文章 dict，至少包含 url/title/site/category
        tag:  标签，必须在 ALL_TAGS 中
        file_path: 本次保存的 JSON 文件路径（仅记录，不要求存在）

    Returns:
        {
            'new': bool,           # 是否新文章
            'record_id': int,
            'crawl_count': int,    # 累计爬取次数
            'tag': str             # 实际写入的标签
        }
    """
    if tag not in ALL_TAGS:
        # 容错：未知 tag 也允许写入，但记 warning
        logger.warning(f'未知 tag: {tag}（建议使用 ALL_TAGS 中的值）')

    init_db()
    conn = _get_conn()

    url = (item.get('link') or item.get('url') or '').strip()
    title = (item.get('title') or '').strip()
    site = (item.get('site') or item.get('source') or '').strip()
    category = (item.get('category') or '').strip()
    u_hash = url_hash(url)
    t_hash = title_hash(title)
    now = _now_iso()

    if not u_hash:
        # 没有 URL 时无法做主键去重，记录日志并跳过
        logger.warning(f'记录爬取时缺少 URL，跳过: {title}')
        return {'new': False, 'record_id': -1, 'crawl_count': 0, 'tag': tag}

    try:
        # 已有记录：追加 tag + 累加 crawl_count
        row = conn.execute(
            'SELECT id, crawl_count, tags FROM crawled_articles WHERE url_hash = ?',
            (u_hash,)
        ).fetchone()

        if row:
            existing_tags = (row['tags'] or '').split(',')
            new_tags = [t for t in existing_tags if t]
            if tag and tag not in new_tags:
                new_tags.append(tag)
            merged_tags = ','.join(new_tags)

            conn.execute('''
                UPDATE crawled_articles
                SET last_seen   = ?,
                    crawl_count = crawl_count + 1,
                    tags        = ?,
                    title       = COALESCE(NULLIF(?, ''), title),
                    site        = COALESCE(NULLIF(?, ''), site),
                    category    = COALESCE(NULLIF(?, ''), category),
                    file_ref    = COALESCE(?, file_ref)
                WHERE id = ?
            ''', (now, merged_tags, title, site, category, file_path, row['id']))
            conn.commit()
            return {
                'new': False,
                'record_id': row['id'],
                'crawl_count': row['crawl_count'] + 1,
                'tag': tag
            }

        # 新记录
        cur = conn.execute('''
            INSERT INTO crawled_articles
                (url, url_hash, title, title_hash, site, category,
                 first_crawled, last_seen, crawl_count, tags, file_ref)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
        ''', (url, u_hash, title, t_hash, site, category,
              now, now, tag, file_path))
        conn.commit()
        return {
            'new': True,
            'record_id': cur.lastrowid,
            'crawl_count': 1,
            'tag': tag
        }
    except sqlite3.IntegrityError:
        # 极端并发下 UNIQUE 冲突：降级为 UPDATE
        logger.debug(f'UNIQUE 冲突，降级为 UPDATE: {u_hash}')
        conn.execute('''
            UPDATE crawled_articles
            SET last_seen   = ?,
                crawl_count = crawl_count + 1,
                file_ref    = COALESCE(?, file_ref)
            WHERE url_hash = ?
        ''', (now, file_path, u_hash))
        conn.commit()
        row = conn.execute(
            'SELECT id, crawl_count FROM crawled_articles WHERE url_hash = ?',
            (u_hash,)
        ).fetchone()
        return {
            'new': False,
            'record_id': row['id'] if row else -1,
            'crawl_count': row['crawl_count'] if row else 0,
            'tag': tag
        }


def load_seen() -> Tuple[Set[str], Set[str]]:
    """
    启动时加载所有 url_hash + title_hash 到内存。
    返回 (url_hashes, title_hashes) 两个集合。

    注意：只在 main 入口的启动阶段调用一次，避免重复 IO。
    """
    init_db()
    conn = _get_conn()
    try:
        rows = conn.execute('SELECT url_hash, title_hash FROM crawled_articles').fetchall()
        url_hashes = {r['url_hash'] for r in rows if r['url_hash']}
        title_hashes = {r['title_hash'] for r in rows if r['title_hash']}
        return url_hashes, title_hashes
    except Exception as e:
        logger.error(f'加载 dedup 集合失败: {e}')
        return set(), set()


def stats() -> Dict[str, Any]:
    """
    统计信息（供 /api/dedup/stats 使用）。
    """
    init_db()
    conn = _get_conn()
    try:
        total = conn.execute('SELECT COUNT(*) AS c FROM crawled_articles').fetchone()['c']
        dup = conn.execute(
            'SELECT COUNT(*) AS c FROM crawled_articles WHERE crawl_count > 1'
        ).fetchone()['c']
        top_repeat = conn.execute('''
            SELECT id, title, url, crawl_count, last_seen
            FROM crawled_articles
            WHERE crawl_count > 1
            ORDER BY crawl_count DESC, last_seen DESC
            LIMIT 20
        ''').fetchall()
        return {
            'total': total,
            'dup_count': dup,
            'top_repeat': [dict(r) for r in top_repeat]
        }
    except Exception as e:
        logger.error(f'读取 dedup 统计失败: {e}')
        return {'total': 0, 'dup_count': 0, 'top_repeat': []}


def reset() -> None:
    """
    清空所有去重记录（仅在调试/迁移场景使用）。
    """
    init_db()
    conn = _get_conn()
    conn.execute('DELETE FROM crawled_articles')
    conn.commit()
    logger.warning('dedup.db 已清空')


if __name__ == '__main__':
    # 单独运行时：建表 + 输出统计
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    init_db()
    s = stats()
    print(f'总数: {s["total"]}, 重复(>1次): {s["dup_count"]}')
    for r in s['top_repeat'][:5]:
        print(f'  - [{r["crawl_count"]}次] {r["title"][:40]} | {r["url"][:60]}')
