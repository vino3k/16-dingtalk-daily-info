# 每日资讯爬虫与钉钉推送系统

**版本**: 1.4.4

## 管理后台

项目内置 Web 管理后台（基于 Flask 3.x + Bootstrap 5 + 原生 JavaScript 单页应用），访问 http://localhost:8080 可使用以下功能：

- **网站管理**：增删改查网站配置（支持动态添加栏目）
- **URL 测试**：验证网站可爬取性（响应时间、链接数、是否动态渲染）
- **白名单管理**：维护允许爬取的域名列表（与 `config.json` 的 `spider.allowed_domains` 双向同步）
- **时间范围**：配置爬取时间窗口（小时数）
- **定时设置**：配置每天定时爬取的时/分（与 `config.json` 的 `schedule.execution_hour/minute` 双向同步）
- **立即执行**：手动触发爬取任务，支持实时查看任务状态
- **系统状态**：查看服务运行情况、容器状态、磁盘使用、今日文章数
- **爬取结果**：展示最近爬取的文章列表

### 启动方式

后台进程与定时调度器**共享一个进程**（后台线程跑调度器，主进程跑 Flask Web 服务），所以**启动一次同时获得两套能力**。

#### 方式一：Docker 部署（推荐）

容器已内置 Flask 服务 + 调度器线程，容器启动后即同时提供 Web 后台与定时爬取能力：

```bash
# 进入 docker-compose.yml 所在目录
cd /data/dingtalk-daily

# 启动容器（后台运行）
docker-compose up -d

# 查看容器状态
docker-compose ps

# 访问后台
# 浏览器打开 http://<服务器IP>:8080
```

**端口映射**：默认宿主机 8080 ↔ 容器 8080，修改 `docker-compose.yml` 的 `ports` 段即可调整。

#### 方式二：本地直接启动

```bash
# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

# 启动 Web 后台 + 调度器（同进程）
python admin/app.py
```

启动成功后控制台会输出：

```
管理后台启动: http://0.0.0.0:8080
```

浏览器访问 http://localhost:8080 即可。

#### 方式三：PM2 进程管理（生产环境推荐）

```bash
# 启动项目
pm2 start ecosystem.config.js

# 查看状态
pm2 status

# 查看日志
pm2 logs

# 重启
pm2 restart dingtalk-daily

# 停止
pm2 stop dingtalk-daily
```

> 注意：`ecosystem.config.js` 默认启动 `schedule_task_simple.py`（仅调度器），**若需要 Web 后台+调度器一起**，需把 script 改为 `admin/app.py`。

### 配置说明

管理后台配置位于 `config.json` 的 `admin` 节：

```json
{
  "admin": {
    "enabled": true,        // 是否启用
    "host": "0.0.0.0",      // 监听地址
    "port": 8080,           // 监听端口
    "debug": false          // 是否开启调试
  }
}
```

也可通过环境变量覆盖：`ADMIN_ENABLED`、`ADMIN_HOST`、`ADMIN_PORT`。

| 环境变量 | 默认值 | 说明 |
|----------|--------|------|
| `ADMIN_ENABLED` | true | 是否启用 Web 后台 |
| `ADMIN_HOST` | 0.0.0.0 | 监听地址（0.0.0.0 = 所有网卡） |
| `ADMIN_PORT` | 8080 | 监听端口 |

> **关于 enabled=false**：当设为 `false` 时，`admin/app.py` 会直接退出，不会启动 Flask 服务（但调度器也不会跑）。如果只想关 Web 不关调度，请直接部署 `schedule_task_simple.py`。

### 访问入口

- 本地访问：http://localhost:8080
- 局域网访问：http://<服务器IP>:8080
- Docker 部署：容器已暴露 8080 端口
- 反向代理：已支持 nginx `ProxyFix`（自动识别 `X-Forwarded-*` 头，无需额外配置）

### REST API 端点

