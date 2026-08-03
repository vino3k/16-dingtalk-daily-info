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
from werkzeug.middleware.proxy_fix import ProxyFix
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

# 支持 nginx 反向代理（自动识别 X-Forwarded-* 头）
# x_for=1: 处理 X-Forwarded-For
# x_proto=1: 处理 X-Forwarded-Proto
# x_host=1: 处理 X-Forwarded-Host
# x_prefix=1: 处理 X-Forwarded-Prefix（关键：让 url_for 加上前缀）
app.wsgi_app = ProxyFix(
    app.wsgi_app,
    x_for=1,
    x_proto=1,
    x_host=1,
    x_prefix=1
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
