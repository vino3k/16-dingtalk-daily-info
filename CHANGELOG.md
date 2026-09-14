# Changelog

所有项目变更都将在此文件中记录。

## [1.4.5] - 2026-09-14

### Bug 修复

- **管理后台自动爬取数据不显示问题**
  - 现状：调度器每 6 小时把 `00_new_data/` 里的 JSON 移到 `01_old_data/`，老 API `list_recent_articles()` 只扫 `00_new_data/`，所以**自动爬取的记录一旦过了 24h 窗口就从后台消失**，手动爬取的因为刚跑完还看得到。
  - 修复：`admin/status_monitor.py` 重写为**改读 `data/dedup.db`（v1.4.3 之后的权威）**，JSON 目录仅作兼容回退。
  - 涉及方法：`list_recent_articles()` / `_get_last_crawl_time()` / `_count_articles_today()` 全部切换到 `crawled_articles` 表。

### 新增功能

- **管理后台爬取结果支持来源筛选**
  - 前端：`<select id="resultTagFilter">` 下拉：全部 / ⏰调度器自动 / 🖱️手动触发 / 🔁失败重试
  - 后端：`GET /api/results?tag=nightly_crawl&limit=50`
  - 返回 `counts` 字段：`{all, nightly_crawl, manual_crawl, retry_crawl}`，前端展示统计
  - 卡片头部加 **来源徽章**（自动/手动/重试）+ **重复次数徽章**（crawl_count > 1 时显示 ×N）

- `/api/status` 响应新增字段：
  - `total_articles_all`：累计入库文章数
  - `dedup_db_size_kb`：dedup.db 文件大小

## [1.4.4] - 2026-08-15

### 新增功能

- README 增补「管理后台」章节
  - **启动方式**（三种）：Docker 部署 / 本地 `python admin/app.py` / PM2
  - 明确说明：后台与定时调度器**共享一个进程**（Flask 主进程 + 调度器后台线程），启动一次即获得两套能力
  - 新增 **REST API 端点表**（17 个端点），覆盖 `/api/sites`、`/api/crawl`、`/api/whitelist`、`/api/schedule` 等
  - 新增**环境变量表**（`ADMIN_ENABLED` / `ADMIN_HOST` / `ADMIN_PORT`）
  - 补充「访问入口」小节，标注 `ProxyFix` 已支持 nginx 反向代理

## [1.4.3] - 2026-08-07

### 不兼容变更

- **去重逻辑重构**：从"基于文件名 + 目录扫描"改为"SQLite 指纹表"
  - 新增 `data/dedup.db`（SQLite 3，单文件，零额外部署）
  - 唯一权威：判断一篇文章是否已爬过，**只看 dedup.db**，不再依赖 JSON 文件名 / 目录扫描
  - 历史文件**不迁移**：dedup.db 从本次运行起生效，`00_new_data/` 和 `01_old_data/` 中已有 JSON 仍保留作为内容快照

### 新增功能

- 新增 `dedup_store.py` 模块
  - `init_db()` / `is_known()` / `record_crawl()` / `load_seen()` / `stats()` 公开 API
  - `crawled_articles` 表：`(url, url_hash UNIQUE, title, title_hash, site, category, first_crawled, last_seen, crawl_count, tags, file_ref)`
  - 索引：`url_hash`（主键查重）、`title_hash`（标题级查重）、`first_crawled`（按时间清理）
  - `tags` 字段枚举：`nightly_crawl` / `manual_crawl` / `retry_crawl` / `dup_url` / `dup_title`
  - `crawl_count` 字段：记录这篇文章被爬到几次，便于查"哪些文章被反复抓到"

- 调度器与手动触发互斥
  - 新增 `data/.crawl_in_progress.lock` 文件锁 + `acquire_crawl_lock()` / `release_crawl_lock()`
  - 锁文件存在且未超过 30 秒 → 拒绝新触发（直接返回 False，不报错）
  - 锁文件超过 30 秒 → 视为上次崩溃残留，强制接管
  - 解决 2026-08-07 观察到的"启动后调度器立即跑一次 + 手动 POST /api/crawl 又跑一次"的重复执行问题

- `CRAWL_TAG` 环境变量贯穿
  - `schedule_task_simple.py` 调度器触发 → `CRAWL_TAG=nightly_crawl`
  - `admin/crawler_runner.py` 手动触发 → `CRAWL_TAG=manual_crawl`
  - `simple_scraper.save_article()` 读取后写入 `dedup.db.tags`，调用方也可显式传 tag 覆盖

