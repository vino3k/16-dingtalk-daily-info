import requests
import re
import time
import random
import json
import os
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime, timedelta
import warnings
import base64
from newspaper import Article
import spacy
import trafilatura

# 忽略无关警告
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings('ignore', module='requests')

# 导入统一配置模块
from config_loader import init_config, get_ocr_config, get_network_config, get_spider_config, get_headers, get_all_sites

# 初始化配置
init_config()

# ===================== 配置区 =====================
CONFIG = {
    "HEADERS": [
        {
            'User-Agent': 'Mozilla/5.0 (Windows NT10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'close',
            'Accept-Encoding': 'gzip, deflate',
            'Cache-Control': 'max-age=0'
        },
        {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'close',
            'Accept-Encoding': 'gzip, deflate',
            'Cache-Control': 'max-age=0'
        },
        {
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'close',
            'Accept-Encoding': 'gzip, deflate',
            'Cache-Control': 'max-age=0'
        }
    ],
    "PROXIES": [
        # 这里可以添加代理IP，格式: {"http": "http://ip:port", "https": "https://ip:port"}
        # 例如: {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
    ],
    "USE_PROXY": False,
    "SITES": [
 ('CNIPA-政策解读', 'https://www.cnipa.gov.cn/col/col66/index.html'),
 ('CNIPA-政策文件公告', 'https://www.cnipa.gov.cn/col/col74/index.html'),
 ('CNIPA-政策文件通知', 'https://www.cnipa.gov.cn/col/col75/index.html'),
 ('CNIPA-局要闻', 'https://www.cnipa.gov.cn/col/col53/index.html'),
 ('WIPO', 'https://www.wipo.int/portal/zh/index.html'),
 ('最高法知产庭', 'https://ipc.court.gov.cn/'),
 ('中国知识产权新闻', 'http://www.iprchn.com/'),
 ('上海知识产权法院', 'https://www.shzcfy.gov.cn/'),
 ('版权中心', 'https://www.ccopyright.com.cn/'),
 ('知产力', 'https://www.zhichanli.com/'),
 ('上海市政府', 'https://www.shanghai.gov.cn/'),
 ('国家市场监管总局', 'https://www.samr.gov.cn/'),
 ('中国专利信息中心', 'https://www.cnpat.com.cn/'),
 ('中国商标网', 'https://sbj.cnipa.gov.cn/sbj/'),
 ('美国专利商标局', 'https://www.uspto.gov/'),
 ('中国知识产权局商标局', 'https://sbj.cnipa.gov.cn/'),
 ('中国知识产权研究会', 'http://www.cnips.org/'),
 ],
    "CATEGORIES": {
        "政策法规": ['审查标准', '审查指南', '官费', '收费', '流程', '时限', '系统变更', '司法解释', '监管', '处罚', '资质'],
        "国际动态": ['PCT', '马德里', '跨境', '国际', '美国', '欧洲', 'WIPO'],
        "商业秘密": ['商业秘密', '技术秘密', '保密协议', '竞业限制', '不正当竞争'],
        "专利保护": ['专利', '专利申请', '专利转化', '专利布局', '专利无效', '专利诉讼'],
        "商标保护": ['商标', '商标注册', '商标异议', '商标无效', '商标诉讼', '商标许可'],
        "版权保护": ['版权', '著作权', '软件著作权', '作品登记', '版权诉讼'],
        "知识产权运营": ['知识产权运营', '知识产权交易', '知识产权评估', '知识产权融资', '知识产权质押', '知识产权保险'],
        "AI与知识产权": ['AI', '人工智能', '大数据', '区块链', '互联网']
    },
    "KEYWORDS": [
        '知识产权', '专利', '商标', '版权', '著作权', '侵权', '无效', '撤三', '审查', '指南',
        '官费', '费', '流程', '时限', '系统', '监管', '处罚', '资质', '案例', '裁判',
        '司法解释', '管辖', '补贴', '资助', '高新', '专精特新', 'IPO', 'PCT', '马德里',
        '知识产权保护', '知识产权诉讼', '知识产权战略', '知识产权管理', '知识产权运营',
        '知识产权交易', '知识产权评估', '知识产权融资', '知识产权质押', '知识产权保险',
        '知识产权培训', '知识产权服务', '知识产权代理', '知识产权咨询', '知识产权分析',
        '专利申请', '专利转化', '专利布局', '专利无效', '专利诉讼',
        '商标注册', '商标异议', '商标无效', '商标诉讼', '商标许可',
        '版权登记', '版权保护', '软件著作权', '作品登记', '版权诉讼',
        '商业秘密', '技术秘密', '保密协议', '竞业限制', '不正当竞争',
        '知识产权法规', '知识产权政策', '知识产权执法', '知识产权案例', '知识产权国际',
        'AI知识产权', '大数据知识产权', '区块链知识产权', '互联网知识产权', '新能源知识产权'
    ],
 "TIME_RANGE_HOURS": 24,  # 爬取近24小时的内容
    "DATE_PATTERNS": [
        re.compile(r'(20\d{2})[\.-/](\d{1,2})[\.-/](\d{1,2})'),
        re.compile(r'(20\d{2})年(\d{1,2})月(\d{1,2})日'),
        re.compile(r'(20\d{2})-(\d{2})-(\d{2})'),
    ],
    "BLOCK_PATH": ['index', 'col/', '专题', '导航', '首页', '资源', 'about', 'reference', 'login', 'signup', 'register', 'search', 'tag', 'category', 'video', 'download', '#'],
    "KEYWORDS": [
        '知识产权', '专利', '商标', '版权', '著作权', '侵权', '无效', '撤三', '审查', '指南',
        '官费', '费', '流程', '时限', '系统', '监管', '处罚', '资质', '案例', '裁判',
        '司法解释', '管辖', '补贴', '资助', '高新', '专精特新', 'IPO', 'PCT', '马德里',
        '知识产权保护', '知识产权诉讼', '知识产权战略', '知识产权管理', '知识产权运营',
        '知识产权交易', '知识产权评估', '知识产权融资', '知识产权质押', '知识产权保险',
        '知识产权培训', '知识产权服务', '知识产权代理', '知识产权咨询', '知识产权分析',
        '专利申请', '专利转化', '专利布局', '专利无效', '专利诉讼',
        '商标注册', '商标异议', '商标无效', '商标诉讼', '商标许可',
        '版权登记', '版权保护', '软件著作权', '作品登记', '版权诉讼',
        '商业秘密', '技术秘密', '保密协议', '竞业限制', '不正当竞争',
        '知识产权法规', '知识产权政策', '知识产权执法', '知识产权案例', '知识产权国际',
        'AI知识产权', '大数据知识产权', '区块链知识产权', '互联网知识产权', '新能源知识产权'
    ],
    "ALLOWED_DOMAINS": {
 'www.cnipa.gov.cn', 'sbj.cnipa.gov.cn', 'www.ccopyright.com.cn',
 'ipc.court.gov.cn', 'www.wipo.int', 'www.upov.int', 'www.zhichanli.com',
 'www.iprdaily.cn', 'www.iprchn.com', 'www.shanghai.gov.cn',
 'www.samr.gov.cn', 'www.cnpat.com.cn', 'www.uspto.gov',
 'www.shzcfy.gov.cn', 'cnips.org'
 },
    "MAX_LINKS_PER_SITE": 5,
    "MAX_TOTAL_ITEMS": 50,
    "SLEEP_BETWEEN_SITES": (10, 15),
    "SLEEP_BETWEEN_LINKS": (8, 12),
    "RETRY_TIMES": 2,
    "SUMMARY_MAX_LEN": 220,
    "SAVE_PATH": '/home/vino/.openclaw/workspace-work/feixia04/dingtalk-bot/daily.json'
}

