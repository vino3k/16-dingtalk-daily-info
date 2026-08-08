# config.json 配置说明文档

## 概述

`config.json` 是项目的主配置文件，包含所有可配置项。通过此文件可以实现应用行为的灵活调整，无需修改代码。

## 文件位置

- **主配置**：`config.json`（不提交 Git，本地使用）
- **配置模板**：`config.example.json`（提交 Git，作为参考）

## 配置加载机制

1. 优先加载 `.env` 文件中的环境变量
2. 加载 `config.json` 配置文件
3. 环境变量可覆盖配置文件中的对应值

---

## 配置项详解

### 1. app - 应用信息

```json
{
  "app": {
    "name": "16-dingtalk-daily-info",           // 应用名称（用于日志显示）
    "version": "1.0.3",                          // 当前版本号
    "description": "知识产权每日资讯爬虫与钉钉推送系统"  // 应用描述
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| name | string | 是 | "16-dingtalk-daily-info" | 应用名称，用于日志和提示信息 |
| version | string | 是 | "1.0.3" | 应用版本号 |
| description | string | 否 | - | 应用描述信息 |

---

### 2. network - 网络配置

```json
{
  "network": {
    "verify_ssl": false,                         // SSL证书验证（设为false可忽略自签名证书）
    "timeout": {
      "request": 30,                              // 普通HTTP请求超时（秒）
      "ocr": 300,                                 // OCR服务调用超时（秒）
      "crawler": 3600,                            // 爬虫整体超时（秒）
      "dingtalk": 300,                            // 钉钉发送超时（秒）
      "simple_dingtalk": 10                       // 简单钉钉检查超时（秒）
    },
    "retry": 2,                                   // 失败重试次数
    "use_proxy": false,                           // 是否使用代理
    "proxies": []                                 // 代理服务器列表
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| verify_ssl | boolean | 否 | false | SSL验证开关，内网使用时可关闭 |
| timeout.request | integer | 否 | 30 | 单次HTTP请求的超时时间 |
| timeout.ocr | integer | 否 | 300 | OCR服务处理PDF需要较长时间 |
| timeout.crawler | integer | 否 | 3600 | 整个爬虫任务的最大执行时间（1小时） |
| timeout.dingtalk | integer | 否 | 300 | 钉钉发送的超时时间 |
| retry | integer | 否 | 2 | 请求失败后的重试次数 |
| use_proxy | boolean | 否 | false | 是否使用代理服务器 |
| proxies | array | 否 | [] | 代理服务器列表，格式：`[{"http": "...", "https": "..."}]` |

---

### 3. spider - 爬虫配置

```json
{
  "spider": {
    "time_range_hours": 24,                       // 爬取时间范围（小时）
    "max_links_per_site": 5,                     // 每个网站最大爬取链接数
    "max_total_items": 50,                       // 全局最大爬取条目数
    "sleep_between_sites": [5, 10],              // 网站间随机等待时间（秒）
    "sleep_between_links": [3, 6],               // 链接间随机等待时间（秒）
    "summary_max_length": 300,                   // 摘要最大长度（字符）
    "date_patterns": [                           // 日期识别正则表达式
      "(20\\d{2})[\\.-/](\\d{1,2})[\\.-/](\\d{1,2})",
      "(20\\d{2})年(\\d{1,2})月(\\d{1,2})日",
      "(20\\d{2})-(\\d{2})-(\\d{2})"
    ],
    "block_paths": [                             // 屏蔽的URL路径关键词
      "index", "col/", "专题", "导航", "首页"
    ],
    "allowed_domains": [                         // 允许的域名（用于防爬虫）
      "www.cnipa.gov.cn",
      "www.miit.gov.cn"
    ]
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| time_range_hours | integer | 是 | 24 | 只爬取此时间范围内发布的文章 |
| max_links_per_site | integer | 否 | 5 | 每个网站页面最多提取的链接数 |
| max_total_items | integer | 否 | 50 | 全局最终保留的文章数量上限 |
| sleep_between_sites | array | 否 | [5, 10] | 爬取不同网站间的随机等待时间范围 |
| sleep_between_links | array | 否 | [3, 6] | 同一网站不同链接间的随机等待时间范围 |
| summary_max_length | integer | 否 | 300 | 文章摘要的最大字符数 |
| date_patterns | array | 是 | 3个模式 | 用于识别文章发布日期的正则表达式 |
| block_paths | array | 否 | - | 包含这些关键词的URL将被跳过 |
| allowed_domains | array | 否 | - | 只允许爬取这些域名的内容 |

---

### 4. headers - 请求头配置

```json
{
  "headers": {
    "default": {                                 // 默认请求头
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
      "Accept": "text/html,application/xhtml+xml...",
      "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
      "Connection": "close",
      "Accept-Encoding": "gzip, deflate",
      "Cache-Control": "max-age=0"
    },
    "alternatives": [                            // 备用请求头（随机选择）
      {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4)...",
        ...
      },
      {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)...",
        ...
      }
    ]
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| default | object | 是 | - | 首选的HTTP请求头 |
| alternatives | array | 否 | - | 备用请求头列表，爬虫会随机选择增加隐蔽性 |

---

### 5. sites - 爬取网站配置

```json
{
  "sites": {
    "cnipa": {                                   // 网站唯一标识
      "name": "国家知识产权局",                   // 网站显示名称
      "categories": [                            // 该网站下的分类列表
        {
          "name": "政策解读",                     // 分类名称（用于日志和显示）
          "url": "https://www.cnipa.gov.cn/col/col66/index.html"  // 分类页面URL
        }
      ]
    },
    "miit": {
      "name": "工业和信息化部",
      "categories": [
        {"name": "时政要闻", "url": "https://www.miit.gov.cn/xwfb/szyw/index.html"}
      ]
    }
  }
}
```

**添加新网站步骤：**
1. 在 `sites` 对象中添加新键（如 `"new_site"`）
2. 设置 `name` 为网站中文名
3. 在 `categories` 数组中添加要爬取的分类页面

---

### 6. keywords - 关键词配置

```json
{
  "keywords": {
    "simple": [                                  // 基础关键词列表
      "知识产权", "专利", "商标", "版权", "著作权"
    ],
    "full": [                                    // 完整关键词列表
      "知识产权", "专利", ..., "人工智能"
    ]
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| simple | array | 是 | 29个 | 用于简单过滤的基础关键词 |
| full | array | 否 | 90+个 | 用于精细匹配的完整关键词库 |

---

### 7. categories - 分类配置

```json
{
  "categories": {
    "levels": {                                  // 分类级别定义
      "level_1": {"name": "🔥 一级重磅", "score": 3},
      "level_2": {"name": "📊 二级商机", "score": 2},
      "level_3": {"name": "🔍 三级参考", "score": 1}
    },
    "keywords": {                                // 各分类对应的关键词
      "政策法规": ["审查标准", "审查指南", "官费"],
      "专利保护": ["专利", "专利申请", "专利转化"],
      ...
    }
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| levels | object | 是 | 3级 | 文章分类的级别定义 |
| levels.*.name | string | 是 | - | 分类显示名称（带图标） |
| levels.*.score | integer | 是 | - | 分类权重（用于排序） |
| keywords | object | 是 | 8个分类 | 每个分类对应的识别关键词 |

---

### 8. ocr - OCR服务配置

```json
{
  "ocr": {
    "server_url": "http://192.168.2.51:8000",    // OCR服务地址
    "timeout": 300,                               // 请求超时（秒）
    "health_check_path": "/health",               // 健康检查接口路径
    "ocr_path": "/ocr"                            // OCR识别接口路径
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| server_url | string | 是 | "http://127.0.0.1:8000" | OCR服务的基础URL |
| timeout | integer | 否 | 300 | OCR请求超时时间 |
| health_check_path | string | 否 | "/health" | 健康检查API路径 |
| ocr_path | string | 否 | "/ocr" | 核心OCR识别API路径 |

---

### 9. paths - 路径配置

```json
{
  "paths": {
    "data_dir": "data",                          // 数据存储目录
    "new_data_dir": "00_new_data",               // 新数据目录（待归档）
    "old_data_dir": "01_old_data",               // 旧数据目录（已归档）
    "old_data_subdirs": {                        // 归档子目录映射
      "level_1": "01_first_level",                // 一级重磅归档目录
      "level_2": "02_second_level",               // 二级商机归档目录
      "level_3": "03_third_level"                 // 三级参考归档目录
    },
    "attachments_dir": "attachments",            // 附件下载目录
    "logs_dir": "logs",                          // 日志目录
    "main_data_file": "data/daily.json",         // 主数据文件路径
    "old_remote_path": ""                        // 旧版远程数据路径（迁移用）
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| data_dir | string | 是 | "data" | 运行时数据目录 |
| new_data_dir | string | 是 | "00_new_data" | 新下载的文章存储目录 |
| old_data_dir | string | 是 | "01_old_data" | 过期文章归档目录 |
| old_data_subdirs.* | string | 是 | - | 各分类对应的归档子目录 |
| attachments_dir | string | 是 | "attachments" | PDF等附件的下载目录 |
| logs_dir | string | 是 | "logs" | 日志文件存储目录 |
| main_data_file | string | 是 | "data/daily.json" | 主数据文件（供钉钉发送） |
| old_remote_path | string | 否 | "" | 旧版系统路径，用于数据迁移 |

---

### 10. schedule - 定时任务配置

```json
{
  "schedule": {
    "execution_hour": 10,                        // 执行时间-小时（0-23）
    "execution_minute": 0,                       // 执行时间-分钟（0-59）
    "check_interval_seconds": 600,               // 状态检查间隔（秒）
    "max_retries_per_day": 3,                    // 每天最大重试次数
    "retry_interval_seconds": 1800                // 重试间隔（秒）
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| execution_hour | integer | 是 | 10 | 定时任务触发的小时 |
| execution_minute | integer | 是 | 0 | 定时任务触发的分钟 |
| check_interval_seconds | integer | 否 | 600 | 定时检查任务状态的间隔 |
| max_retries_per_day | integer | 否 | 3 | 一天内失败后的最大重试次数 |
| retry_interval_seconds | integer | 否 | 1800 | 两次重试之间的等待时间 |

---

### 11. file_management - 文件管理配置

```json
{
  "file_management": {
    "archive_after_hours": 24,                   // 多少小时后归档
    "filename_pattern": "article_\\d{14}\\.json" // 文件名正则
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| archive_after_hours | integer | 是 | 24 | 文件在此时间后会被移动到归档目录 |
| filename_pattern | string | 是 | "article_\\d{14}\\.json" | 用于识别文章文件的正则表达式 |

---

### 12. logging - 日志配置

```json
{
  "logging": {
    "level": "INFO",                              // 日志级别
    "format": "%(asctime)s - %(levelname)s - %(message)s",  // 日志格式
    "rotation": {                                 // 日志轮转配置（v1.1.0 新增）
      "enabled": true,                            // 是否启用日志轮转
      "when": "midnight",                         // 轮转时间单位
      "interval": 1,                              // 轮转间隔
      "backup_count": 30                          // 保留的历史日志数量
    },
    "files": {                                    // 日志文件路径
      "scraper": "logs/scraper.log",
      "dingtalk": "logs/send_dingtalk.log",
      "schedule": "logs/schedule_task.log",
      "file_cleanup": "logs/file_cleanup.log"     // v1.1.0 新增
    }
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| level | string | 是 | "INFO" | 日志级别：DEBUG/INFO/WARNING/ERROR/CRITICAL |
| format | string | 是 | - | Python logging格式字符串 |
| rotation.enabled | boolean | 否 | true | 是否启用日志按时间自动轮转 |
| rotation.when | string | 否 | "midnight" | 轮转时间单位：S(秒)/M(分)/H(小时)/D(天)/midnight(午夜)/w0-w6(星期几) |
| rotation.interval | integer | 否 | 1 | 轮转间隔，配合when使用 |
| rotation.backup_count | integer | 否 | 30 | 保留的历史日志文件数量，超过会自动删除旧日志 |
| files.scraper | string | 是 | "logs/scraper.log" | 爬虫日志路径 |
| files.dingtalk | string | 是 | "logs/send_dingtalk.log" | 钉钉发送日志路径 |
| files.schedule | string | 是 | "logs/schedule_task.log" | 定时任务日志路径 |
| files.file_cleanup | string | 否 | "logs/file_cleanup.log" | 文件清理日志路径 |

**日志轮转说明：**

- 启用日志轮转后，每天会自动创建新的日志文件
- 历史日志文件命名格式：`原文件名.日期.log`（如 `scraper.log.2026-08-03.log`）
- 超过 `backup_count` 天的旧日志会被自动删除
- 建议保留 30-90 天的日志，便于问题排查

**可选的轮转时间（when）：**

| 值 | 说明 | 示例 |
|----|------|------|
| S | 每秒轮转 | interval=3600 表示每 3600 秒轮转 |
| M | 每分钟轮转 | interval=60 表示每 60 分钟轮转 |
| H | 每小时轮转 | interval=1 表示每小时轮转 |
| D | 每天轮转 | interval=1 表示每天轮转 |
| midnight | 午夜轮转 | interval=1 表示每天午夜轮转 |
| w0-w6 | 每周轮转 | w0 表示周一，interval=1 表示每周轮转 |

---

### 13. admin - 管理后台配置

```json
{
  "admin": {
    "enabled": true,        // 是否启用管理后台
    "host": "0.0.0.0",      // 监听地址
    "port": 8080,           // 监听端口
    "debug": false          // 是否开启调试模式
  }
}
```

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| enabled | boolean | 否 | true | 是否启用 Web 管理后台 |
| host | string | 否 | "0.0.0.0" | 监听地址，0.0.0.0 表示所有接口 |
| port | integer | 否 | 8080 | 监听端口 |
| debug | boolean | 否 | false | 是否开启 Flask 调试模式 |

**说明：**
- 管理后台基于 Flask 框架实现，与爬虫调度器在同一进程中运行
- 启用后访问 `http://<host>:<port>` 即可使用 Web UI
- 提供的核心功能：网站管理、URL 测试、白名单管理、时间范围配置、服务状态监控、立即执行爬取、爬取结果展示
- `host` 设置为 `0.0.0.0` 时允许从其他机器访问；设置为 `127.0.0.1` 时仅本机可访问
- 端口可自定义，但需确保 `docker-compose.yml` 中端口映射与之一致
- 生产环境务必设置 `debug: false` 避免暴露调试信息

---

## 14. dedup - 爬取去重存储（SQLite 指纹表）

> 自 v1.4.3 引入。判断一篇文章是否已爬过的**唯一权威**是 `data/dedup.db`，不再依赖 JSON 文件名 / 目录扫描。

### 文件位置

- **主库文件**：`data/dedup.db`（SQLite 3 单文件，零额外部署）
- **库表**：`crawled_articles`

### 表结构

| 列 | 类型 | 说明 |
|---|---|---|
| `id` | INTEGER PK AUTOINCREMENT | 自增主键 |
| `url` | TEXT NOT NULL | 原始 URL |
| `url_hash` | TEXT NOT NULL UNIQUE | sha1(url)，主键查重列 |
| `title` | TEXT | 文章标题 |
| `title_hash` | TEXT NOT NULL | sha1(normalize(title))，标题级查重 |
| `site` | TEXT | 来源站点 key |
| `category` | TEXT | 一级/二级/三级分类 |
| `first_crawled` | TEXT NOT NULL | 首次爬取时间 `YYYY-MM-DD HH:MM:SS` |
| `last_seen` | TEXT NOT NULL | 最近一次爬到的时间 |
| `crawl_count` | INTEGER DEFAULT 1 | 该文章被爬到的累计次数 |
| `tags` | TEXT DEFAULT '' | 逗号分隔的标签（见下） |
| `file_ref` | TEXT | 最近一次保存的 JSON 文件路径 |

### 索引

- `idx_url_hash` —— 主键级去重
- `idx_title_hash` —— 标题级去重（不同 URL 但同标题）
- `idx_first_crawled` —— 按时间窗口清理

### tags 字段枚举

| 标签 | 触发来源 |
|---|---|
| `nightly_crawl` | 调度器按计划时间触发 |
| `manual_crawl` | 管理后台 `POST /api/crawl` 手动触发 |
| `retry_crawl` | 调度器失败重试触发 |
| `dup_url` | 同一 URL 重复命中（仅做统计，不入主表） |
| `dup_title` | 同标题不同 URL 重复命中（仅做统计，不入主表） |

### 公开 API（`dedup_store.py`）

| 函数 | 用途 |
|---|---|
| `init_db()` | 启动时调用：建表 + 建索引，幂等 |
| `is_known(url, title) -> dict` | 检查 URL/标题是否已存在，返回 `{known, by, record_id, crawl_count}` |
| `record_crawl(item, tag, file_path) -> dict` | 写入/累加爬取记录，返回 `{new, record_id, crawl_count, tag}` |
| `load_seen() -> (set, set)` | 启动时加载所有 url_hash / title_hash 到内存 |
| `stats() -> dict` | 统计信息：总数、重复数、Top 20 重复文章 |
| `reset()` | 清空表（仅调试用） |

### 环境变量

| 变量 | 取值 | 触发方 |
|---|---|---|
| `CRAWL_TAG=nightly_crawl` | 调度器自动注入 | `schedule_task_simple.run_crawler_and_send()` |
| `CRAWL_TAG=manual_crawl` | 手动触发自动注入 | `admin/crawler_runner.start_crawl()` |

### 维护说明

- 历史 JSON 文件（`00_new_data/*.json`、`01_old_data/**/*.json`）**不迁移到 DB**。DB 从本次运行起生效
- `cleanup_files.py` 仍按 `category` 字段归档 JSON，**不动 DB**
- 备份：建议把 `data/dedup.db` 一起纳入备份
- 清空：调试场景可调用 `dedup_store.reset()` 或直接删除 `data/dedup.db`（下次启动自动重建）

---

## 环境变量覆盖

以下配置可以通过 `.env` 文件或系统环境变量覆盖：

| 环境变量 | 对应配置项 | 类型 | 默认值 | 说明 |
|---------|-----------|------|--------|------|
| `DINGTALK_WEBHOOK` | - | string | 必填 | 钉钉机器人Webhook URL |
| `TIME_RANGE_HOURS` | spider.time_range_hours | integer | 24 | 爬取时间范围 |
| `MAX_LINKS_PER_SITE` | spider.max_links_per_site | integer | 5 | 每站最大链接数 |
| `MAX_TOTAL_ITEMS` | spider.max_total_items | integer | 50 | 全局最大条目数 |
| `PDF_SERVER_URL` | ocr.server_url | string | "http://127.0.0.1:8000" | OCR服务地址 |
| `REQUEST_TIMEOUT` | network.timeout.request | integer | 30 | HTTP请求超时 |
| `ADMIN_ENABLED` | admin.enabled | boolean | true | 是否启用管理后台 |
| `ADMIN_HOST` | admin.host | string | "0.0.0.0" | 管理后台监听地址 |
| `ADMIN_PORT` | admin.port | integer | 8080 | 管理后台监听端口 |

---

## 使用示例

### 示例1：修改爬取时间范围

修改 `config.json`：
```json
{
  "spider": {
    "time_range_hours": 48  // 改为爬取48小时内的文章
  }
}
```

或使用环境变量：
```bash
export TIME_RANGE_HOURS=48
```

### 示例2：添加新爬取网站

修改 `config.json`，在 `sites` 中添加：
```json
{
  "sites": {
    "new_portal": {
      "name": "新网站",
      "categories": [
        {"name": "新闻列表", "url": "https://example.com/news"},
        {"name": "公告", "url": "https://example.com/notice"}
      ]
    }
  }
}
```

### 示例3：调整定时任务时间

修改 `config.json`：
```json
{
  "schedule": {
    "execution_hour": 9,     // 改为9点执行
    "execution_minute": 30   // 30分
  }
}
```

---

## Docker 部署注意

1. 确保 `config.json` 和 `.env` 文件在 `docker-compose.yml` 同一目录
2. `docker-compose.yml` 中已配置 `env_file: .env` 自动加载
3. 修改配置后需要重启容器：`docker-compose restart`

---

## 配置校验

启动时系统会自动校验配置：
- 必填项是否存在
- 数值范围是否合理
- 路径是否可写

配置错误会在日志中显示详细错误信息。

---

## 版本更新历史

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| 1.2.0 | 2026-08-03 | 新增 admin 管理后台配置节（enabled/host/port/debug） |
| 1.0.3 | 2026-07-29 | 初始版本，完成配置集中管理 |