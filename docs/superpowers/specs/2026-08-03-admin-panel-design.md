# 网站管理后台 - 设计文档

**版本**: v1.2.0
**日期**: 2026-08-03
**状态**: 已批准，待实施
**作者**: 协同设计

## 一、目标与背景

### 1.1 背景

当前项目 (`16-dingtalk-daily-info`) 是一个知识产权资讯爬虫系统，每天定时从多个政府/行业网站爬取文章，并推送到钉钉群。

**痛点**：
- 添加新网站需要手动编辑 `config.json`
- 无法在界面上验证网站是否支持爬取
- 修改配置后需要手动重启服务
- 无法直观查看爬取结果

### 1.2 目标

构建一个 Web 管理后台，提供：
1. 网站配置的增删改查（GUI）
2. 网站可爬取性自动测试
3. 域名白名单管理
4. 爬取时间范围配置
5. 配置保存与服务重启
6. 服务健康监控
7. 立即执行爬取
8. 爬取结果展示

## 二、技术方案

### 2.1 技术栈

| 层 | 技术 | 说明 |
|----|------|------|
| 后端 | Flask 3.x | Python Web 框架，与项目语言一致 |
| 前端 | Bootstrap 5 (CDN) | 企业级 UI 风格 |
| 前端交互 | 原生 JavaScript | 轻量、无构建工具 |
| 配置 | config.json | 复用现有配置 |
| 部署 | Docker | 与项目一致 |

### 2.2 不引入的内容

- 不使用数据库（所有数据存储在 config.json）
- 不使用 WebSocket（手动刷新）
- 不使用用户认证（仅内网访问）
- 不使用前端构建工具（CDN 引入）

## 三、目录结构

```
16-dingtalk-daily-info/
├── admin/                              # 新增：管理后台
│   ├── app.py                          # Flask 主应用
│   ├── config_editor.py                # config.json 读写封装
│   ├── site_tester.py                  # URL 可访问性 + 链接数检测
│   ├── crawler_runner.py               # 爬虫进程管理
│   ├── templates/
│   │   └── index.html                  # 单页应用入口
│   └── static/
│       ├── css/admin.css               # 自定义样式
│       └── js/admin.js                 # 前端交互逻辑
├── config.json                         # 现有：被管理
├── simple_scraper.py                   # 现有：保持不变
├── schedule_task_simple.py             # 现有：保持不变
├── config_loader.py                    # 现有：保持不变
└── ...
```

## 四、API 设计

### 4.1 网站管理

#### GET /api/sites
获取所有网站配置。

**响应**:
```json
{
  "success": true,
  "data": {
    "cnipa": {
      "name": "国家知识产权局",
      "categories": [
        {"name": "政策解读", "url": "https://www.cnipa.gov.cn/col/col66/index.html"}
      ]
    },
    ...
  }
}
```

#### PUT /api/sites/{site_key}
更新指定网站配置。

**请求**:
```json
{
  "name": "国家知识产权局",
  "categories": [
    {"name": "政策解读", "url": "https://..."}
  ]
}
```

#### POST /api/sites
新增网站配置。

**请求**:
```json
{
  "key": "new_site",
  "name": "新网站",
  "categories": [
    {"name": "通知公告", "url": "https://..."}
  ]
}
```

#### DELETE /api/sites/{site_key}
删除指定网站。

### 4.2 URL 测试

#### POST /api/test
测试 URL 是否可爬取。

**请求**:
```json
{"url": "https://www.example.com/news"}
```

**响应**:
```json
{
  "success": true,
  "data": {
    "url": "https://www.example.com/news",
    "status_code": 200,
    "response_time_ms": 1234,
    "content_length": 56789,
    "is_simple_page": true,
    "link_count": 25,
    "title": "...",
    "is_dynamic": false,
    "error": null
  }
}
```

**判断标准**：
- `is_simple_page = status_code == 200 AND link_count >= 3 AND NOT is_dynamic`
- `is_dynamic` 判断：HTML 中是否包含 `<script>` 且 `<a>` 标签极少

### 4.3 白名单管理

#### GET /api/whitelist
获取域名白名单。

#### POST /api/whitelist
更新域名白名单。

**请求**:
```json
{
  "domains": ["www.example.com", "www.test.com"]
}
```

### 4.4 时间范围

#### GET /api/time-range
获取时间范围配置。

**响应**:
```json
{"hours": 24}
```

#### POST /api/time-range
更新时间范围。

**请求**:
```json
{"hours": 48}
```

### 4.5 配置保存与重启

#### POST /api/save-and-restart
将所有未保存的修改写入 config.json，并重启调度器。

**响应**:
```json
{
  "success": true,
  "message": "配置已保存，服务已重启",
  "backup_file": "config.json.bak.20260803"
}
```