# 初始化全局变量
HEADERS_LIST = CONFIG["HEADERS"]
PROXIES = CONFIG["PROXIES"]
USE_PROXY = CONFIG["USE_PROXY"]
SITES = CONFIG["SITES"]
NOW = datetime.now()
SINCE = NOW - timedelta(hours=CONFIG["TIME_RANGE_HOURS"])
DATE_PATTERNS = CONFIG["DATE_PATTERNS"]
BLOCK_PATH = CONFIG["BLOCK_PATH"]
KEYWORDS = CONFIG["KEYWORDS"]
ALLOWED_DOMAINS = CONFIG["ALLOWED_DOMAINS"]

# ===================== 核心函数 =====================
def fetch(url):
    """网络请求，带重试机制"""
    for attempt in range(CONFIG["RETRY_TIMES"]):
        try:
            # 随机选择请求头
            headers = random.choice(HEADERS_LIST)
            
            # 随机选择代理（如果启用）
            proxies = None
            if USE_PROXY and PROXIES:
                proxies = random.choice(PROXIES)
                print(f'🔗 正在请求: {url[:100]}... (使用代理: {proxies.get("https", "无")[:50]})')
            else:
                print(f'🔗 正在请求: {url[:100]}...')
            
            r = requests.get(
                url,
                headers=headers,
                timeout=15,
                verify=False,
                allow_redirects=True,
                proxies=proxies
            )
            r.encoding = r.apparent_encoding or 'utf-8'
            print(f'✅ 请求成功，状态码: {r.status_code}')
            return r.status_code, r.text
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            error_msg = f"请求超时/连接错误：{str(e)}"
            if attempt < CONFIG["RETRY_TIMES"] - 1:
                print(f'❌ {error_msg}，{CONFIG["RETRY_TIMES"] - attempt - 1}次重试机会')
                # 增加重试间隔，避免被封
                time.sleep(random.uniform(5, 10))
                continue
            print(f'❌ {error_msg}，已达最大重试次数')
            return None, error_msg
        except KeyboardInterrupt:
            print('⚠️ 用户中断请求')
            raise
        except Exception as e:
            error_msg = f"未知错误（{type(e).__name__}）：{str(e)}"
            print(f'❌ {error_msg}')
            return None, error_msg




