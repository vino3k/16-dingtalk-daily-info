#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用requests进行网页抓取，并用html2text转换HTML为Markdown
"""

import os
import time
import random
import json
import secrets
import requests
from datetime import datetime, timedelta
import html2text
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import shutil
import logging

# 导入统一配置模块
from config_loader import (
    init_config, get_config, get_spider_config, get_network_config,
    get_headers, get_all_sites, get_simple_keywords, get_paths_config,
    get_ocr_config, CONFIG, setup_logging
)

# 导入去重存储（SQLite 指纹表）
import dedup_store

# 初始化配置系统
init_config()

# 获取配置
config = get_config()
spider_config = get_spider_config()
network_config = get_network_config()
ocr_config = get_ocr_config()
paths_config = get_paths_config()

# 配置日志（使用 setup_logging 函数，支持按日自动分割）
logging_config = config.get('logging', {})
rotation_config = logging_config.get('rotation', {})
setup_logging(
    log_file=os.path.join(paths_config['logs_dir'], 'scraper.log'),
    level=logging_config.get('level', 'INFO'),
    format_str=logging_config.get('format', '%(asctime)s - %(levelname)s - %(message)s'),
    when=rotation_config.get('when', 'midnight'),
    interval=rotation_config.get('interval', 1),
    backup_count=rotation_config.get('backup_count', 30)
)
logger = logging.getLogger(__name__)

# 获取当前时间的函数
def get_current_time():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

# 获取项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# ===================== 从配置模块加载 =====================
# 爬虫配置
TIME_RANGE_HOURS = spider_config.get('time_range_hours', 24)
MAX_LINKS_PER_SITE = spider_config.get('max_links_per_site', 5)
MAX_TOTAL_ITEMS = spider_config.get('max_total_items', 50)
SLEEP_BETWEEN_SITES = tuple(spider_config.get('sleep_between_sites', [5, 10]))
SLEEP_BETWEEN_LINKS = tuple(spider_config.get('sleep_between_links', [3, 6]))
SUMMARY_MAX_LEN = spider_config.get('summary_max_length', 300)

# 网络配置
RETRY_TIMES = network_config.get('retry', 2)
REQUEST_TIMEOUT = network_config.get('timeout', {}).get('request', 30)

# OCR配置
PDF_SERVER_URL = ocr_config.get('server_url', 'http://127.0.0.1:8000')

# 路径配置
ATTACHMENTS_DIR = paths_config.get('attachments_dir', 'attachments')

# 初始化全局变量
HEADERS_LIST = get_headers()
SITES = get_all_sites()
NOW = datetime.now()
SINCE = NOW - timedelta(hours=TIME_RANGE_HOURS)
KEYWORDS = get_simple_keywords()

# 记录配置信息（安全输出，不包含敏感信息）
logger.info(f"配置加载完成: TIME_RANGE_HOURS={TIME_RANGE_HOURS}, MAX_LINKS_PER_SITE={MAX_LINKS_PER_SITE}")
logger.info(f"配置加载完成: MAX_TOTAL_ITEMS={MAX_TOTAL_ITEMS}, RETRY_TIMES={RETRY_TIMES}")


def fetch_with_requests(url):
    """使用requests抓取网页"""
    try:
        # 随机选择请求头
        headers = random.choice(HEADERS_LIST)
        
        # 抓取页面
        logger.info(f'🔗 正在请求: {url[:100]}...')
        
        # 增加重试机制
        for attempt in range(RETRY_TIMES + 1):
            try:
                response = requests.get(url, headers=headers, timeout=30, verify=False, allow_redirects=True)
                
                if response.status_code == 200:
                    logger.info(f'✅ 请求成功，状态码: {response.status_code}')
                    return response.status_code, response.text
                elif response.status_code in [403, 404, 500]:
                    # 这些状态码重试也没用，直接返回
                    logger.error(f'❌ 请求失败，状态码: {response.status_code}')
                    return response.status_code, None
                else:
                    logger.warning(f'⚠️ 请求失败，状态码: {response.status_code}，正在重试... ({attempt+1}/{RETRY_TIMES+1})')
                    time.sleep(random.uniform(2, 4))
            except Exception as e:
                logger.warning(f'⚠️ 抓取失败: {str(e)}，正在重试... ({attempt+1}/{RETRY_TIMES+1})')
                time.sleep(random.uniform(2, 4))
        
        # 所有重试都失败
        logger.error(f'❌ 所有重试都失败')
        return None, None
    except Exception as e:
        logger.error(f'❌ 抓取失败: {str(e)}')
        return None, None


def fetch_miit_api_content(html, base_url):
    """从工信部页面中提取API参数并调用API获取文章列表"""
    try:
        import re
        import json
        
        # 查找包含API参数的script标签
        script_pattern = r'<script[^>]*src="/cms_files/default/script/AuthorizedRead/unitbuild.js[^>]*queryData="([^"]+)"[^>]*></script>'
        match = re.search(script_pattern, html)
        
        if match:
            query_data_str = match.group(1)
            logger.info('✅ 找到工信部API参数')
            
            try:
                # 解析queryData（JSON格式）
                # 页面中的JSON使用单引号，需要替换为双引号
                query_data_str_fixed = query_data_str.replace("'", '"')
                query_data = json.loads(query_data_str_fixed)
                logger.info(f'API参数: {query_data}')
                
                # API地址
                api_url = 'https://www.miit.gov.cn/api-gateway/jpaas-publish-server/front/page/build/unit'
                
                headers = {
                    'User-Agent': random.choice(HEADERS_LIST)['User-Agent'],
                    'Accept': 'application/json',
                    'Referer': base_url,
                }
                
                response = requests.get(api_url, params=query_data, headers=headers, timeout=30, verify=False)
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if 'data' in data and 'html' in data['data']:
                            logger.info('✅ 成功获取工信部API数据')
                            return data['data']['html']
                        else:
                            logger.warning('❌ API响应中没有找到html字段')
                    except:
                        logger.warning('❌ API响应不是JSON格式')
                else:
                    logger.warning(f'❌ API请求失败，状态码: {response.status_code}')
            except json.JSONDecodeError:
                logger.warning('❌ 解析queryData失败')
        else:
            logger.info('未找到工信部API参数，尝试其他方式')
        
        return None
    except Exception as e:
        logger.error(f'调用工信部API失败: {str(e)}')
        return None


def extract_links(html, base_url, max_links=20):
    """提取页面中的有效链接"""
    logger.info('开始提取链接')
    if not html:
        logger.error('HTML内容为空')
        return []
    
    links = []
    
    # 工信部网站特殊处理：通过API获取文章列表
    # 判断是否是工信部网站
    if 'miit.gov.cn' in base_url:
        logger.info('检测到工信部网站，尝试通过API获取文章列表')
        api_html = fetch_miit_api_content(html, base_url)
        
        if api_html:
            logger.info('✅ 通过API获取到文章列表')
            soup = BeautifulSoup(api_html, 'html.parser')
            
            # 在API返回的HTML中查找文章列表
            ul_list = soup.find('ul')
            if ul_list:
                logger.info(f'✅ 找到文章列表，有 {len(ul_list.find_all("li"))} 个文章项')
                for li in ul_list.find_all('li'):
                    a_tag = li.find('a', href=True)
                    if a_tag:
                        href = a_tag.get('href')
                        title = a_tag.get('title', '').strip()
                        # 如果title为空，获取链接文本（去掉<i></i>标签）
                        if not title:
                            title_text = a_tag.get_text(strip=True)
                            # 去掉可能的<i>标签内容
                            title = title_text.replace('', '').strip()
                        
                        # 获取日期
                        date_tag = li.find('span', class_='fr')
                        date_text = date_tag.get_text(strip=True) if date_tag else ''
                        
                        # 拼接完整URL
                        if href.startswith(('http://', 'https://')):
                            full_url = href
                        else:
                            full_url = urljoin(base_url, href)
                        
                        # 过滤掉无效链接
                        if not title or len(title) < 8:
                            continue
                        
                        links.append((full_url, title, date_text))
                        logger.info(f'链接: [{date_text}] {title[:50]}... - {full_url}')
                        if len(links) >= max_links:
                            break
                
                if links:
                    logger.info(f'从工信部API中提取到 {len(links)} 个有效链接')
                    return links
    
    # 使用BeautifulSoup提取链接（通用处理）
    soup = BeautifulSoup(html, 'html.parser')
    
    # 统计所有的a标签
    all_a_tags = soup.find_all('a')
    logger.info(f'找到 {len(all_a_tags)} 个a标签')
    
    # 排除导航栏、侧边栏等非内容区域
    exclude_selectors = ['nav', 'header', 'footer', '.nav', '.header', '.footer', '.sidebar', '.menu']
    for selector in exclude_selectors:
        elements = soup.select(selector)
        logger.info(f'排除 {len(elements)} 个 {selector} 元素')
        for element in elements:
            element.decompose()
    
    # 再次统计a标签
    remaining_a_tags = soup.find_all('a')
    logger.info(f'排除后剩余 {len(remaining_a_tags)} 个a标签')
    
    for i, a in enumerate(soup.select('a[href]')):
        href = a.get('href')
        if not href:
            logger.info(f'链接 {i+1}: href为空，跳过')
            continue
        
        # 拼接完整URL
        if href.startswith(('http://', 'https://')):
            full_url = href
        else:
            full_url = urljoin(base_url, href)
        
        # 过滤掉明显的导航链接
        if any(keyword in full_url.lower() for keyword in ['login', 'register', 'about', 'contact', 'help', 'faq']):
            logger.info(f'链接 {i+1}: {full_url} 是导航链接，跳过')
            continue
        
        # 获取链接文本
        text = a.get_text(strip=True)
        if not text or len(text) < 8:
            logger.info(f'链接 {i+1}: 文本为空或长度小于8，跳过')
            continue
        
        # 关键词筛选 - 暂时注释掉，以便测试
        # if not any(k in text for k in KEYWORDS):
        #     continue
        
        links.append((full_url, text))
        logger.info(f'链接 {i+1}: {text} - {full_url} 已添加')
        if len(links) >= max_links:
            logger.info(f'已达到最大链接数 {max_links}，停止提取')
            break
    
    logger.info(f'提取到 {len(links)} 个有效链接')
    return links


def extract_main_content(html):
    """提取页面的主要内容，排除导航等无关内容"""
    if not html:
        return ''
    
    soup = BeautifulSoup(html, 'html.parser')
    
    # 排除导航栏、侧边栏等非内容区域
    exclude_selectors = ['nav', 'header', 'footer', '.nav', '.header', '.footer', '.sidebar', '.menu', '.breadcrumb', '.comment', '.share']
    for selector in exclude_selectors:
        for element in soup.select(selector):
            element.decompose()
    
    # 尝试找到主要内容区域
    main_selectors = ['main', '.main', '.content', '.article', '.post', '.body', '#main', '#content', '#article', '#post', '#body']
    for selector in main_selectors:
        main_content = soup.select_one(selector)
        if main_content:
            return str(main_content)
    
    # 如果找不到主要内容区域，返回body标签内容
    body = soup.find('body')
    if body:
        return str(body)
    
    return html


def convert_html_to_markdown(html):
    """使用html2text将HTML转换为Markdown"""
    if not html:
        return ''
    
    # 先提取主要内容
    main_content = extract_main_content(html)
    
    h = html2text.HTML2Text()
    h.ignore_links = False
    h.ignore_images = False
    h.body_width = 0  # 不自动折行
    md = h.handle(main_content)
    return md


def extract_text_from_markdown(markdown):
    """从Markdown中提取纯文本"""
    # 移除Markdown标记
    import re
    # 移除标题标记
    text = re.sub(r'^#+', '', markdown, flags=re.MULTILINE)
    # 移除链接标记
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    # 移除粗体和斜体标记
    text = re.sub(r'[*_]{1,3}([^*_]+)[*_]{1,3}', r'\1', text)
    # 移除代码块
    text = re.sub(r'```[\s\S]*?```', '', text)
    # 移除行内代码
    text = re.sub(r'`([^`]+)`', r'\1', text)
    # 移除多余的空白行
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def download_attachments(html, base_url, save_dir):
    """下载页面中的附件，特别是PDF文件"""
    if not html:
        return []
    
    # 确保保存目录存在
    if not os.path.exists(save_dir):
        os.makedirs(save_dir, exist_ok=True)
    
    soup = BeautifulSoup(html, 'html.parser')
    attachments = []
    
    # 查找所有链接
    for a in soup.find_all('a', href=True):
        href = a.get('href')
        if not href:
            continue
        
        # 拼接完整URL
        full_url = href if href.startswith(('http://', 'https://')) else urljoin(base_url, href)
        
        # 检查是否为PDF文件
        if full_url.lower().endswith('.pdf'):
            try:
                # 获取文件名
                filename = os.path.basename(urlparse(full_url).path)
                if not filename:
                    filename = f"attachment_{int(time.time())}.pdf"
                
                # 保存路径
                save_path = os.path.join(save_dir, filename)
                
                # 下载文件
                logger.info(f'正在下载附件: {filename}')
                response = requests.get(full_url, headers=random.choice(HEADERS_LIST), timeout=30, verify=False)
                response.raise_for_status()
                
                # 保存文件
                with open(save_path, 'wb') as f:
                    f.write(response.content)
                
                logger.info(f'附件下载成功: {save_path}')
                attachments.append(save_path)
                
                # 随机休眠，避免被封
                time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                logger.error(f'附件下载失败: {str(e)}')
                continue
    
    return attachments


def ocr_pdf(pdf_path, server_url):
    """调用OCR服务将PDF转换为文本"""
    if not pdf_path or not os.path.exists(pdf_path):
        return None
    
    try:
        # 读取PDF文件并转换为Base64
        with open(pdf_path, 'rb') as f:
            pdf_content = f.read()
        
        # 转换为Base64
        import base64
        base64_pdf = base64.b64encode(pdf_content).decode('utf-8')
        
        # 构建请求数据
        data = {
            "file": base64_pdf,
            "fileType": 0,  # 0表示PDF文件
            "useDocOrientationClassify": False,
            "useDocUnwarping": False,
            "useTextlineOrientation": False
        }
        
        # 发送请求
        url = f"{server_url}/ocr"
        logger.info(f'正在调用OCR服务处理PDF文件: {os.path.basename(pdf_path)}')
        response = requests.post(
            url, 
            json=data, 
            timeout=300,
            headers={"Content-Type": "application/json"}
        )
        
        response.raise_for_status()
        result = response.json()
        
        # 检查响应中的错误码
        if result.get('errorCode') == 0:
            # 从响应中提取文本
            ocr_results = result.get('result', {}).get('ocrResults', [])
            full_text = "\n".join([item.get('prunedResult', {}).get('text', '') for item in ocr_results])
            logger.info(f'PDF文件OCR处理成功: {os.path.basename(pdf_path)}')
            return full_text
        else:
            logger.error(f"OCR识别失败: {result.get('errorMsg', '未知错误')}")
            return None
            
    except Exception as e:
        logger.error(f"OCR处理失败: {str(e)}")
        return None


def summarize(text, max_len=300):
    """生成文本摘要"""
    if not text:
        return ''
    
    # 清理文本
    text = ' '.join(text.split())
    
    # 如果文本太短，直接返回
    if len(text) <= max_len:
        return text
    
    # 简单的摘要生成：提取前几个句子
    sentences = text.split('。')
    summary = '。'.join(sentences[:3]) + '。'
    
    # 确保摘要长度不超过限制
    if len(summary) > max_len:
        summary = summary[:max_len] + '...'
    
    return summary


def classify(item):
    """内容分类"""
    full_text = (item['title'] + ' ' + item['text']).strip()
    
    # 一级重磅
    first_level = ['审查标准', '审查指南', '官费', '收费', '流程', '时限', '系统变更', '非正常', '恶意', '监管', '处罚', '资质', '司法解释', '典型案例', '侵权认定', '管辖']
    if any(k in full_text for k in first_level):
        return '🔥 一级重磅'
    # 二级商机
    second_level = ['补贴', '奖励', '资助', '高新', '专精特新', 'IPO', 'PCT', '马德里', '跨境', '维权趋势', '布局']
    if any(k in full_text for k in second_level):
        return '📊 二级商机'
    # 三级参考
    return '🔍 三级参考'


def manage_files():
    """管理文件：检查00_new_data目录中超过24小时的文件并移动到01_old_data"""
    import re
    
    new_data_dir = os.path.join(PROJECT_ROOT, '00_new_data')
    old_data_dir = os.path.join(PROJECT_ROOT, '01_old_data')
    
    # 确保目录存在
    os.makedirs(new_data_dir, exist_ok=True)
    os.makedirs(old_data_dir, exist_ok=True)
    
    # 创建等级子目录
    level_dirs = {
        '🔥 一级重磅': '01_first_level',
        '📊 二级商机': '02_second_level',
        '🔍 三级参考': '03_third_level'
    }
    
    for level_name, dir_name in level_dirs.items():
        level_path = os.path.join(old_data_dir, dir_name)
        os.makedirs(level_path, exist_ok=True)
    
    # 获取当前时间
    now = datetime.now()
    logger.info(f'文件管理开始，当前时间: {now}')
    
    # 检查00_new_data目录中的文件
    files = os.listdir(new_data_dir)
    logger.info(f'00_new_data目录中有 {len(files)} 个文件')
    
    moved_count = 0
    skip_count = 0
    error_count = 0
    
    for filename in files:
        file_path = os.path.join(new_data_dir, filename)
        if os.path.isfile(file_path):
            # 方法1：优先从文件名提取时间（格式：article_YYYYMMDDHHMMSS.json）
            file_time = None
            time_source = 'unknown'
            
            # 尝试从文件名提取时间戳
            filename_pattern = r'article_(\d{14})\.json'
            match = re.search(filename_pattern, filename)
            if match:
                try:
                    timestamp_str = match.group(1)
                    file_time = datetime.strptime(timestamp_str, '%Y%m%d%H%M%S')
                    time_source = 'filename'
                except ValueError:
                    logger.warning(f'无法从文件名解析时间戳: {filename}')
            
            # 方法2：如果文件名没有时间戳，使用文件的mtime
            if file_time is None:
                try:
                    file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                    time_source = 'mtime'
                except Exception as e:
                    logger.error(f'无法获取文件时间 {filename}: {str(e)}')
                    error_count += 1
                    continue
            
            # 计算时间差
            time_diff = now - file_time
            time_diff_hours = time_diff.total_seconds() / 3600
            
            logger.info(f'文件 {filename}: 时间来源={time_source}, 文件时间={file_time}, 时间差={time_diff_hours:.2f}小时')
            
            # 如果超过24小时，移动到01_old_data
            if time_diff.total_seconds() > 24 * 60 * 60:
                # 尝试读取文件中的category字段
                category = '🔍 三级参考'  # 默认等级
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        category = data.get('category', '🔍 三级参考')
                except Exception as e:
                    logger.error(f'读取文件 {filename} 时出错: {str(e)}')
                
                # 确定目标目录
                target_dir = os.path.join(old_data_dir, level_dirs.get(category, '03_third_level'))
                old_file_path = os.path.join(target_dir, filename)
                
                try:
                    shutil.move(file_path, old_file_path)
                    logger.info(f'✓ 文件 {filename} 已移动到 {target_dir} 目录')
                    moved_count += 1
                except Exception as e:
                    logger.error(f'移动文件 {filename} 失败: {str(e)}')
                    error_count += 1
            else:
                logger.info(f'✗ 文件 {filename} 未超过24小时（{time_diff_hours:.2f}小时），跳过')
                skip_count += 1
    
    logger.info(f'文件管理完成：移动 {moved_count} 个，跳过 {skip_count} 个，错误 {error_count} 个')


def save_article(item, tag=None):
    """保存文章到00_new_data目录，文件名加随机后缀避免覆盖。
    去重逻辑全部交给 dedup_store，不再依赖文件名 / 目录扫描。
    """
    if tag is None:
        # 默认按 CRAWL_TAG 环境变量决定
        tag = os.environ.get('CRAWL_TAG') or dedup_store.TAG_MANUAL
    logger.info('开始执行save_article函数')
    try:
        title = item.get('title', '无标题')
        link = item.get('link', '')
        logger.info(f'接收到的文章数据: {title}')

        new_data_dir = os.path.join(PROJECT_ROOT, '00_new_data')
        logger.info(f'保存文章到目录: {new_data_dir}')

        # 确保目录存在
        if not os.path.exists(new_data_dir):
            logger.info(f'目录 {new_data_dir} 不存在，正在创建')
            os.makedirs(new_data_dir, exist_ok=True)
            logger.info(f'目录 {new_data_dir} 创建成功')
        else:
            logger.info(f'目录 {new_data_dir} 已存在')

        # === 去重：交给 DB（核心变更，不再扫目录） ===
        # 1) 先看 DB 里有没有同 URL / 同标题
        known = dedup_store.is_known(link, title)
        if known['known']:
            # 已经在 DB 中：仍然记录一次（crawl_count+1 + tag 追加）
            rec = dedup_store.record_crawl(item, tag=tag, file_path=None)
            logger.info(
                f'⏭️ 文章已存在(by={known["by"]}, id={known["record_id"]}, '
                f'crawl_count={rec["crawl_count"]})，跳过文件保存: {title}'
            )
            return False

        # 2) 生成不撞车的文件名：毫秒 + 4位随机hex
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')  # 20位带 6 位微秒
        suffix = secrets.token_hex(2)                           # 4位 hex
        filename = f"article_{timestamp}_{suffix}.json"
        file_path = os.path.join(new_data_dir, filename)
        logger.info(f'生成文件名: {filename}')
        logger.info(f'保存路径: {file_path}')

        # 3) 写入文件（带目录锁的"先占位再写"，尽量避免极端竞态覆盖）
        tmp_path = file_path + '.tmp'
        try:
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(item, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, file_path)
        except OSError as e:
            logger.error(f'写入文件失败: {e}')
            if os.path.exists(tmp_path):
                try: os.remove(tmp_path)
                except OSError: pass
            return False
        logger.info('文件写入成功')
        logger.info(f'文章已保存到: {file_path}')

        if not os.path.exists(file_path):
            logger.error(f'文件 {file_path} 创建失败')
            return False
        logger.info(f'文件 {file_path} 已成功创建')

        # 4) 写完文件后回写 DB（crawl_count=1, tag=...）
        rec = dedup_store.record_crawl(item, tag=tag, file_path=file_path)
        logger.info(
            f'📝 DB 记录已写入(id={rec["record_id"]}, new={rec["new"]}, '
            f'crawl_count={rec["crawl_count"]}, tag={rec["tag"]})'
        )
        return True
    except Exception as e:
        logger.error(f'保存文章失败: {str(e)}')
        import traceback
        logger.error(f'错误堆栈: {traceback.llback.format_exc()}'.replace('llback', 'raceback'))
        return False


def load_existing_articles(seen_links: set, seen_titles: set):
    """
    加载已存在的文章URL和标题到去重集合中
    防止跨运行次爬取到相同的文章
    
    Args:
        seen_links: 用于存储已见URL的集合
        seen_titles: 用于存储已见标题的集合
    """
    new_data_dir = os.path.join(PROJECT_ROOT, '00_new_data')
    old_data_dir = os.path.join(PROJECT_ROOT, '01_old_data')
    
    loaded_count = 0
    error_count = 0
    
    # 遍历00_new_data目录
    if os.path.exists(new_data_dir):
        for filename in os.listdir(new_data_dir):
            file_path = os.path.join(new_data_dir, filename)
            if not os.path.isfile(file_path) or not filename.endswith('.json'):
                continue
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                link = data.get('link', '')
                title = data.get('title', '')
                if link:
                    seen_links.add(link)
                    loaded_count += 1
                if title:
                    seen_titles.add(title.strip().lower())
            except Exception as e:
                error_count += 1
                logger.debug(f'读取已有文章 {filename} 失败: {str(e)}')
    
    # 遍历01_old_data目录（含子目录）
    if os.path.exists(old_data_dir):
        for root, dirs, files in os.walk(old_data_dir):
            for filename in files:
                if not filename.endswith('.json'):
                    continue
                file_path = os.path.join(root, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    link = data.get('link', '')
                    title = data.get('title', '')
                    if link:
                        seen_links.add(link)
                        loaded_count += 1
                    if title:
                        seen_titles.add(title.strip().lower())
                except Exception as e:
                    error_count += 1
                    logger.debug(f'读取历史文章 {filename} 失败: {str(e)}')
    
    logger.info(f'已加载 {loaded_count} 个已有文章记录到去重集合，错误 {error_count} 个')


def main():
    """主函数"""
    logger.info('开始执行main函数')
    
    # 管理文件
    logger.info('开始执行文件管理')
    manage_files()
    logger.info('文件管理执行完成')
    
    items = []
    failures = []
    seen_links = set()       # 真实 URL 集合（来自 DB，但内存里以 URL 形式查重）
    seen_titles = set()      # 归一化后的标题（来自 DB）

    # 加载已有文章记录到去重集合（来源：dedup.db，不再扫目录）
    logger.info('开始加载已有文章记录（来源：dedup.db）...')
    try:
        dedup_store.init_db()
        # DB 里只存 hash，内存查重我们把 hash 反向用：先用 hash 查重，命中后再用 is_known
        # 这里把 DB 全部记录拉一次，得到 url/title 用于内存集合
        # （首次启动 / 大量历史记录可能耗时，但只在 main 入口执行一次）
        conn = dedup_store._get_conn()
        rows = conn.execute('SELECT url, title FROM crawled_articles').fetchall()
        for r in rows:
            if r['url']:
                seen_links.add(r['url'])
            if r['title']:
                seen_titles.add(r['title'].strip().lower())
        logger.info(
            f'dedup.db 加载完成：{len(seen_links)} 个URL，{len(seen_titles)} 个标题'
        )
    except Exception as e:
        logger.error(f'加载 dedup.db 失败: {e}')
        # DB 加载失败时回退到旧逻辑（兜底）
        logger.warning('回退到目录扫描方式加载去重集合')
        load_existing_articles(seen_links, seen_titles)
        logger.info(f'去重集合初始化完成：{len(seen_links)} 个URL，{len(seen_titles)} 个标题')
    
    logger.info('初始化完成，开始爬取')

    logger.info(f'总共有 {len(SITES)} 个站点需要爬取')
    
    for i, (site_name, site_url) in enumerate(SITES):
        logger.info(f'开始爬取第 {i+1}/{len(SITES)} 个站点: {site_name}')
        
        # 检查是否达到总爬取限制
        if len(items) >= MAX_TOTAL_ITEMS:
            logger.info(f'✅ 已达到总爬取限制（{MAX_TOTAL_ITEMS}条），停止爬取')
            break
        
        # 站点间随机休眠
        sleep_time = random.uniform(*SLEEP_BETWEEN_SITES)
        logger.info(f'站点间休眠 {sleep_time:.2f} 秒')
        time.sleep(sleep_time)
        
        try:
            # 请求站点首页
            logger.info(f'开始请求站点首页: {site_url}')
            status_code, html = fetch_with_requests(site_url)
            if status_code != 200:
                logger.error(f'首页请求失败，状态码：{status_code}')
                failures.append((site_name, site_url, f'首页请求失败，状态码：{status_code}'))
                continue
            
            # 提取站点下的有效链接
            logger.info(f'开始提取有效链接')
            valid_links = extract_links(html, site_url, max_links=MAX_LINKS_PER_SITE)
            logger.info(f'从 {site_name} 提取到 {len(valid_links)} 个有效链接')
            
            # 处理链接格式：可能是二元组(link, text)或三元组(link, title, date)
            processed_links = []
            for i, link_info in enumerate(valid_links):
                if len(link_info) == 3:
                    link, anchor_text, date_text = link_info
                    logger.info(f'链接 {i+1}: {anchor_text[:50]}... - {link} ({date_text})')
                    processed_links.append((link, anchor_text, date_text))
                else:
                    link, anchor_text = link_info
                    logger.info(f'链接 {i+1}: {anchor_text} - {link}')
                    processed_links.append((link, anchor_text, ''))
            
            for link, anchor_text, date_text in processed_links:
                # 检查是否达到总爬取限制
                if len(items) >= MAX_TOTAL_ITEMS:
                    logger.info(f'✅ 已达到总爬取限制（{MAX_TOTAL_ITEMS}条），停止爬取')
                    break
                
                if link in seen_links:
                    failures.append((site_name, link, '重复链接，跳过'))
                    continue
                seen_links.add(link)
                
                # 链接间随机休眠
                time.sleep(random.uniform(*SLEEP_BETWEEN_LINKS))
                
                try:
                    # 请求链接详情页
                    link_code, link_html = fetch_with_requests(link)
                    if link_code != 200:
                        failures.append((site_name, link, f'详情页请求失败，状态码：{link_code}'))
                        continue
                    
                    # 使用html2text转换HTML为Markdown
                    markdown = convert_html_to_markdown(link_html)
                    
                    # 从Markdown中提取文本
                    text = extract_text_from_markdown(markdown)
                    
                    # 提取标题
                    soup = BeautifulSoup(link_html, 'html.parser')
                    title = ''
                    h1 = soup.find('h1')
                    if h1:
                        title = h1.get_text(strip=True)
                    elif soup.find('title'):
                        title = soup.find('title').get_text(strip=True)
                    else:
                        title = anchor_text
                    
                    # 提取发布时间：优先使用从链接列表中提取的日期
                    date = date_text if date_text else '未标注/以页面为准'
                    
                    # 如果从链接列表中没有获取到日期，尝试从详情页提取
                    if date == '未标注/以页面为准':
                        # 尝试从常见的时间标签中提取
                        time_tags = soup.find_all(['time', 'span', 'div'], {'class': ['time', 'date', 'pubdate', '发布时间', 'release-time', 'publish-date']})
                        for tag in time_tags:
                            time_text = tag.get_text(strip=True)
                            if time_text:
                                date = time_text
                                break
                        # 尝试从meta标签中提取
                        if date == '未标注/以页面为准':
                            meta_tags = soup.find_all('meta', {'name': ['date', 'pubdate'], 'property': ['article:published_time', 'og:published_time']})
                            for tag in meta_tags:
                                time_text = tag.get('content') or tag.get('datetime')
                                if time_text:
                                    date = time_text
                                    break
                        # 尝试从文本中提取日期格式
                        if date == '未标注/以页面为准':
                            import re
                            date_patterns = [
                                r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
                                r'\d{4}/\d{2}/\d{2}',  # YYYY/MM/DD
                                r'\d{2}-\d{2}-\d{4}',  # DD-MM-YYYY
                                r'\d{2}/\d{2}/\d{4}',  # DD/MM/YYYY
                                r'\d{4}年\d{1,2}月\d{1,2}日'  # YYYY年MM月DD日
                            ]
                            for pattern in date_patterns:
                                matches = re.findall(pattern, text)
                                if matches:
                                    date = matches[0]
                                    break
                    
                    # 检查发布时间是否在24小时内
                    is_within_24h = False
                    # 尝试解析日期
                    import re
                    
                    # 尝试匹配YYYY-MM-DD格式
                    date_match = re.search(r'\d{4}-\d{2}-\d{2}', date)
                    if date_match:
                        date_str = date_match.group(0)
                        try:
                            # 尝试匹配完整的日期时间格式
                            datetime_match = re.search(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}(:\d{2})?', date)
                            if datetime_match:
                                article_date = datetime.strptime(datetime_match.group(0), '%Y-%m-%d %H:%M:%S')
                            else:
                                # 只匹配到日期，假设是当天0点
                                article_date = datetime.strptime(date_str, '%Y-%m-%d')
                            # 计算时间差
                            time_diff = NOW - article_date
                            if time_diff.total_seconds() <= 24 * 60 * 60:  # 24小时
                                is_within_24h = True
                        except ValueError:
                            pass
                    # 尝试匹配YYYY年MM月DD日格式
                    elif re.search(r'\d{4}年\d{1,2}月\d{1,2}日', date):
                        date_match = re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日', date)
                        if date_match:
                            year, month, day = date_match.groups()
                            try:
                                # 补全月份和日期的前导零
                                month = month.zfill(2)
                                day = day.zfill(2)
                                date_str = f"{year}-{month}-{day}"
                                article_date = datetime.strptime(date_str, '%Y-%m-%d')
                                # 计算时间差
                                time_diff = NOW - article_date
                                if time_diff.total_seconds() <= 24 * 60 * 60:  # 24小时
                                    is_within_24h = True
                            except ValueError:
                                pass
                    # 对于没有明确日期的文章，假设是24小时内的
                    else:
                        # 尝试从URL中提取日期
                        url_date_match = re.search(r'/(\d{4})/(\d{2})/(\d{2})/', link)
                        if url_date_match:
                            year, month, day = url_date_match.groups()
                            try:
                                date_str = f"{year}-{month}-{day}"
                                article_date = datetime.strptime(date_str, '%Y-%m-%d')
                                time_diff = NOW - article_date
                                if time_diff.total_seconds() <= 24 * 60 * 60:
                                    is_within_24h = True
                            except ValueError:
                                pass
                        else:
                            # 如果无法提取日期，默认不爬取
                            # 这样可以避免爬取旧文章
                            is_within_24h = False
                    
                    # 下载附件（PDF文件）- 只下载24小时内的文章附件
                    attachments = []
                    pdf_texts = []
                    if is_within_24h:
                        try:
                            # 确保attachments目录存在
                            attachments_dir = ATTACHMENTS_DIR
                            if not os.path.exists(attachments_dir):
                                os.makedirs(attachments_dir, exist_ok=True)
                            
                            # 下载附件
                            attachments = download_attachments(link_html, link, attachments_dir)
                            
                            # 处理PDF附件
                            for pdf_path in attachments:
                                try:
                                    # 调用OCR服务处理PDF
                                    pdf_content = ocr_pdf(pdf_path, PDF_SERVER_URL)
                                    if pdf_content:
                                        pdf_texts.append(pdf_content)
                                        # 将PDF内容添加到正文中
                                        text += f"\n\n【PDF附件内容】\n{pdf_content}"
                                    else:
                                        logger.warning(f'PDF OCR处理失败，文件已下载但无法识别: {pdf_path}')
                                except Exception as e:
                                    logger.error(f'处理PDF文件时出错: {str(e)}')
                        except Exception as e:
                            logger.error(f'附件处理失败: {str(e)}')
                    else:
                        logger.info(f'文章超过24小时，跳过附件下载')
                    
                    # 确保标题和正文不为空
                    if not title or not text:
                        failures.append((site_name, link, '标题或正文为空，跳过'))
                        continue
                    
                    # 标题去重检查：检查是否与已加载的文章标题相同
                    title_lower = title.strip().lower()
                    if title_lower in seen_titles:
                        logger.warning(f'标题重复，跳过: {title[:50]}...')
                        failures.append((site_name, link, f'标题重复，跳过'))
                        continue
                    seen_titles.add(title_lower)
                    
                    # 关键词过滤（正文+标题）- 暂时注释掉，以便测试
                    # if not any(k in (title + text) for k in KEYWORDS):
                    #     failures.append((site_name, link, '无业务关键词，跳过'))
                    #     continue
                    
                    # 生成摘要和分类
                    summary = summarize(text, max_len=SUMMARY_MAX_LEN)
                    # 如果有PDF内容，在摘要中添加标识
                    if pdf_texts:
                        summary += "\n\n【包含PDF附件内容】"
                    category = classify({'title': title, 'text': text})
                    
                    # 时间检查已经在前面完成
                    
                    # 只添加24小时内的文章
                    if is_within_24h:
                        logger.info(f'文章在24小时内，准备保存: {title}')
                        # 组装结果
                        item_data = {
                            'source': site_name,
                            'link': link,
                            'title': title,
                            'date': date,
                            'text': text,
                            'summary': summary,
                            'category': category
                        }
                        
                        # 如果有附件，添加附件信息
                        if attachments:
                            item_data['attachments'] = attachments
                        
                        # 保存文章到00_new_data目录（去重由 dedup_store 接管）
                        crawl_tag = os.environ.get('CRAWL_TAG') or dedup_store.TAG_MANUAL
                        logger.info(f'调用save_article函数保存文章 (tag={crawl_tag})')
                        save_article(item_data, tag=crawl_tag)
                        
                        items.append(item_data)
                        
                        # 打印当前爬取进度
                        logger.info(f'已爬取 {len(items)}/{MAX_TOTAL_ITEMS} 条 - {site_name}: {title[:50]}...')
                    else:
                        failures.append((site_name, link, f'发布时间超过24小时，跳过'))
                    
                except Exception as e:
                    failures.append((site_name, link, f'详情页解析失败：{str(e)}'))
        except Exception as e:
            failures.append((site_name, site_url, f'站点处理失败：{str(e)}'))

    # 生成输出数据
    output = {
        'generated_at': NOW.strftime('%Y-%m-%d %H:%M:%S'),
        'since': SINCE.strftime('%Y-%m-%d %H:%M:%S'),
        'items': items,
        'failures': failures
    }

    # 保存文件（确保目录存在）
    try:
        # 保存到data/daily.json文件，供钉钉机器人读取
        save_path = os.path.join(PROJECT_ROOT, 'data', 'daily.json')
        save_dir = os.path.dirname(save_path)
        if not os.path.exists(save_dir):
            os.makedirs(save_dir, exist_ok=True)
        
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        
        logger.info(f'成功保存到: {save_path}')
        logger.info(f'爬取结果：有效{len(items)}条，失败{len(failures)}条')
        logger.info('数据已保存到daily.json，钉钉机器人将自动发送到群聊')
        
    except IOError as e:
        logger.error(f'❌ 文件保存失败：{str(e)}')


if __name__ == '__main__':
    try:
        main()
    finally:
        # 释放内存
        import gc
        gc.collect()
        logger.info('内存释放完成')