Web 后台同时提供 REST API，便于二次集成或自动化测试：

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/` | 单页应用入口（HTML） |
| GET | `/api/sites` | 列出所有网站配置 |
| PUT | `/api/sites/<site_key>` | 更新指定网站配置 |
| POST | `/api/sites` | 新增网站配置 |
| DELETE | `/api/sites/<site_key>` | 删除指定网站 |
| POST | `/api/test` | 测试单个 URL 可爬取性 |
| GET | `/api/whitelist` | 读取允许爬取的域名白名单 |
| POST | `/api/whitelist` | 写回白名单到 `config.json` |
| GET | `/api/time-range` | 读取时间范围（小时） |
| POST | `/api/time-range` | 写回时间范围 |
| GET | `/api/schedule` | 读取每天定时时间 |
| POST | `/api/schedule` | 写回每天定时时间 |
| GET | `/api/status` | 服务状态/容器状态/磁盘使用 |
| POST | `/api/crawl` | 立即触发爬取（返回 `task_id`） |
| GET | `/api/crawl/<task_id>` | 查询爬取任务状态与日志尾部 |
| DELETE | `/api/crawl/<task_id>` | 停止爬取任务 |
| GET | `/api/results` | 获取最近爬取结果 |

## 项目简介

本项目是一个自动化的资讯爬虫系统，能够定时爬取政府部门和相关网站的最新资讯，并将抓取到的内容发送到钉钉群聊，为企业服务公司提供及时的政策和行业资讯。

- **定时爬虫**：每天早上10点自动爬取最新资讯
- **时间范围过滤**：只抓取指定时间范围内发布的最新内容（默认24小时）
- **多网站多板块支持**：支持多个政府部门网站的不同板块
- **智能过滤**：根据关键词过滤相关内容
- **自动分类**：对资讯进行分类（一级重磅、二级商机、三级参考）
- **附件处理**：下载并OCR处理PDF附件
- **钉钉推送**：自动将抓取的资讯发送到指定钉钉群
- **文件管理**：自动将过期文件按分类移动到归档目录
- **错误处理**：包含完善的错误处理和日志记录

## 支持的网站与板块

### 1. 国家知识产权局（CNIPA）
- 政策解读（https://www.cnipa.gov.cn/col/col66/index.html）
- 政策文件公告（https://www.cnipa.gov.cn/col/col74/index.html）
- 政策文件通知（https://www.cnipa.gov.cn/col/col75/index.html）
- 局要闻（https://www.cnipa.gov.cn/col/col53/index.html）

### 2. 工业和信息化部（MIIT）
- 时政要闻（https://www.miit.gov.cn/xwfb/szyw/index.html）
- 工信动态（https://www.miit.gov.cn/xwfb/gxdt/index.html）
- 政策文件库（https://www.miit.gov.cn/search/zcwjk.html?websiteid=110000000000000&pg=&p=&tpl=14&category=183&q=）
- 法律法规（https://www.miit.gov.cn/zwgk/zcwj/flfg/index.html）

### 3. 广东省科技厅
- 通知公告（http://gdstc.gd.gov.cn/zwgk_n/tzgg/index.html）
- 政务动态（http://gdstc.gd.gov.cn/zwgk_n/zwdt/index.html）
- 科技资讯（http://gdstc.gd.gov.cn/kjzx_n/gdkj_n/index.html）
- 媒体聚焦（http://gdstc.gd.gov.cn/kjzx_n/mtjj/index.html）

### 4. 广州市工业和信息化局
- 通知公告（https://gxj.gz.gov.cn/yw/tzgg/）
- 政策文件（https://gxj.gz.gov.cn/yw/zchb/）
- 项目征集（https://gxj.gz.gov.cn/qysb/xmzj/）

### 5. 黄埔兑现通
- 通知公告（https://zcdx.gdd.gov.cn/wedPc/notification）
- 政策库（https://zcdx.gdd.gov.cn/wedPc/policy）

### 6. 广州市场监督管理局
- 知识产权专栏-通知公告（https://scjgj.gz.gov.cn/ztzl/zscqzl/tzgg/）
- 知识产权专栏-知识产权信息统计（https://scjgj.gz.gov.cn/ztzl/zscqzl/zscqxxtj/）
- 政务动态（https://scjgj.gz.gov.cn/zwdt/gzdt/index.html）
- 标准化专题（https://scjgj.gz.gov.cn/ztzl/bzhzt/gzsdfbztg/）

## 系统架构

```
├── simple_scraper.py          # 核心爬虫脚本
├── send_dingtalk.py           # 钉钉发送脚本
├── schedule_task_simple.py    # 定时任务调度器
├── daily_fetch.py             # 备用爬虫脚本
├── pdf_ocr_client.py          # PDF OCR处理客户端
├── manage.py                  # 一键管理脚本（启动/停止/查看）
├── VERSION.txt                # 版本号文件
├── CHANGELOG.md               # 变更日志
├── config.json                # 服务器配置文件
├── requirements.txt           # Python依赖列表
├── Dockerfile                 # Docker镜像构建文件
├── docker-compose.yml         # Docker Compose配置
├── .dockerignore              # Docker忽略文件
├── ecosystem.config.js        # PM2配置文件
├── data/daily.json            # 爬取结果存储
├── logs/                      # 日志目录
│   ├── scraper.log            # 爬虫日志
│   ├── send_dingtalk.log      # 钉钉发送日志
│   └── schedule_task.log      # 定时任务日志
├── attachments/               # 附件存储目录
├── 00_new_data/               # 新爬取文章（24小时内）
├── 01_old_data/               # 旧数据归档
│   ├── 01_first_level/        # 一级重磅文章
│   ├── 02_second_level/       # 二级商机文章
│   └── 03_third_level/        # 三级参考文章
└── venv/                      # 虚拟环境
```

## 目录说明

| 目录 | 说明 |
|------|------|
| `00_new_data/` | 存储最近爬取的文章，文件格式为JSON |
| `01_old_data/01_first_level/` | 存储"🔥 一级重磅"分类的过期文章 |
| `01_old_data/02_second_level/` | 存储"📊 二级商机"分类的过期文章 |
| `01_old_data/03_third_level/` | 存储"🔍 三级参考"分类的过期文章 |
| `attachments/` | 存储下载的PDF附件 |
| `data/` | 存储爬取结果（daily.json） |
| `logs/` | 存储日志文件 |

## 文件管理规则

1. **文件移动触发**：每次运行爬虫时自动执行文件管理
2. **移动条件**：文件修改时间超过24小时
3. **分类移动**：根据文章的`category`字段移动到对应子目录
4. **默认处理**：无法识别分类时，默认移动到三级参考目录

## 环境要求

- Python 3.7+
- requests
- beautifulsoup4
- html2text
- schedule（用于定时任务）
- psutil（用于进程管理）

## 开发环境设置

### 1. 克隆项目

```bash
# 进入目录
cd /data/16-dingtalk-daily-info