### 功能优化

- `save_article()` 文件名加随机后缀，杜绝同批次内多篇文章覆盖
  - 旧：`article_YYYYMMDDHHMMSSmm.json`（毫秒被截断回秒级，撞车）
  - 新：`article_YYYYMMDDHHMMSSffffff_{hex4}.json`（20 位时间戳 + 4 位 hex 随机）
  - 配合"先写 .tmp 再 os.replace"原子重命名，进一步降低极端竞态覆盖概率
  - 文件名不再用于查重，纯作为内容快照

- `simple_scraper.main` 启动加载
  - 默认从 `dedup.db` 拉取 `url + title` 全量到内存 `set`，启动后只查内存
  - DB 加载失败时回退到旧版"目录扫描"逻辑，不阻塞主流程

- `run_subprocess()` 新增 `env_extra` 参数，把子进程环境变量注入逻辑统一收敛

### Bug 修复

- 修复 2026-08-07 观察到的"同批次内 7 篇文章共享同一文件名"导致的覆盖丢失
  - 现象：30 分钟内多篇文章在 `01_first_level/` 出现同字节大小重复
  - 根因：`save_article()` 用 `datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]` 截取 16 位 = 秒级，同一批次 7 篇文章文件名完全相同
  - 修复：文件名加毫秒完整位 + 4 位 hex 随机后缀 + DB 主键去重

- 修复"调度器与手动触发同时跑两轮完整流程"导致的 2 倍文章量
  - 根因：`schedule_task_simple.main()` "启动后立即执行一次完整任务" 和 `POST /api/crawl` 之间没有互斥
  - 修复：新增 `acquire_crawl_lock()` 包裹完整流程入口

## [1.4.2] - 2026-08-07

### 新增功能

- 新增 `start_local.ps1` 本地 Docker 一键启动脚本
  - 自动创建宿主机挂载目录（files 与 logs 下完整子目录）
  - 通过 NTFS 目录联接（`mklink /J`）创建 `code/16-dingtalk-daily-info` → 项目根的 Junction，兼容 `docker-compose.yml` 中 `build: ./code/16-dingtalk-daily-info` 的旧路径约定，无需修改 compose
  - 自动创建/复用外部网络 `biz-net`
  - `docker compose down --remove-orphans` 清理旧容器后 `--no-cache` 强制重建，保证使用当前工作区最新代码
  - 启动后自动打印容器状态与最近 80 行日志

### 安全改进

- 启动脚本仅依赖环境内已存在的 `.env`、不引入任何新的硬编码凭据/服务器地址
- 遵循 `code/` 已在 `.gitignore` 中的约束，目录联接仅作本地开发用，不进入版本控制

## [1.4.1] - 2026-08-07

### Bug 修复

- 修复爬取同一天重复文章的根本原因（共 6 个问题点）
  - **问题 1（P0）**：`simple_scraper.py` 中二次保存 Bug — 前 3 篇文章在循环内（第 896 行）和循环外（第 934-939 行）被重复保存两次，已删除冗余保存代码
  - **问题 2（P0）**：`seen_links` 去重集合为局部变量仅存活于单次运行 — 新增 `load_existing_articles()` 函数，在爬取前加载 `00_new_data/` 和 `01_old_data/` 中已有文章的 URL 和标题到去重集合
  - **问题 3（P0）**：`save_article()` 保存前没有任何去重检查 — 新增 URL 级别的去重检查，在保存前遍历 `00_new_data/` 目录验证是否已有相同 URL 的文章
  - **问题 4（P0）**：标题去重缺失 — 在爬取循环中添加标题（小写）去重检查，防止不同 URL 但标题相同的文章被重复抓取
  - **问题 5（P0）**：调度器一天内多次触发爬取 — 新增 `data/.crawl_status.json` 爬取状态文件，`is_crawl_done_today()` 和 `mark_crawl_done()` 确保每天只成功执行一次爬取
  - **问题 6（P2）**：文件名时间戳精度问题 — 文件名从秒级精度（`YYYYMMDDHHMMSS`）改为毫秒级精度（`YYYYMMDDHHMMSSmm`），避免同一秒内多篇文章文件名冲突

### 功能优化