### 4.6 服务状态

#### GET /api/status
获取服务运行状态。

**响应**:
```json
{
  "success": true,
  "data": {
    "container_running": true,
    "scheduler_process_running": true,
    "last_crawl_time": "2026-08-03 10:00:23",
    "last_crawl_status": "success",
    "total_articles_today": 15,
    "log_file_size_kb": 234
  }
}
```

### 4.7 立即执行

#### POST /api/crawl
立即触发一次爬取任务。

**响应**:
```json
{
  "success": true,
  "task_id": "crawl-20260803-150000",
  "message": "爬取任务已启动"
}
```

#### GET /api/crawl/{task_id}
查询任务状态。

**响应**:
```json
{
  "success": true,
  "data": {
    "task_id": "crawl-20260803-150000",
    "status": "running",
    "progress": 0.6,
    "current_site": "国家知识产权局-政策解读",
    "items_collected": 8
  }
}
```

### 4.8 爬取结果

#### GET /api/results
获取最近一次爬取结果（读取 `00_new_data` 目录）。

**响应**:
```json
{
  "success": true,
  "data": {
    "files": [
      {
        "filename": "article_20260803150000.json",
        "category": "🔥 一级重磅",
        "title": "...",
        "url": "...",
        "source": "国家知识产权局",
        "created_at": "2026-08-03 15:00:00"
      }
    ]
  }
}
```

## 五、数据流

### 5.1 添加新网站流程

```
用户在页面填写网站信息
        │
        ▼
POST /api/sites (添加到内存中的 config 副本)
        │
        ▼
页面显示"待保存"状态
        │
        ▼
用户点击"保存配置"
        │
        ▼
POST /api/save-and-restart
        │
        ├──> 备份 config.json → config.json.bak.YYYYMMDDHHMMSS
        ├──> 验证 JSON 合法性
        ├──> 写入新 config.json
        ├──> 调用 docker restart 16-dingtalk-daily-info
        └──> 返回成功消息
```

### 5.2 立即执行爬取流程

```
用户点击"立即执行"
        │
        ▼
POST /api/crawl
        │
        ├──> 生成 task_id
        ├──> 启动 subprocess: python simple_scraper.py
        ├──> 将 task_id 和子进程 PID 保存到任务管理器
        └──> 立即返回 task_id
        │
用户点击"刷新状态"
        │
        ▼
GET /api/crawl/{task_id}
        │
        ├──> 检查子进程是否还在运行
        ├──> 读取日志文件最后 50 行
        ├──> 统计 items 数量
        └──> 返回状态
```

## 六、UI 设计

### 6.1 整体布局

```
┌─────────────────────────────────────────────────────────────┐
│  知识产权资讯爬虫 - 管理后台                                  │
├─────────────────────────────────────────────────────────────┤
│  📊 服务状态：运行中  | 上次爬取：2026-08-03 10:00  | 今日 15条│
├─────────────────────────────────────────────────────────────┤
│  [ 网站管理 ] [ 白名单 ] [ 时间范围 ] [ 立即执行 ] [ 系统状态 ]│
├─────────────────────────────────────────────────────────────┤
│                                                              │
│                  Tab Content Area                            │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 Tab 1: 网站管理

```
┌─────────────────────────────────────────────────────────────┐
│  网站管理                                          [+ 新增]  │
├─────────────────────────────────────────────────────────────┤
│  搜索：[______________]                                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🔵 CNIPA-国家知识产权局       [展开]  [编辑]  [测试] [删除] │  │
│  │ ├─ 政策解读  https://.../col66     [测试]              │  │
│  │ ├─ 政策文件  https://.../col74     [测试]              │  │
│  │ └─ 局要闻    https://.../col53     [测试]              │  │
│  └──────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🟢 工信部-工业和信息化部      [展开]  [编辑]  [测试] [删除] │  │
│  │ ...                                                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  [💾 保存所有修改并重启服务]  [↩️ 放弃修改]                  │
└─────────────────────────────────────────────────────────────┘
```

### 6.3 Tab 5: 立即执行

```
┌─────────────────────────────────────────────────────────────┐
│  立即执行爬取任务                                            │
├─────────────────────────────────────────────────────────────┤
│  任务状态：运行中  ⏱️ 已用时：5 分 23 秒                     │
│  当前站点：国家知识产权局-政策解读 (3/21)                    │
│  已采集：8 条  错误：0 条                                    │
│  [↻ 刷新状态]  [⏹ 停止任务]                                │
│                                                              │
│  最近日志：                                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 2026-08-03 15:00:00 - INFO - 开始爬取 CNIPA         │  │
│  │ 2026-08-03 15:00:05 - INFO - 提取到 25 个链接        │  │
│  │ 2026-08-03 15:00:10 - INFO - ✅ 保存文章 1/8          │  │
│  │ ...                                                   │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  今日爬取结果：                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🔥 一级重磅 (3)                                       │  │
│  │ ├─ [国家知识产权局] 关于...   2026-08-03 10:00 [查看] │  │
│  │ ...                                                   │  │
│  │ 📊 二级商机 (5)                                       │  │
│  │ ...                                                   │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 七、Docker 集成

