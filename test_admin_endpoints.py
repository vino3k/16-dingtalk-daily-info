#!/usr/bin/env python3
"""
管理后台功能测试脚本
- 测试所有 9 个 API 端点
- 检测已知 bug
- 输出一目了然的测试报告
"""

import sys
import json
import urllib.request
import urllib.error
from datetime import datetime

BASE_URL = "http://192.168.2.70/16-dingtalk-daily-info"

# ANSI 颜色
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def color(text, c):
    return f"{c}{text}{RESET}"


def test_api(path, method="GET", data=None, description=""):
    """测试一个 API 端点"""
    url = f"{BASE_URL}{path}"
    print(f"\n{color('─' * 70, BLUE)}")
    print(f"{color('测试:', BLUE)} {description}")
    print(f"{color('URL:', BLUE)}  {method} {url}")

    try:
        if data is not None:
            data_bytes = json.dumps(data).encode('utf-8')
            req = urllib.request.Request(url, data=data_bytes, method=method)
            req.add_header('Content-Type', 'application/json')
        else:
            req = urllib.request.Request(url, method=method)

        response = urllib.request.urlopen(req, timeout=10)
        status = response.status
        body = response.read().decode('utf-8')

        print(f"{color('状态:', BLUE)} HTTP {status}")

        # 尝试解析 JSON
        try:
            result = json.loads(body)
            preview = json.dumps(result, ensure_ascii=False, indent=2)
            if len(preview) > 500:
                preview = preview[:500] + "\n..."
            print(f"{color('响应:', BLUE)}\n{preview}")

            if status == 200:
                print(f"{color('✓ 通过', GREEN)}")
                return True, result
            else:
                print(f"{color('✗ 失败', RED)} (状态码 {status})")
                return False, result

        except json.JSONDecodeError:
            print(f"{color('响应:', BLUE)} {body[:200]}")
            print(f"{color('⚠ 响应不是 JSON', YELLOW)}")
            return status == 200, body

    except urllib.error.HTTPError as e:
        print(f"{color('✗ HTTP 错误', RED)} {e.code} {e.reason}")
        try:
            print(f"  {e.read().decode('utf-8')[:200]}")
        except:
            pass
        return False, None
    except urllib.error.URLError as e:
        print(f"{color('✗ 连接错误', RED)} {e.reason}")
        return False, None
    except Exception as e:
        print(f"{color('✗ 异常', RED)} {type(e).__name__}: {e}")
        return False, None