- 新增 `load_existing_articles()` 函数，加载已有文章记录到去重集合，支持 `00_new_data/` 和 `01_old_data/` 两级目录
- 新增 `is_crawl_done_today()` / `mark_crawl_done()` 每天爬取状态管理函数，支持爬取状态持久化
- 调度器启动时自动检查爬取状态，已完成的当天不再重复执行

### 新增功能

- Web 后台支持配置每天定时爬取时间
  - 后端：新增 `/api/schedule` GET/POST 接口，操作 `config.json` 的 `schedule.execution_hour` 和 `schedule.execution_minute`
  - 前端：在"⏰ 爬取时间范围"页面追加"⏰ 每天定时执行时间"区块，含两个数字输入框（0-23 小时 / 0-59 分钟）和"保存定时时间"按钮
  - 调度器线程每 10 分钟检查一次 config.json，修改后最多 10 分钟内生效
  - 修改成功后 Toast 提示"已设置每天 HH:MM 自动爬取"
  - 输入校验：小时 0-23、分钟 0-59，超出范围 Toast 警告
  - 默认 10:00（与 config.json 当前值一致）

## [1.3.1] - 2026-08-03

### Bug 修复

- 修复管理后台头部"管理后台"文字不可见的问题
  - 根因：`base-layout.css` 的 `.menu` 是 `position: fixed` 占满左侧 250px，header 横跨全屏导致标题被侧边栏覆盖
  - 修复：admin.css 的 `.header` 添加 `margin-left: var(--sidebar-width); height: 60px;`，让 header 从侧边栏右侧开始
  - 小屏响应式：`@media (max-width: 767px)` 清零 `margin-left`

- 修复页面加载时两个模态框默认显示、铺满全屏遮挡内容的问题
  - 根因：`components.css` 有 `.modal:not(.hidden) { display: block; }`，特异性 (0,1,1) 高于 `.modal { display: none }` (0,1,0)
  - 修复：使用 `.modal.modal { display: none }` 提升特异性到 (0,2,0)，压过 `:not(.hidden)` 伪类规则
  - admin.js 的 `closeModal()` 同时移除 `.show` 和添加 `.hidden`，`openModal()` 添加 `.show` 同时移除 `.hidden`

## [1.3.0] - 2026-08-03

### 功能优化

