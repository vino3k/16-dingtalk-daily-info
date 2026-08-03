# admin/site_tester.py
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
        # 启发式：包含脚本标签且链接数 < 3（JS 渲染页面特征）
        is_dynamic = script_count >= 1 and link_count < 3

        # 判断是否为简单页面
        is_simple_page = link_count >= 3 and not is_dynamic

        return {
            'is_simple_page': is_simple_page,
            'link_count': link_count,
            'title': title,
            'is_dynamic': is_dynamic
        }
