# 知识产权新闻爬虫与钉钉推送系统

## 项目简介

本项目是一个自动化的知识产权新闻爬虫系统，能够定时爬取指定网站的知识产权相关新闻，并将抓取到的内容发送到钉钉群聊，为企业服务公司提供及时的知识产权资讯。

## 功能特性

- **定时爬虫**：每天早上8点自动爬取知识产权相关新闻
- **24小时过滤**：只抓取24小时内发布的最新新闻
- **多网站支持**：支持多个知识产权相关网站
- **智能过滤**：根据关键词过滤相关内容
- **自动分类**：对新闻进行分类（一级重磅、二级商机、三级参考）
- **自动摘要**：为每条新闻生成摘要
- **钉钉推送**：自动将抓取的新闻发送到指定钉钉群
- **错误处理**：包含完善的错误处理和日志记录

## 支持的网站

1. CNIPA-政策解读
2. CNIPA-政策文件公告
3. CNIPA-政策文件通知
4. CNIPA-局要闻
5. 最高法知产庭
6. 中国知识产权新闻
7. 上海知识产权法院
8. 工信部企业局
9. 广东省科技厅
10. 广州市工信局
11. 广东省地方金融监管局

## 系统架构

```
├── simple_scraper.py     # 核心爬虫脚本
├── send_dingtalk.py      # 钉钉发送脚本
├── schedule_task_simple.py # 定时任务调度器
├── daily.json            # 爬取结果存储
├── pdf_ocr_client.py     # PDF OCR处理客户端
├── config.json           # 配置文件
└── README.md             # 项目说明文档
```

## 环境要求

- Python 3.7+
- requests
- beautifulsoup4
- html2text
- schedule (可选，用于定时任务)

## CentOS 安装步骤

### 1. 安装系统依赖

```bash
# 安装Python 3
sudo yum install -y python3 python3-pip

# 安装其他依赖
sudo yum install -y gcc python3-devel
```

### 2. 安装项目依赖

```bash
# 切换到项目目录
cd /path/to/project

# 安装Python包
pip3 install requests beautifulsoup4 html2text schedule
```

### 3. 配置钉钉机器人

1. 在钉钉群中添加自定义机器人
2. 复制机器人的Webhook URL
3. 编辑 `send_dingtalk.py` 文件，将Webhook URL替换为实际的URL

### 4. 配置定时任务

```bash
# 编辑定时任务
crontab -e

# 添加以下内容（每天早上8点执行）
0 8 * * * cd /path/to/project && python3 schedule_task_simple.py >> /path/to/project/cron.log 2>&1
```

或者使用项目自带的定时任务脚本：

```bash
# 后台运行定时任务脚本
nohup python3 schedule_task_simple.py > schedule.log 2>&1 &
```

## 运行方法

### 手动运行爬虫

```bash
python3 simple_scraper.py
```

### 手动发送到钉钉

```bash
python3 send_dingtalk.py
```

### 启动定时任务

```bash
python3 schedule_task_simple.py
```

## 验证流程

### 1. 测试爬虫功能

```bash
python3 simple_scraper.py
# 查看输出，确认爬虫是否成功运行
# 检查 daily.json 文件是否生成
```

### 2. 测试钉钉发送功能

```bash
python3 send_dingtalk.py
# 查看输出，确认消息是否发送成功
# 检查钉钉群是否收到消息
```

### 3. 测试定时任务

```bash
# 启动定时任务
python3 schedule_task_simple.py

# 查看日志
tail -f schedule.log

# 验证第二天早上8点是否自动执行
```

## 配置说明

### simple_scraper.py 配置

在 `simple_scraper.py` 文件中，可以修改以下配置：

- `SITES`：要爬取的网站列表
- `TIME_RANGE_HOURS`：时间范围（默认24小时）
- `KEYWORDS`：关键词列表
- `MAX_LINKS_PER_SITE`：每个站点最多爬取的链接数
- `MAX_TOTAL_ITEMS`：总爬取限制
- `SLEEP_BETWEEN_SITES`：站点间休眠时间
- `SLEEP_BETWEEN_LINKS`：链接间休眠时间
- `RETRY_TIMES`：重试次数
- `SUMMARY_MAX_LEN`：摘要最大长度

### send_dingtalk.py 配置

在 `send_dingtalk.py` 文件中，需要修改：

- `DINGTALK_WEBHOOK`：钉钉机器人的Webhook URL

## 故障排除

### 1. 爬虫失败

- 检查网络连接
- 检查网站是否可访问
- 查看错误日志
- 尝试增加重试次数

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

## 上线准备

### 1. 测试环境验证

- 确保在测试环境中运行正常
- 验证所有功能都能正常工作
- 检查日志输出是否正常

### 2. 正式环境部署

- 复制项目文件到正式环境
- 安装所有依赖
- 配置钉钉机器人
- 设置定时任务
- 测试运行

### 3. 监控与维护

- 定期检查日志文件
- 监控爬虫和发送功能
- 及时更新网站列表和关键词
- 定期备份数据

## 扩展建议

- **添加更多数据源**：增加更多知识产权相关网站
- **增强分类功能**：使用机器学习模型提高分类准确性
- **添加数据分析**：统计分析知识产权趋势
- **支持更多通知渠道**：如邮件、企业微信等
- **添加用户界面**：提供Web界面管理爬虫和查看结果

## 注意事项

- 遵守网站的robots.txt规则
- 不要过度请求，避免被网站封禁
- 定期更新User-Agent
- 注意保护钉钉机器人的Webhook URL
- 确保服务器时间准确，避免定时任务执行错误

## 许可证

本项目采用 MIT 许可证。