- 企业级前端重构：彻底重写 [admin/templates/index.html](file:///e:/00.AIGC/16-dingtalk-daily-info/admin/templates/index.html)、[admin/static/css/admin.css](file:///e:/00.AIGC/16-dingtalk-daily-info/admin/static/css/admin.css)、[admin/static/js/admin.js](file:///e:/00.AIGC/16-dingtalk-daily-info/admin/static/js/admin.js)
  - 布局改为企业级侧边栏 + 内容区（基于 95-unification-css 的 `.menu` + `.content` 结构）
  - 完全替换 Bootstrap UI 控件（标签页/模态框/列表组/警告框）为企业级组件，全部颜色和间距引用 design-tokens.css 的 CSS 变量
  - 移除 Bootstrap CSS 和 JS 依赖（体积从 ~230KB 降到 ~10KB）
  - HTML 转义所有用户输入（XSS 防护）
  - 引入 Toast 提示组件替代浏览器 alert
  - 状态徽章、级别徽章、卡片列表、空状态、加载占位全部自定义

## [1.2.2] - 2026-08-03

### 功能优化

- 引入统一设计系统样式 `E:\00.AIGC\95-unification-css`
  - 复制以下文件到 `admin/static/css/`：
    - `design-tokens.css` - 设计令牌（CSS 变量）
    - `base-layout.css` - 基础布局
    - `components.css` - 组件库
    - `responsive.css` - 响应式
  - `index.html` 按统一规范顺序注入 CSS：design-tokens → base-layout → components → responsive → admin.css → bootstrap.min.css
  - `admin.css` 改造为引用 design-tokens 的 CSS 变量（`--color-primary` 等），去除硬编码颜色和字体
  - 顶部导航条应用设计系统的深色主色 `var(--color-dark)`

## [1.2.1] - 2026-08-03

### Bug 修复

- 修复管理后台通过 nginx 反向代理访问时样式错乱的问题
  - v1.2.1 第一次尝试：用 `<base href="...">` + 相对路径，但 `<base>` 的路径解析在带/不带末尾斜杠时行为不一致，且依赖浏览器对相对 URL 的处理，跨浏览器/不同 nginx 配置下行为不可控
  - 第二次尝试：去掉 base 末尾斜杠，但仍依赖 HTML 相对路径解析规则
  - 最终方案：彻底放弃 `<base>` 标签，改用 JS 在 `<head>` 中根据 `window.location.pathname` 推断路径前缀，然后 `document.createElement('link>/<script>')` 动态注入 CSS/JS，使用**绝对路径**（如 `/16-dingtalk-daily-info/static/css/bootstrap.min.css`），完全不依赖 HTML 相对路径解析规范，跨浏览器行为一致

## [1.2.0] - 2026-08-03

### 新增功能

- 网站管理后台（Web UI）
  - 端口 8080，提供 9 个核心功能：
    1. 网站配置增删改查（CRUD）
    2. URL 可访问性 + 链接数测试
    3. 域名白名单管理
    4. 爬取时间范围配置
    5. 配置保存（带备份和回滚）
    6. 服务状态监控
    7. 立即执行爬取
    8. 爬取任务状态查询
    9. 爬取结果展示
  - 使用 Flask 3.x + Bootstrap 5，单页应用（SPA）
  - 配置修改支持备份和回滚机制
  - 同一进程中集成调度器，无需额外进程

### 新增模块

- admin/app.py - Flask 主入口
- admin/config_editor.py - 配置读写封装（带备份回滚）
- admin/site_tester.py - URL 可访问性测试器
- admin/crawler_runner.py - 爬虫进程管理
- admin/status_monitor.py - 服务状态监控
- admin/routes.py - API 路由定义
- admin/templates/index.html - 单页应用入口
- admin/static/css/admin.css - 自定义样式
- admin/static/js/admin.js - 前端交互逻辑
- tests/test_admin.py - 后端单元测试（11 个用例）

### 配置变更

- config.json 新增 admin 配置节（enabled/host/port/debug）
- config.example.json 同步添加 admin 配置节
- config.readme.md 新增 13. admin 配置章节
- .env.example 新增 ADMIN_ENABLED/ADMIN_HOST/ADMIN_PORT 环境变量
- requirements.txt 新增 Flask==3.0.0

### Docker 变更

- Dockerfile 启动命令从 `python schedule_task_simple.py` 修改为 `python admin/app.py`
- docker-compose.yml 新增 8080 端口映射（8080:8080）

### 测试

- 新增 11 个单元测试，全部通过
  - test_load_config：测试配置加载
  - test_save_config_creates_backup：测试配置备份
  - test_save_invalid_json_raises_error：测试错误处理
  - test_get_sites：测试网站获取
  - test_validate_url_invalid：测试 URL 验证
  - test_classify_page_static：测试静态页面识别
  - test_classify_page_dynamic：测试动态页面识别
  - test_crawler_runner_init：测试爬虫运行器
  - test_get_task_status_not_found：测试任务状态查询
  - test_status_monitor_init：测试状态监控器
  - test_list_articles_empty：测试文章列表

## [1.1.0] - 2026-08-03

### 新增功能

- 日志按日自动分割功能
  - 使用 TimedRotatingFileHandler 实现日志轮转
  - 每天午夜自动创建新的日志文件
  - 历史日志文件命名格式：文件名.日期.log（如 scraper.log.2026-08-03.log）
  - 默认保留最近 30 天的日志文件，可配置

### 配置更新

- config.json 新增 logging.rotation 配置节
  - enabled: 是否启用日志轮转（默认 true）
  - when: 轮转时间单位（默认 midnight）
  - interval: 轮转间隔（默认 1 天）
  - backup_count: 保留的历史日志数量（默认 30 天）
- config.json 新增 logging.files.file_cleanup 配置项

### 代码优化

- config_loader.py 的 setup_logging() 函数新增参数
  - when: 轮转时间单位
  - interval: 轮转间隔
  - backup_count: 保留数量
  - encoding: 文件编码
- 所有模块的日志配置改为从 config.json 读取轮转参数
  - simple_scraper.py
  - schedule_task_simple.py
  - send_dingtalk.py
  - cleanup_files.py

## [1.0.6] - 2026-07-31

### Bug 修复

- 修复旧文件无法从 00_new_data 迁移到 01_old_data 的问题
  - 新增独立的文件清理脚本 cleanup_files.py，支持独立运行
  - 改进调度器的文件清理机制：每 6 小时自动执行一次
  - 改进调度器的执行条件：放宽到 10 分钟窗口，避免漏执行
  - 改进日志记录：将子进程输出从 DEBUG 改为 INFO 级别
  - 启动时立即执行一次文件清理，清理历史遗留文件

### 新增功能

- 新增 cleanup_files.py 独立脚本
  - 支持独立运行：python cleanup_files.py
  - 详细的执行日志：记录每个文件的清理情况
  - 智能的时间获取：优先从文件名提取，其次从 mtime
  - 安全的移动机制：处理目标文件已存在的情况，自动重命名

### 代码优化

- 重构 schedule_task_simple.py
  - 提取 run_subprocess() 函数，统一子进程调用逻辑
  - 增加 run_file_cleanup() 函数，支持独立执行文件清理
  - 改进健康检查，显示最近的执行状态
  - 增加对 KeyBoardInterrupt 的处理，支持优雅退出

## [1.0.5] - 2026-07-31

### Bug 修复

- 修复日志文件无法写入的问题
  - 问题原因：config_loader.py 中的 logging.basicConfig() 在模块导入时被调用，导致后续模块的日志配置被忽略
  - 解决方案：移除 config_loader.py 中的自动日志配置，新增 setup_logging() 函数供调用方使用
  - setup_logging() 函数支持 force=True 参数，确保日志同时输出到控制台和文件
  - 修复 simple_scraper.py、schedule_task_simple.py、send_dingtalk.py 的日志配置

### 代码优化

- config_loader.py 新增 setup_logging() 函数
  - 支持指定日志文件路径、日志级别、日志格式
  - 自动创建日志目录
  - 使用 UTF-8 编码写入日志文件

## [1.0.4] - 2026-07-29

### 安全改进

- 移除 pdf_ocr_client.py 中硬编码的 OCR 服务器地址
  - PDFProcessor 类的 server_url 参数改为从配置文件读取
  - 错误提示中的服务器地址改为动态获取
  - 测试代码中的硬编码移除

- 移除 daily_fetch.py 中硬编码的 OCR 服务器地址
  - 添加 config_loader 导入和初始化
  - OCR 请求 URL、路径和超时时间改为从配置文件读取
  - 支持通过环境变量 PDF_SERVER_URL 覆盖

### 配置管理

- 已完成所有 Python 文件的硬编码 IP 地址清理
- 所有 OCR 相关配置统一在 config.json 的 ocr 节管理

## [1.0.3] - 2026-07-29

### 新增功能

- 实现统一配置管理系统（config_loader.py）
  - 支持从 config.json 和 .env 文件加载配置
  - 提供类型安全的配置访问接口（get_config, get_spider_config, get_ocr_config 等）
  - 支持环境变量覆盖配置文件中的值
  - 配置项模块化分类（网络、爬虫、OCR、路径、定时任务等）

### 重构优化

- 重构 simple_scraper.py 使用配置管理
  - 移除硬编码的配置项（请求头、网站列表、关键词等）
  - 所有可配置项从 config.json 读取
  - 支持环境变量动态覆盖

- 重构 send_dingtalk.py 使用配置管理
  - 移除硬编码的超时时间、文件路径等
  - 从配置模块获取 DINGTALK_WEBHOOK 和请求超时
  - 使用配置化的日志路径

- 重构 pdf_ocr_client.py 使用配置管理
  - 默认服务地址从 config.json 读取（而非硬编码）
  - 超时时间支持配置化

- 重构 schedule_task_simple.py 使用配置管理
  - 定时任务执行时间支持配置（从10:00改为可配置）
  - 检查间隔、重试次数、重试间隔支持配置
  - 超时时间统一管理

### 配置管理

- 创建 config.json 统一配置文件
  - 应用信息（名称、版本、描述）
  - 网络配置（SSL验证、超时、重试、代理）
  - 爬虫配置（时间范围、链接数、关键词、排除路径等）
  - 请求头配置（默认和备用 User-Agent）
  - 网站列表配置（模块化分类，支持扩展）
  - OCR 服务配置（服务器地址、超时）
  - 路径配置（数据目录、日志目录等）
  - 定时任务配置（执行时间、间隔、重试策略）
  - 文件管理配置（归档时间、文件名模式）
  - 日志配置（级别、格式、文件路径）

- 更新 config.example.json 配置模板
  - 移除敏感信息（密码、内部服务器路径）
  - 使用占位符替代真实地址

### 安全改进

- 所有硬编码的服务器地址、超时时间、路径等已抽离到配置文件
- 敏感配置（DINGTALK_WEBHOOK）仅通过环境变量传递
- 配置文件支持环境变量覆盖，便于 Docker 部署

## [1.0.2] - 2026-07-29

### 安全改进

- 实现环境变量管理敏感配置，防止凭据泄露
  - 创建 .env.example 作为配置模板
  - 更新 .gitignore 排除敏感文件（.env、config.json、密钥文件等）
  - 修改 send_dingtalk.py 从环境变量读取 DINGTALK_WEBHOOK
  - 修改 simple_scraper.py 从环境变量读取 TIME_RANGE_HOURS、PDF_SERVER_URL 等配置
  - 创建 config.example.json 替代原有的 config.json（含敏感信息）
  - 更新 docker-compose.yml 添加 env_file 支持
  - 更新 README.md 添加安全配置说明

### 新增文件

- .env.example - 环境变量配置模板
- config.example.json - 服务器配置模板
- .gitignore - 更新排除敏感文件

## [1.0.1] - 2026-07-29

### Bug修复

- 修复Docker容器中文件无法自动移动到归档目录的问题
  - 问题原因：Docker卷挂载时文件的mtime（修改时间）可能被重新设置，导致24小时判断失效
  - 解决方案：优先从文件名（article_YYYYMMDDHHMMSS.json）提取时间，不再依赖文件系统时间戳

### 功能优化

- 优化文件管理函数的日志输出，增加详细的调试信息
- 增加文件移动统计（成功数、跳过数、失败数）
- 支持从文件名提取时间作为主要判断依据，文件mtime作为备选方案

## [1.0.0] - 2026-07-23

### 新增功能

- 实现国家知识产权局（CNIPA）网站爬取，通过API接口获取文章列表
- 实现工业和信息化部（MIIT）网站爬取，通过提取页面API参数调用接口获取文章列表
- 支持广东省科技厅4个板块爬取（通知公告、政务动态、科技资讯、媒体聚焦）
- 支持广州市工业和信息化局3个板块爬取（通知公告、政策文件、项目征集）
- 支持黄埔兑现通2个板块爬取（通知公告、政策库）
- 支持广州市场监督管理局4个板块爬取（知识产权专栏-通知公告、知识产权信息统计、政务动态、标准化专题）
- 实现时间范围过滤功能，默认只爬取24小时内发布的文章
- 实现文章自动分类功能（🔥 一级重磅、📊 二级商机、🔍 三级参考）
- 实现PDF附件下载和OCR处理功能
- 实现钉钉消息推送功能
- 实现文件自动管理功能（24小时后自动归档到对应分类目录）
- 实现定时任务调度器，每天早上10点自动执行
- 提供一键管理脚本（manage.py）支持启动/停止/查看/运行/发送

### 功能优化

- 优化CNIPA网站爬取方式，通过/module/webjsp/visit.jsp API获取动态加载的文章列表
- 优化工信部网站爬取方式，从页面script标签提取queryData参数并调用API获取文章列表
- 优化日期解析逻辑，支持多种日期格式（YYYY-MM-DD、YYYY/MM/DD、YYYY年MM月DD日）
- 优化链接提取逻辑，排除导航栏、侧边栏等非内容区域
- 优化日志配置，支持文件和控制台双重输出
- 优化Docker部署配置，使用目录级挂载替代文件级挂载
- 优化容器时区设置，通过环境变量TZ=Asia/Shanghai确保与宿主机时区一致

### Bug修复

- 修复CNIPA网站动态加载导致无法获取文章列表的问题
- 修复工信部网站动态加载导致爬取内容与实际不符的问题
- 修复Docker部署中文件挂载错误（daily.json被识别为目录）的问题
- 修复日志文件挂载错误（日志文件被识别为目录）的问题
- 修复日期无法提取时默认爬取旧文章的问题（改为默认不爬取）
- 修复Windows环境下UTF-8编码问题（日志配置指定UTF-8编码）

### 不兼容变更

- 移除daily.json文件级挂载，改为data目录级挂载
- 移除日志文件级挂载，改为logs目录级挂载
- Docker容器名称从'dingtalk-daily'改为'16-dingtalk-daily-info'