def extract_date_from_soup(html):
    """从页面元信息/时间标签中提取发布日期"""
    if not html:
        return None
    soup = BeautifulSoup(html, 'lxml')
    # meta时间
    meta_keys = [
        'article:published_time', 'article:modified_time', 'pubdate', 'publishdate',
        'publishDate', 'date', 'dc.date', 'dc.date.issued'
    ]
    for key in meta_keys:
        meta = soup.find('meta', attrs={'property': key}) or soup.find('meta', attrs={'name': key})
        if meta and meta.get('content'):
            dt = extract_date(meta.get('content'))
            if dt:
                return dt
    # time标签
    time_tag = soup.find('time')
    if time_tag:
        dt = extract_date(time_tag.get('datetime') or time_tag.get_text())
        if dt:
            return dt
    # 尝试从常见的日期容器中提取
    date_containers = soup.find_all(['span', 'div', 'p'], class_=re.compile(r'date|time|发布|更新', re.I))
    for container in date_containers:
        text = container.get_text(strip=True)
        dt = extract_date(text)
        if dt:
            return dt
    return None

def extract_date(text):
    """提取文本中的最新有效日期"""
    if not text:
        return None
    matched_dates = []
    for pat in DATE_PATTERNS:
        matches = pat.findall(text)
        for m in matches:
            try:
                y, mn, d = m
                date_obj = datetime(int(y), int(mn), int(d))
                matched_dates.append(date_obj)
            except (ValueError, TypeError):
                continue
    return max(matched_dates) if matched_dates else None


def is_valid_link(url, anchor_text):
    """校验链接是否有效"""
    if not url:
        return False
    
    # 过滤锚点链接
    if '#' in url:
        return False
    
    # 过滤javascript链接
    url_lower = url.lower()
    if url_lower.startswith('javascript:'):
        return False
    
    # 过滤mailto链接
    if url_lower.startswith('mailto:'):
        return False
    
    # 过滤无效路径（忽略大小写）
    anchor_lower = (anchor_text or '').lower()
    if any(x.lower() in url_lower for x in BLOCK_PATH):
        return False
    if any(x.lower() in anchor_lower for x in BLOCK_PATH):
        return False
    
    # 域名白名单校验（支持子域名）
    try:
        parsed = urlparse(url)
        if not parsed.netloc:
            return True  # 相对路径后续由urljoin处理
        host = parsed.netloc
        is_allowed = any(
            host == domain or host.endswith(f'.{domain}')
            for domain in ALLOWED_DOMAINS
        )
        return is_allowed
    except Exception:
        return False