# 从Git仓库克隆项目
git clone vino@192.168.2.27:/data/git-share/16-dingtalk-daily-info.git
cd 16-dingtalk-daily-info
```

### 2. 创建虚拟环境

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
# source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install requests beautifulsoup4 html2text schedule psutil
```

### 4. 配置项目（安全配置）

本项目使用环境变量管理敏感配置，避免凭据泄露到代码仓库。

#### 创建 .env 文件

```bash
# 复制模板文件
cp .env.example .env

# 编辑配置
# Linux/Mac
nano .env

# Windows PowerShell
notepad .env
```

#### 配置说明

在 `.env` 文件中设置以下变量：

```env
# ========================================
# 环境变量配置说明
# ========================================

# 【必填】钉钉机器人 Webhook URL
# 获取方式：在钉钉群设置 → 智能群助手 → 添加自定义机器人
# 示例：https://oapi.dingtalk.com/robot/send?access_token=xxxxxxxx
DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=YOUR_ACCESS_TOKEN_HERE

# 【可选】OCR 服务地址（默认值已配置）
PDF_SERVER_URL=http://192.168.2.51:8000

# 【可选】爬虫配置
TIME_RANGE_HOURS=24          # 时间范围（小时）
MAX_LINKS_PER_SITE=5         # 每个网站最大链接数
MAX_TOTAL_ITEMS=50           # 总最大条目数

# 【可选】服务器配置（用于部署脚本）
SERVER_HOST=your_server_ip
SERVER_PORT=22
SERVER_USER=root
SERVER_PASSWORD=your_password
```

#### 配置安全提示

1. **不要提交 .env 文件到 Git** - `.env` 已在 `.gitignore` 中
2. **使用 .env.example 作为模板** - 它不包含真实凭据
3. **环境变量优先级** - 系统环境变量 > `.env` 文件 > 默认值
4. **Docker 配置** - `docker-compose.yml` 已配置 `env_file: .env`

#### config.json 配置（已弃用）

原有的 `config.json` 中的敏感信息已移除，请使用 `.env` 文件替代。如需配置服务器连接信息，可使用 `config.example.json` 作为模板创建新的配置文件。

### 5. 使用一键管理脚本