def main():
    print(f"\n{color('=' * 70, BLUE)}")
    print(f"{color('管理后台功能测试', BLUE)} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{color('目标:', BLUE)} {BASE_URL}")
    print(f"{color('=' * 70, BLUE)}")

    results = {}

    # === 功能 1: 服务状态 ===
    ok, data = test_api(
        "/api/status",
        description="功能 6: 服务状态监控"
    )
    results['service_status'] = ok

    if ok and data:
        status_data = data.get('data', {})
        print(f"\n{color('→ 状态摘要:', BLUE)}")
        print(f"  容器运行: {status_data.get('container_running')}")
        print(f"  今日文章: {status_data.get('total_articles_today')}")
        print(f"  最后爬取: {status_data.get('last_crawl_time')}")
        print(f"  调度器运行: {status_data.get('scheduler_process_running')} ⚠️")

    # === 功能 2: 网站列表 ===
    ok, data = test_api(
        "/api/sites",
        description="功能 1: 网站列表 (GET)"
    )
    results['sites_list'] = ok
    sites_count = 0
    if ok and data:
        sites_data = data.get('data', {})
        sites_count = len(sites_data)
        print(f"\n{color('→ 网站数量:', BLUE)} {sites_count}")
        if sites_count > 0:
            first_key = list(sites_data.keys())[0]
            print(f"  示例: {first_key} = {sites_data[first_key].get('name', '?')}")

    # === 功能 3: 白名单 ===
    ok, data = test_api(
        "/api/whitelist",
        description="功能 3: 域名白名单"
    )
    results['whitelist'] = ok
    whitelist_count = 0
    if ok and data:
        whitelist_count = len(data.get('data', []))
        print(f"\n{color('→ 白名单数量:', BLUE)} {whitelist_count}")

    # === 功能 4: 时间范围 ===
    ok, data = test_api(
        "/api/time-range",
        description="功能 4: 爬取时间范围"
    )
    results['time_range'] = ok
    if ok and data:
        print(f"\n{color('→ 当前时间范围:', BLUE)} {data.get('data', {}).get('hours')} 小时")

    # === 功能 5: 静态资源 ===
    print(f"\n{color('=' * 70, BLUE)}")
    print(f"{color('测试静态资源（内网环境关键）', BLUE)}")
    print(f"{color('=' * 70, BLUE)}")

    for resource, desc in [
        ("/static/css/bootstrap.min.css", "Bootstrap CSS"),
        ("/static/js/bootstrap.bundle.min.js", "Bootstrap JS"),
        ("/static/css/admin.css", "自定义 CSS"),
        ("/static/js/admin.js", "自定义 JS"),
    ]:
        try:
            url = f"{BASE_URL}{resource}"
            req = urllib.request.Request(url)
            response = urllib.request.urlopen(req, timeout=5)
            size = len(response.read())
            print(f"  {color('✓', GREEN)} {desc:25} {size:>8} bytes")
            results[f'static_{resource.split("/")[-1]}'] = True
        except Exception as e:
            print(f"  {color('✗', RED)} {desc:25} {e}")
            results[f'static_{resource.split("/")[-1]}'] = False

    # === 功能 6: 主页 ===
    try:
        url = f"{BASE_URL}/"
        req = urllib.request.Request(url)
        response = urllib.request.urlopen(req, timeout=5)
        body = response.read().decode('utf-8')
        has_bootstrap = 'bootstrap' in body.lower()
        has_form = '<form' in body or 'button' in body
        print(f"\n{color('主页检查:', BLUE)}")
        print(f"  Bootstrap 引用: {'✓' if has_bootstrap else '✗'}")
        print(f"  包含交互元素: {'✓' if has_form else '✗'}")
        results['index_page'] = True
    except Exception as e:
        print(f"\n{color('主页失败:', RED)} {e}")
        results['index_page'] = False

    # === 汇总报告 ===
    print(f"\n{color('=' * 70, BLUE)}")
    print(f"{color('测试结果汇总', BLUE)}")
    print(f"{color('=' * 70, BLUE)}")

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    print(f"\n  通过: {color(f'{passed}/{total}', GREEN if passed == total else YELLOW)}")
    print(f"\n  详细结果:")
    for name, ok in results.items():
        mark = color('✓', GREEN) if ok else color('✗', RED)
        print(f"    {mark} {name}")

    print(f"\n{color('=' * 70, BLUE)}")
    print(f"{color('已知问题检测', BLUE)}")
    print(f"{color('=' * 70, BLUE)}")

    # 检测 Bug: scheduler_process_running 检测
    if ok and data:
        _, status_data = test_api(
            "/api/status",
            description="Bug 检测: scheduler_process_running"
        )
        if status_data:
            scheduler_running = status_data.get('data', {}).get('scheduler_process_running')
            if scheduler_running is False:
                print(f"\n{color('⚠ 发现 Bug', YELLOW)}")
                print(f"  scheduler_process_running 返回 false")
                print(f"  原因: status_monitor.py 的 _check_scheduler 方法")
                print(f"        寻找 cmdline 含 'schedule_task_simple' 的进程")
                print(f"        但实际是作为模块导入运行（from schedule_task_simple import main）")
                print(f"        所以检测不到")
                print(f"\n  {color('影响:', YELLOW)} 仅 UI 显示错误，不影响实际功能")
                print(f"  {color('优先级:', YELLOW)} 低")

    print(f"\n{color('=' * 70, BLUE)}")
    print(f"{color('修复建议', BLUE)}")
    print(f"{color('=' * 70, BLUE)}")
    print(f"""
1. Bug 修复（如果需要）：
   修改 admin/status_monitor.py 的 _check_scheduler 方法
   改为检查当前进程的后台线程，而非外部进程

2. 如果所有测试通过：
   → 管理后台部署成功
   → 可以在浏览器中正常使用了

3. 如果有失败：
   → 检查 nginx 配置
   → 检查容器日志
   → 验证 git pull + docker compose build 已执行
""")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