def pick_links(html, base_url, max_links=20):
    """提取页面中的有效链接"""
    if not html:
        return []
    soup = BeautifulSoup(html, 'lxml')
    links = []
    for a in soup.select('body a'):
        txt = (a.get_text() or '').strip()
        href = (a.get('href') or '').strip()
        if not href or len(txt) < 8:
            continue
        
        # 拼接完整URL
        full_url = href if href.startswith(('http://', 'https://')) else urljoin(base_url, href)
        if not is_valid_link(full_url, txt):
            continue
        
        # 关键词筛选
        if not any(k in txt for k in KEYWORDS):
            continue
        
        links.append((full_url, txt))
        if len(links) >= max_links:
            break
    return links


def extract_text(html, url=None):
    """提取页面标题和正文"""
    if not html:
        return '', ''
    
    # 尝试使用 trafilatura 提取
    try:
        result = trafilatura.extract(html, include_links=False, favor_precision=True)
        if result:
            # 提取标题
            soup = BeautifulSoup(html, 'lxml')
            h1 = soup.find('h1')
            title = h1.get_text(strip=True) if h1 else ''
            if not title and soup.title:
                title = soup.title.get_text(strip=True)
            return title, result
    except Exception as e:
        print(f"Trafilatura 提取失败: {str(e)}")
    
    # 尝试使用 newspaper3k 提取
    try:
        article = Article(url or '')
        article.download(input_html=html)
        article.parse()
        if article.text:
            return article.title, article.text
    except Exception as e:
        print(f"Newspaper3k 提取失败: {str(e)}")
    
    # 兜底方案：使用 BeautifulSoup
    soup = BeautifulSoup(html, 'lxml')

    # 移除无关标签
    for tag in soup(['script', 'style', 'noscript', 'header', 'footer', 'nav', 'aside']):
        tag.decompose()

    # 标题优先：h1 > h2 > title
    h1 = soup.find('h1')
    h2 = soup.find('h2') if not h1 else None
    title = ''
    if h1:
        title = h1.get_text(strip=True)
    elif h2:
        title = h2.get_text(strip=True)
    elif soup.title:
        title = soup.title.get_text(strip=True)

    # 正文候选容器
    selectors = [
        'article', '.article', '.content', '#content', '.main', '#main', '.detail', '.txt', '.article-content',
        '.news', '.news-content', '.post', '.post-content', '.entry', '.entry-content',
        '.article-body', '.article-text', '.content-body', '.body-content'
    ]
    candidates = []
    for sel in selectors:
        node = soup.select_one(sel)
        if node:
            candidates.append(node)

    # 兜底：选择文本最多且链接占比较低的块
    if not candidates:
        for node in soup.find_all(['div', 'section', 'main', 'article']):
            t = ' '.join(node.stripped_strings)
            if len(t) < 200:
                continue
            link_text = ' '.join(a.get_text(strip=True) for a in node.find_all('a'))
            if len(link_text) / max(len(t), 1) > 0.3:
                continue
            candidates.append(node)

    main_node = candidates[0] if candidates else soup.body
    text = '\n'.join([s.strip() for s in main_node.stripped_strings]) if main_node else ''
    return title, text


def download_attachments(html, base_url, save_dir):
    """下载页面中的附件，特别是PDF文件"""
    if not html:
        return []
    
    # 确保保存目录存在
    if not os.path.exists(save_dir):
        os.makedirs(save_dir, exist_ok=True)
    
    soup = BeautifulSoup(html, 'lxml')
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
                print(f'📎 正在下载附件: {filename}')
                response = requests.get(full_url, headers=random.choice(HEADERS_LIST), timeout=30, verify=False)
                response.raise_for_status()
                
                # 保存文件
                with open(save_path, 'wb') as f:
                    f.write(response.content)
                
                print(f'✅ 附件下载成功: {save_path}')
                attachments.append(save_path)
                
                # 随机休眠，避免被封
                time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                print(f'❌ 附件下载失败: {str(e)}')
                continue
    
    return attachments