项目提供 `manage.py` 脚本，支持一键启动、停止、查看任务状态：

```bash
# 查看帮助
python manage.py

# 启动定时任务（后台运行）
python manage.py start

# 停止定时任务
python manage.py stop

# 查看任务状态和日志
python manage.py status

# 立即运行爬虫
python manage.py run

# 发送钉钉消息
python manage.py send
```

## 开发流程与Git操作

### 1. 初始化Git仓库（首次使用）

```bash
# 初始化Git仓库
git init

# 添加远程仓库
git remote add origin vino@192.168.2.27:/data/git-share/16-dingtalk-daily-info.git
```

### 2. 日常开发流程

```bash
# 查看状态
git status

# 添加修改的文件
git add .

# 提交代码
git commit -m "提交信息"

# 推送到远程仓库
git push -u origin master
```

### 3. 从远程仓库更新代码

```bash
# 拉取最新代码
git pull origin master
```

## CentOS 正式环境部署

### 方式一：传统部署（Python虚拟环境）

#### 1. 系统准备

```bash
# 安装系统依赖
sudo yum install -y python3 python3-pip python3-venv gcc python3-devel

# 创建项目目录
sudo mkdir -p /opt/dingtalk-daily
cd /opt/dingtalk-daily
```

#### 2. 克隆项目

```bash
# 克隆项目
git clone vino@192.168.2.27:/data/git-share/16-dingtalk-daily-info.git .
```

#### 3. 创建虚拟环境

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install requests beautifulsoup4 html2text schedule psutil

# 退出虚拟环境
deactivate
```

#### 4. 配置钉钉机器人

1. 在钉钉群中添加自定义机器人
2. 复制机器人的Webhook URL
3. 编辑 `send_dingtalk.py` 文件，将Webhook URL替换为实际的URL

#### 5. 配置定时任务

```bash
# 编辑定时任务
crontab -e

# 添加以下内容（每天早上10点执行）
0 10 * * * cd /opt/dingtalk-daily && /opt/dingtalk-daily/venv/bin/python schedule_task_simple.py >> /opt/dingtalk-daily/cron.log 2>&1
```

### 方式二：Docker部署（推荐）

#### 1. 系统准备

```bash
# 创建项目目录
mkdir -p /data/dingtalk-daily/{00_new_data,01_old_data/01_first_level,01_old_data/02_second_level,01_old_data/03_third_level,attachments,data,logs}
cd /data/dingtalk-daily
```

#### 2. 克隆项目

```bash
git clone vino@192.168.2.27:/data/git-share/16-dingtalk-daily-info.git .
```

#### 3. 配置文件

确保 `send_dingtalk.py` 中的钉钉Webhook URL已正确配置。

#### 4. 启动容器

```bash
# 构建并启动容器
docker-compose up -d

# 查看容器状态
docker-compose ps

# 查看日志
docker logs -f 16-dingtalk-daily-info
```

#### 5. Docker Compose配置说明

项目根目录已包含 `docker-compose.yml` 文件：

```yaml
networks:
  biz-net:
    external: true

services:
  16-dingtalk-daily-info:
    build: ./code/16-dingtalk-daily-info
    container_name: 16-dingtalk-daily-info
    networks:
      - biz-net
    volumes:
      - ./files/16-dingtalk-daily-info/00_new_data:/app/00_new_data
      - ./files/16-dingtalk-daily-info/01_old_data:/app/01_old_data
      - ./files/16-dingtalk-daily-info/attachments:/app/attachments
      - ./files/16-dingtalk-daily-info/data:/app/data
      - ./logs/16-dingtalk-daily-info:/app/logs
    deploy:
      resources:
        limits:
          cpus: "0.5"
          memory: "512M"
    restart: always
```

**注意**：实际部署时，请根据项目实际位置调整 `build` 路径和挂载目录路径。

#### 6. 挂载目录说明

| 宿主机目录 | 容器内路径 | 用途 |
|-----------|-----------|------|
| `./files/16-dingtalk-daily-info/00_new_data` | `/app/00_new_data` | 新爬取文章 |
| `./files/16-dingtalk-daily-info/01_old_data` | `/app/01_old_data` | 旧数据归档（含子目录） |
| `./files/16-dingtalk-daily-info/attachments` | `/app/attachments` | PDF附件 |
| `./files/16-dingtalk-daily-info/data` | `/app/data` | 数据文件目录（存放daily.json） |
| `./logs/16-dingtalk-daily-info` | `/app/logs` | 日志目录（存放所有日志文件） |

**时区说明**：
- Dockerfile中已设置时区为东八区（Asia/Shanghai）
- 容器内时间将与宿主机时间一致

#### 7. Docker常用命令

```bash
# 停止容器
docker-compose down