### 7.1 docker-compose.yml 修改

```yaml
services:
  16-dingtalk-daily-info:
    command: ["python", "admin/app.py"]   # 修改启动命令
    ports:
      - "8080:8080"                        # 新增端口映射
    volumes:
      # 保留所有现有挂载
      - ./files/16-dingtalk-daily-info/00_new_data:/app/00_new_data
      - ./files/16-dingtalk-daily-info/01_old_data:/app/01_old_data
      # ...
```

### 7.2 app.py 主入口逻辑

```python
# admin/app.py
import threading
from flask import Flask
from schedule_task_simple import main as scheduler_main  # 导入调度器主函数

app = Flask(__name__)

# 在子线程中启动调度器
def start_scheduler():
    scheduler_main()

if __name__ == '__main__':
    scheduler_thread = threading.Thread(target=start_scheduler, daemon=True)
    scheduler_thread.start()
    app.run(host='0.0.0.0', port=8080)
```

## 八、配置更新

### 8.1 config.json 新增配置项

```json
{
  "admin": {
    "enabled": true,
    "host": "0.0.0.0",
    "port": 8080,
    "auto_open_browser": false
  }
}
```

### 8.2 环境变量（.env）

```bash
# 管理后台配置
ADMIN_ENABLED=true
ADMIN_HOST=0.0.0.0
ADMIN_PORT=8080
```

## 九、安全性

### 9.1 文件操作安全

- **写回前备份**：每次保存时自动创建 `config.json.bak.YYYYMMDDHHMMSS`
- **写回后验证**：写入后立即读取并验证 JSON 格式
- **写入失败回滚**：如验证失败，自动恢复备份
- **校验输入**：所有用户输入做合法性检查

### 9.2 路径安全

- 不允许通过 API 访问 `/app/` 之外的文件
- 爬取结果读取限制在 `00_new_data` 目录

### 9.3 重启服务

- 使用 `docker restart 16-dingtalk-daily-info`
- 需要 Docker socket 挂载（已通过 `volumes` 隐式具备）

## 十、版本与变更

- **版本升级**: v1.1.0 → v1.2.0（新增功能）
- **CHANGELOG.md**: 添加 v1.2.0 记录
  - 新增功能：网站管理后台
  - 新增功能：URL 可爬取性测试
  - 新增功能：白名单管理
  - 新增功能：时间范围配置
  - 新增功能：服务状态监控
  - 新增功能：立即执行爬取
  - 新增功能：爬取结果展示
  - 配置变更：新增 admin 配置节
  - Docker 变更：新增 8080 端口映射

## 十一、测试策略

### 11.1 单元测试（可省略）

由于时间限制，初期可只做手工测试。

### 11.2 手工测试清单

- [ ] 访问 http://localhost:8080 看到管理页面
- [ ] 添加新网站成功显示
- [ ] 编辑现有网站成功
- [ ] 删除网站成功
- [ ] URL 测试返回正确结果
- [ ] 白名单增删改正常
- [ ] 时间范围修改生效
- [ ] 点击保存后 config.json 正确更新
- [ ] 保存后服务自动重启
- [ ] 立即执行爬取能看到实时日志
- [ ] 爬取结果正确显示

## 十二、风险与权衡

### 12.1 已识别的风险

| 风险 | 缓解措施 |
|-----|---------|
| 配置写回失败导致服务异常 | 写回前备份，写回后验证 |
| 重启服务失败 | API 返回明确错误信息 |
| 重复点击保存 | 按钮 disabled + loading 状态 |
| 爬取结果文件被其他进程修改 | 读取时按修改时间排序 |

### 12.2 设计权衡

- **不引入数据库**：数据量小（< 100 网站），JSON 足够
- **不使用 WebSocket**：手动刷新满足需求，实现更简单
- **不分离前后端**：单文件部署更轻量
- **不引入认证**：用户已确认内网访问

## 十三、范围之外（YAGNI）

以下功能**不**在本期实现：
- 用户认证和权限管理
- 实时日志流（WebSocket）
- 爬取结果历史归档查询
- 多容器分布式部署
- 国际化（i18n）
- 移动端适配
- 定时执行自定义（修改时间仍通过 config.json）

## 十四、后续可扩展

- 添加简单的 HTTP Basic Auth
- 添加 WebSocket 实时日志
- 支持配置导入/导出
- 支持定时任务自定义
- 集成 Prometheus 指标