def ocr_pdf(pdf_path):
    """调用OCR服务将PDF转换为文本"""
    if not pdf_path or not os.path.exists(pdf_path):
        return None
    
    try:
        # 读取PDF文件并转换为Base64
        with open(pdf_path, 'rb') as f:
            pdf_content = f.read()
        
        # 转换为Base64
        base64_pdf = base64.b64encode(pdf_content).decode('utf-8')
        
        # 构建请求数据
        data = {
            "file": base64_pdf,
            "fileType": 0,  # 0表示PDF文件
            "useDocOrientationClassify": False,
            "useDocUnwarping": False,
            "useTextlineOrientation": False
        }
        
        # 从配置获取 OCR 服务地址和超时时间
        ocr_config = get_ocr_config()
        ocr_server_url = ocr_config.get('server_url', 'http://127.0.0.1:8000')
        ocr_path = ocr_config.get('ocr_path', '/ocr')
        timeout = ocr_config.get('timeout', 300)
        
        # 发送请求
        url = f"{ocr_server_url}{ocr_path}"
        response = requests.post(
            url, 
            json=data, 
            timeout=timeout,
            headers={"Content-Type": "application/json"}
        )
        
        response.raise_for_status()
        result = response.json()
        
        # 检查响应中的错误码
        if result.get('errorCode') == 0:
            # 从响应中提取文本
            ocr_results = result.get('result', {}).get('ocrResults', [])
            full_text = "\n".join([item.get('prunedResult', {}).get('text', '') for item in ocr_results])
            return full_text
        else:
            print(f"OCR识别失败: {result.get('errorMsg', '未知错误')}")
            return None
            
    except Exception as e:
        print(f"OCR处理失败: {str(e)}")
        return None


def summarize(text, max_len=300):
    """生成文本摘要"""
    if not text:
        return ''
    
    # 清理文本
    text = re.sub(r'\s+', ' ', text).strip()
    
    # 如果文本太短，直接返回
    if len(text) <= max_len:
        return text
    
    try:
        # 尝试使用 spaCy 进行摘要
        nlp = spacy.load("zh_core_web_sm")
        doc = nlp(text)
        
        # 提取句子
        sentences = [sent.text for sent in doc.sents]
        
        # 计算句子重要性（简单基于句子长度和位置）
        sentence_scores = []
        for i, sent in enumerate(sentences):
            # 位置权重：开头和结尾的句子更重要
            position_score = 1.0
            if i == 0 or i == len(sentences) - 1:
                position_score = 1.5
            # 长度权重：中等长度的句子更可能是关键句
            length_score = 1.0
            if 10 <= len(sent) <= 100:
                length_score = 1.3
            # 关键词权重
            keyword_score = 1.0
            keywords = CONFIG["KEYWORDS"]
            if any(keyword in sent for keyword in keywords):
                keyword_score = 1.5
            # 综合得分
            score = position_score * length_score * keyword_score
            sentence_scores.append((score, sent))
        
        # 选择得分最高的句子
        sentence_scores.sort(reverse=True, key=lambda x: x[0])
        top_sentences = [sent for _, sent in sentence_scores[:3]]
        
        # 组合摘要
        summary = ' '.join(top_sentences)
        
        # 确保摘要长度不超过限制
        if len(summary) > max_len:
            summary = summary[:max_len] + '...'
        
        return summary
    except Exception as e:
        print(f"SpaCy 摘要失败: {str(e)}")
        
        # 兜底方案：基于关键词和位置提取
        sentences = re.split(r'[。！？.!?]', text)
        key_sentences = []
        
        # 优先选择包含关键词的句子
        keywords = CONFIG["KEYWORDS"]
        for sentence in sentences:
            if any(keyword in sentence for keyword in keywords):
                key_sentences.append(sentence.strip())
        
        # 如果没有找到关键词句子，选择前几个句子
        if not key_sentences:
            key_sentences = sentences[:3]
        
        # 组合摘要
        summary = '。'.join(key_sentences[:3]) + '。'
        
        # 确保摘要长度不超过限制
        if len(summary) > max_len:
            summary = summary[:max_len] + '...'
        
        return summary


def classify(item):
    """内容分类"""
    full_text = (item['title'] + ' ' + item['text']).strip()
    
    # 首先尝试详细分类
    for category, keywords in CONFIG["CATEGORIES"].items():
        if any(k in full_text for k in keywords):
            return category
    
    # 然后使用原来的分类体系作为兜底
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