# 重启容器
docker-compose restart

# 查看容器日志
docker logs -f 16-dingtalk-daily-info

# 进入容器
docker exec -it 16-dingtalk-daily-info bash

# 更新代码后重新构建
git pull
docker-compose up -d --build
```

## 运行方式

### 1. 前台运行

```bash
# 激活虚拟环境
source venv/bin/activate

# 运行爬虫
python simple_scraper.py

# 运行钉钉发送
python send_dingtalk.py

# 运行定时任务（前台）
python schedule_task_simple.py

# 退出虚拟环境
deactivate
```

### 2. 后台运行

```bash
# 运行爬虫后台
source venv/bin/activate && nohup python simple_scraper.py > crawler.log 2>&1 &

# 运行钉钉发送后台
source venv/bin/activate && nohup python send_dingtalk.py > send.log 2>&1 &

# 运行定时任务后台
source venv/bin/activate && nohup python schedule_task_simple.py > schedule.log 2>&1 &
```

### 3. 使用PM2运行（推荐）

PM2是一个进程管理器，可以更方便地管理后台运行的应用程序，支持自动重启、日志管理等功能。

#### 3.1 安装PM2

```bash
# 全局安装PM2
npm install -g pm2
```

#### 3.2 PM2配置文件

项目根目录已包含 `ecosystem.config.js` 文件：

```javascript
module.exports = {
  apps: [
    {
      name: 'dingtalk-daily',
      script: 'schedule_task_simple.py',
      interpreter: './venv/bin/python',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      log_file: 'pm2-logs.log',
      out_file: 'pm2-out.log',
      error_file: 'pm2-error.log',
      env: {
        NODE_ENV: 'production'
      }
    }
  ]
};
```

#### 3.3 启动项目

```bash
# 启动项目
pm2 start

# 查看状态
pm2 status

# 查看日志
pm2 logs

# 重启项目
pm2 restart dingtalk-daily

# 停止项目
pm2 stop dingtalk-daily

# 移除项目
pm2 delete dingtalk-daily
```

#### 3.4 设置PM2开机自启动

```bash
# 生成开机自启动脚本
pm2 startup

# 保存当前进程列表
pm2 save
```

## 验证流程

### 1. 测试爬虫功能

```bash
# 激活虚拟环境
source venv/bin/activate

# 运行爬虫
python simple_scraper.py

# 查看输出，确认爬虫是否成功运行
# 检查 data/daily.json 文件是否生成
# 检查 00_new_data 目录是否有新文件

# 退出虚拟环境
deactivate
```

### 2. 测试钉钉发送功能

```bash
# 激活虚拟环境
source venv/bin/activate

# 运行钉钉发送
python send_dingtalk.py

# 查看输出，确认消息是否发送成功
# 检查钉钉群是否收到消息

# 退出虚拟环境
deactivate
```

### 3. 测试文件移动功能

```bash
# 创建测试文件（修改时间为25小时前）
# 在 00_new_data 目录中创建测试文件
# 修改文件的修改时间为24小时前

# 运行爬虫触发文件移动
python simple_scraper.py

# 检查 01_old_data 子目录是否有文件移动过来
```

### 4. 测试定时任务

```bash
# 启动定时任务后台
source venv/bin/activate && nohup python schedule_task_simple.py > schedule.log 2>&1 &

# 查看日志
tail -f schedule.log

