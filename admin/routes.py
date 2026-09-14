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


# ===== 定时执行时间 =====

@bp.route('/api/schedule', methods=['GET'])
def get_schedule():
    """获取定时执行配置"""
    try:
        schedule = config_editor.get_schedule()
        return jsonify({'success': True, 'data': schedule})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/schedule', methods=['POST'])
def set_schedule():
    """设置定时执行时间"""
    try:
        data = request.get_json()
        hour = data.get('hour')
        minute = data.get('minute')
        if not isinstance(hour, int):
            return jsonify({'success': False, 'error': 'hour 必须是整数'}), 400
        if not isinstance(minute, int):
            return jsonify({'success': False, 'error': 'minute 必须是整数'}), 400
        backup = config_editor.set_schedule(hour, minute)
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
    """获取最近爬取结果（v1.4.5：改读 dedup.db；支持 ?tag= & ?site= 筛选）"""
    try:
        limit = request.args.get('limit', 50, type=int)
        tag = request.args.get('tag', '').strip() or None
        site = request.args.get('site', '').strip() or None
        articles = status_monitor.list_recent_articles(limit=limit, tag=tag, site=site)
        counts = status_monitor.get_article_count_by_tag()
        return jsonify({
            'success': True,
            'data': articles,
            'counts': counts,
            'filter': {'tag': tag, 'site': site, 'limit': limit},
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