def main():
    """主函数"""
    items = []
    failures = []
    seen_links = set()

    for site_name, site_url in SITES:
        # 检查是否达到总爬取限制
        if len(items) >= CONFIG["MAX_TOTAL_ITEMS"]:
            print(f'✅ 已达到总爬取限制（{CONFIG["MAX_TOTAL_ITEMS"]}条），停止爬取')
            break
        
        # 站点间随机休眠
        time.sleep(random.uniform(*CONFIG["SLEEP_BETWEEN_SITES"]))
        
        try:
            # 请求站点首页
            status_code, html = fetch(site_url)
            if status_code != 200:
                failures.append((site_name, site_url, f'首页请求失败，状态码：{status_code}'))
                continue
            
            # 提取站点下的有效链接
            valid_links = pick_links(html, site_url, max_links=CONFIG["MAX_LINKS_PER_SITE"])
            for link, anchor_text in valid_links:
                # 检查是否达到总爬取限制
                if len(items) >= CONFIG["MAX_TOTAL_ITEMS"]:
                    print(f'✅ 已达到总爬取限制（{CONFIG["MAX_TOTAL_ITEMS"]}条），停止爬取')
                    break
                
                if link in seen_links:
                    failures.append((site_name, link, '重复链接，跳过'))
                    continue
                seen_links.add(link)
                
                # 链接间随机休眠
                time.sleep(random.uniform(*CONFIG["SLEEP_BETWEEN_LINKS"]))
                
                try:
                    # 请求链接详情页
                    link_code, link_html = fetch(link)
                    if link_code != 200:
                        failures.append((site_name, link, f'详情页请求失败，状态码：{link_code}'))
                        continue
                    
                    # 提取标题和正文
                    title, text = extract_text(link_html, link)
                    
                    # 下载附件并处理PDF
                    attachments = []
                    pdf_text = ''
                    
                    # 创建附件保存目录
                    attachment_dir = os.path.join(os.getcwd(), 'attachments')
                    if not os.path.exists(attachment_dir):
                        os.makedirs(attachment_dir, exist_ok=True)
                    
                    # 下载附件
                    attachments = download_attachments(link_html, link, attachment_dir)
                    
                    # 处理PDF附件
                    for pdf_path in attachments:
                        if pdf_path.endswith('.pdf'):
                            ocr_result = ocr_pdf(pdf_path)
                            if ocr_result:
                                pdf_text += f"\n\n【PDF附件内容】\n{ocr_result}"
                    
                    # 将PDF内容添加到正文中
                    if pdf_text:
                        text += pdf_text
                    
                    # 确保标题和正文不为空
                    if not title or not text:
                        failures.append((site_name, link, '标题或正文为空，跳过'))
                        continue
                    
                    # 关键词过滤（正文+标题）
                    if not any(k in (title + text) for k in KEYWORDS):
                        failures.append((site_name, link, '无业务关键词，跳过'))
                        continue
                    
                    # 提取日期并校验时效性
                    publish_date = extract_date_from_soup(link_html)
                    if not publish_date:
                        # 尝试从正文和标题中提取日期
                        publish_date = extract_date(text) or extract_date(title) or extract_date(link)
                    
                    # 时效性检查
                    if publish_date:
                        is_recent = publish_date >= SINCE
                        if not is_recent:
                            failures.append((site_name, link, f'日期过期（{publish_date.strftime("%Y-%m-%d")}），跳过'))
                            continue
                    
                    # 生成摘要和分类
                    summary = summarize(text, max_len=CONFIG["SUMMARY_MAX_LEN"])
                    category = classify({'title': title, 'text': text})
                    
                    # 组装结果
                    items.append({
                        'source': site_name,
                        'link': link,
                        'title': title,
                        'date': publish_date.strftime('%Y-%m-%d') if publish_date else '未标注/以页面为准',
                        'text': text,
                        'summary': summary,
                        'category': category
                    })
                    
                    # 打印当前爬取进度
                    print(f'📝 已爬取 {len(items)}/{CONFIG["MAX_TOTAL_ITEMS"]} 条 - {site_name}: {title[:50]}...')
                    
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
        # 使用当前目录作为保存路径，避免跨平台路径问题
        save_path = os.path.join(os.getcwd(), 'daily.json')
        save_dir = os.path.dirname(save_path)
        if not os.path.exists(save_dir):
            os.makedirs(save_dir, exist_ok=True)
        
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        
        print(f'✅ 成功保存到: {save_path}')
        print(f'📊 爬取结果：有效{len(items)}条，失败{len(failures)}条')
    except IOError as e:
        print(f'❌ 文件保存失败：{str(e)}')


if __name__ == '__main__':
    main()