# 验证当天或第二天早上10点是否自动执行
```

## 配置说明

### simple_scraper.py 配置

在 `simple_scraper.py` 文件中，可以修改以下配置：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `SITES` | - | 要爬取的网站列表和板块 |
| `TIME_RANGE_HOURS` | 24 | 时间范围（小时） |
| `KEYWORDS` | - | 关键词列表 |
| `MAX_LINKS_PER_SITE` | 5 | 每个站点最多爬取的链接数 |
| `MAX_TOTAL_ITEMS` | 50 | 总爬取限制 |
| `SLEEP_BETWEEN_SITES` | (5, 10) | 站点间休眠时间范围 |
| `SLEEP_BETWEEN_LINKS` | (3, 6) | 链接间休眠时间范围 |
| `RETRY_TIMES` | 2 | 重试次数 |
| `SUMMARY_MAX_LEN` | 300 | 摘要最大长度 |
| `ATTACHMENTS_DIR` | "attachments" | 附件存储目录 |
| `PDF_SERVER_URL` | "http://192.168.2.51:8000" | OCR服务器地址 |

### send_dingtalk.py 配置

在 `send_dingtalk.py` 文件中，需要修改：

| 配置项 | 说明 |
|--------|------|
| `DINGTALK_WEBHOOK` | 钉钉机器人的Webhook URL |

### 钉钉消息格式

钉钉消息包含以下字段（不含summary字段）：

```
【知识产权每日资讯】
生成时间：2026-04-30 10:00:00

1. 🔥 一级重磅 - 广东省科技厅-通知公告
标题：XXX
日期：2026-04-30
链接：http://xxx
```

## 故障排除

### 1. 爬虫失败

- 检查网络连接
- 检查网站是否可访问
- 查看错误日志（logs/scraper.log）
- 尝试增加重试次数
- 检查关键词过滤是否过于严格
- 检查时间范围设置是否合理

### 2. 爬取旧文章

- 检查 `is_within_24h` 初始值是否为 `False`
- 检查日期解析逻辑是否正确
- 检查URL日期提取正则是否匹配
- 确保无法提取日期时默认不爬取

### 3. 钉钉发送失败

- 检查Webhook URL是否正确
- 检查网络连接
- 查看钉钉机器人是否被禁用
- 检查消息格式是否正确
- 查看日志（logs/send_dingtalk.log）

### 4. 文件移动失败

- 检查目录权限是否正确
- 检查 `manage_files()` 函数是否被调用
- 检查文件修改时间是否超过24小时
- 检查 `category` 字段是否正确

### 5. 定时任务不执行

- 检查crontab配置是否正确
- 检查Python路径是否正确
- 查看日志文件（logs/schedule_task.log）
- 确保脚本有执行权限
- 检查虚拟环境路径是否正确

### 6. OCR处理失败

- 检查OCR服务器是否运行（http://192.168.2.51:8000）
- 检查网络连接
- 检查PDF文件是否损坏

### 7. 编码错误（Windows）

```
UnicodeEncodeError: 'gbk' codec can't encode character...
```

- 在终端执行 `chcp 65001` 设置UTF-8编码
- 或修改日志配置指定UTF-8编码

### 8. Docker挂载错误

```
IsADirectoryError: '/app/daily.json'
```

- 确保挂载的是目录而非文件
- 确保宿主机目录已创建
- 确保挂载路径正确（目录到目录）

## 上线准备

### 1. 测试环境验证

- 确保在测试环境中运行正常
- 验证所有功能都能正常工作
- 检查日志输出是否正常
- 测试附件下载和OCR功能
- 验证文件自动移动功能
- 测试钉钉推送格式

### 2. 正式环境部署

- 克隆项目到正式环境
- 创建并配置虚拟环境
- 安装所有依赖
- 配置钉钉机器人
- 设置定时任务
- 测试运行

### 3. 监控与维护

- 定期检查日志文件
- 监控爬虫和发送功能
- 及时更新网站列表和关键词
- 定期备份数据
- 监控OCR服务器状态
- 定期清理旧数据目录

## 扩展建议

- **添加更多数据源**：增加更多政府部门和行业网站
- **增强分类功能**：使用机器学习模型提高分类准确性
- **添加数据分析**：统计分析政策趋势
- **支持更多通知渠道**：如邮件、企业微信等
- **添加用户界面**：提供Web界面管理爬虫和查看结果
- **优化OCR处理**：支持更多文件格式
- **增加代理支持**：支持代理IP轮换
- **添加数据库存储**：使用数据库替代文件存储

## 注意事项

- 遵守网站的robots.txt规则
- 不要过度请求，避免被网站封禁
- 定期更新User-Agent
- 注意保护钉钉机器人的Webhook URL
- 确保服务器时间准确，避免定时任务执行错误
- 定期清理附件目录，避免磁盘空间不足
- 确保OCR服务器稳定运行
- 注意Windows环境下的编码问题

## 许可证

本项目采用 MIT 许可证。