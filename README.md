# 每日资讯爬虫与钉钉推送系统

## 项目简介

本项目是一个自动化的资讯爬虫系统，能够定时爬取政府部门和相关网站的最新资讯，并将抓取到的内容发送到钉钉群聊，为企业服务公司提供及时的政策和行业资讯。

## 功能特性

- **定时爬虫**：每天早上8点自动爬取最新资讯
- **24小时过滤**：只抓取24小时内发布的最新内容
- **多网站多板块支持**：支持多个政府部门网站的不同板块
- **智能过滤**：根据关键词过滤相关内容
- **自动分类**：对资讯进行分类（一级重磅、二级商机、三级参考）
- **自动摘要**：为每条资讯生成摘要
- **附件处理**：下载并OCR处理PDF附件
- **钉钉推送**：自动将抓取的资讯发送到指定钉钉群
- **错误处理**：包含完善的错误处理和日志记录

## 支持的网站与板块

### 1. 国家知识产权局（CNIPA）
- 政策解读
- 政策文件公告
- 政策文件通知
- 局要闻

### 2. 广东省科技厅
- 通知公告
- 政务动态
- 科技资讯
- 媒体聚焦

### 3. 广东省人民政府
- 要闻
- 部门动态
- 地方动态
- 执法监管
- 投资动态

### 4. 广州市工业和信息化局
- 通知公告
- 政策文件
- 项目征集

### 5. 黄埔兑现通
- 通知公告
- 政策库

### 6. 其他
- 中国知识产权新闻
- 工信部相关板块

## 系统架构

```
├── simple_scraper.py     # 核心爬虫脚本
├── send_dingtalk.py      # 钉钉发送脚本
├── schedule_task_simple.py # 定时任务调度器
├── daily.json            # 爬取结果存储
├── pdf_ocr_client.py     # PDF OCR处理客户端
├── config.json           # 配置文件
├── README.md             # 项目说明文档
├── attachments/          # 附件存储目录
└── 01_old_data/          # 旧数据备份
```

## 环境要求

- Python 3.7+
- requests
- beautifulsoup4
- html2text
- schedule (用于定时任务)

## 开发环境设置

### 1. 克隆项目
#进入目录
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
env\Scripts\activate
# Linux/Mac
# source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install requests beautifulsoup4 html2text schedule
```

### 4. 配置项目

1. 编辑 `simple_scraper.py` 文件，调整配置参数
2. 编辑 `send_dingtalk.py` 文件，设置钉钉机器人Webhook URL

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

### 1. 系统准备

```bash
# 安装系统依赖
sudo yum install -y python3 python3-pip python3-venv gcc python3-devel

# 创建项目目录
sudo mkdir -p /opt/dingtalk-daily
cd /opt/dingtalk-daily
```

### 2. 克隆项目

```bash
# 克隆项目
git clone vino@192.168.2.27:/data/git-share/16-dingtalk-daily-info.git .
```

### 3. 创建虚拟环境

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install requests beautifulsoup4 html2text schedule

# 退出虚拟环境
deactivate
```

### 4. 配置钉钉机器人

1. 在钉钉群中添加自定义机器人
2. 复制机器人的Webhook URL
3. 编辑 `send_dingtalk.py` 文件，将Webhook URL替换为实际的URL

### 5. 配置定时任务

```bash
# 编辑定时任务
crontab -e

# 添加以下内容（每天早上8点执行）
0 8 * * * cd /opt/dingtalk-daily && /opt/dingtalk-daily/venv/bin/python schedule_task_simple.py >> /opt/dingtalk-daily/cron.log 2>&1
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

#### 3.2 创建PM2配置文件

在项目根目录创建 `ecosystem.config.js` 文件：

```javascript
module.exports = {
  apps: [
    {
      name: 'dingtalk-daily',
      script: 'schedule_task_simple.py',
      interpreter: './venv/bin/python', // 指定虚拟环境中的Python解释器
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

这样，当服务器重启时，PM2会自动启动项目，确保定时任务能够正常运行。

## 验证流程

### 1. 测试爬虫功能

```bash
# 激活虚拟环境
source venv/bin/activate

# 运行爬虫
python simple_scraper.py

# 查看输出，确认爬虫是否成功运行
# 检查 daily.json 文件是否生成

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

### 3. 测试定时任务

```bash
# 启动定时任务后台
source venv/bin/activate && nohup python schedule_task_simple.py > schedule.log 2>&1 &

# 查看日志
tail -f schedule.log

# 验证第二天早上8点是否自动执行
```

## 配置说明

### simple_scraper.py 配置

在 `simple_scraper.py` 文件中，可以修改以下配置：

- `SITES`：要爬取的网站列表和板块
- `TIME_RANGE_HOURS`：时间范围（默认24小时）
- `KEYWORDS`：关键词列表
- `MAX_LINKS_PER_SITE`：每个站点最多爬取的链接数
- `MAX_TOTAL_ITEMS`：总爬取限制
- `SLEEP_BETWEEN_SITES`：站点间休眠时间
- `SLEEP_BETWEEN_LINKS`：链接间休眠时间
- `RETRY_TIMES`：重试次数
- `SUMMARY_MAX_LEN`：摘要最大长度
- `ATTACHMENTS_DIR`：附件存储目录
- `PDF_SERVER_URL`：OCR服务器地址

### send_dingtalk.py 配置

在 `send_dingtalk.py` 文件中，需要修改：

- `DINGTALK_WEBHOOK`：钉钉机器人的Webhook URL

## 故障排除

### 1. 爬虫失败

- 检查网络连接
- 检查网站是否可访问
- 查看错误日志
- 尝试增加重试次数
- 检查关键词过滤是否过于严格

### 2. 钉钉发送失败

- 检查Webhook URL是否正确
- 检查网络连接
- 查看钉钉机器人是否被禁用
- 检查消息格式是否正确

### 3. 定时任务不执行

- 检查crontab配置是否正确
- 检查Python路径是否正确
- 查看日志文件
- 确保脚本有执行权限
- 检查虚拟环境路径是否正确

### 4. OCR处理失败

- 检查OCR服务器是否运行
- 检查网络连接
- 检查PDF文件是否损坏

## 上线准备

### 1. 测试环境验证

- 确保在测试环境中运行正常
- 验证所有功能都能正常工作
- 检查日志输出是否正常
- 测试附件下载和OCR功能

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

## 扩展建议

- **添加更多数据源**：增加更多政府部门和行业网站
- **增强分类功能**：使用机器学习模型提高分类准确性
- **添加数据分析**：统计分析政策趋势
- **支持更多通知渠道**：如邮件、企业微信等
- **添加用户界面**：提供Web界面管理爬虫和查看结果
- **优化OCR处理**：支持更多文件格式

## 注意事项

- 遵守网站的robots.txt规则
- 不要过度请求，避免被网站封禁
- 定期更新User-Agent
- 注意保护钉钉机器人的Webhook URL
- 确保服务器时间准确，避免定时任务执行错误
- 定期清理附件目录，避免磁盘空间不足
- 确保OCR服务器稳定运行

## 许可证

本项目采用 MIT 许可证。
