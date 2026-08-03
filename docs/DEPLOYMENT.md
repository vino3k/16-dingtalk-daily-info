# 正式环境部署指南

**版本**: v1.2.0
**日期**: 2026-08-03
**作者**: 项目团队
**适用对象**: 运维工程师 / 系统管理员

---

## 一、部署概述

### 1.1 部署目标

将 v1.2.0（含 Flask 管理后台）部署到正式服务器，保留服务器现有定制代码和数据。

### 1.2 关键约束

| 约束 | 说明 |
|------|------|
| 服务器已有定制代码 | 不可全量覆盖项目目录 |
| 仅内网访问 | 不需要 HTTPS、不需要公网域名 |
| 需要迁移现有数据 | 保留 `config.json`、`.env`、所有数据卷 |
| 部署方式 | Docker Compose |
| 外部网络 | 已有 `biz-net` 外部网络 |

### 1.3 服务器环境

| 项目 | 详情 |
|------|------|
| 服务器 IP | `192.168.2.27` |
| SSH 用户 | `vino` |
| SSH 端口 | 22 |
| 项目目录 | `/data/16-dingtalk-daily-info` |
| 外部网络 | `biz-net` |
| Git 远程 | `ssh://vino@192.168.2.27:22/data/git-share/16-dingtalk-daily-info.git` |

---

## 二、文件更新策略

### 2.1 文件分类表

| 文件/目录 | 策略 | 原因 |
|----------|------|------|
| `admin/` | ✅ 完全覆盖 | 新功能模块，服务器无定制 |
| `tests/` | ✅ 完全覆盖 | 测试文件，服务器无定制 |
| `requirements.txt` | ✅ 完全覆盖 | 依赖统一管理 |
| `config.example.json` | ✅ 完全覆盖 | 模板文件 |
| `config.readme.md` | ✅ 完全覆盖 | 文档 |
| `CHANGELOG.md` | ✅ 完全覆盖 | 变更日志 |
| `README.md` | ✅ 完全覆盖 | 文档 |
| `Dockerfile` | ⚠️ 选择性更新 | 仅同步 CMD 行 |
| `docker-compose.yml` | ⚠️ 合并更新 | 保留外部网络和 volumes |
| `config.json` | ❌ 不覆盖 | 含敏感信息（钉钉 Webhook 等） |
| `simple_scraper.py` | ❌ 不覆盖 | 可能有服务器定制 |
| `schedule_task_simple.py` | ❌ 不覆盖 | 可能有服务器定制 |
| `.env` | ❌ 不覆盖 | 环境变量 |
| `files/` | ❌ 不覆盖 | 数据目录 |
| `logs/` | ❌ 不覆盖 | 日志目录 |

### 2.2 配置文件结构

部署完成后，`config.json` 顶层应包含 `admin` 配置节：

```json
{
  "app": {...},
  "spider": {...},
  "headers": {...},
  "sites": {...},
  "dingtalk": {...},
  "admin": {                    // ← 新增
    "enabled": true,
    "host": "0.0.0.0",
    "port": 8080,
    "debug": false
  }
}
```

---

## 三、部署步骤

### Step 1: 本地推送新代码到 Git

在本地 Windows PowerShell 中执行：

```powershell
cd "e:\00.AIGC\16-dingtalk-daily-info"

# 查看待推送的提交
git log --oneline origin/master..HEAD

# 推送到远程
git push origin master
```

**预期输出**：

```
Enumerating objects: ...
Counting objects: 100% (...)
Writing objects: 100% (...)
remote: ...
To ssh://vino@192.168.2.27:22/data/git-share/16-dingtalk-daily-info.git
   abc123..def456  master -> master
```

**如果推送失败**：

```bash
# 检查远程地址
git remote -v

# 如需修复
git remote set-url origin ssh://vino@192.168.2.27:22/data/git-share/16-dingtalk-daily-info.git

# 强制推送（仅在确认本地最新时）
git push -f origin master
```

### Step 2: SSH 登录到服务器

```bash
ssh vino@192.168.2.27
```

### Step 3: 备份服务器数据（重要！）

```bash
# 进入项目目录
cd /data/16-dingtalk-daily-info

# 1. 备份关键文件
tar -czf backup_$(date +%Y%m%d_%H%M%S).tar.gz \
  config.json .env docker-compose.yml Dockerfile

# 2. 备份当前代码（保留服务器定制）
cp -r code/16-dingtalk-daily-info code_backup_$(date +%Y%m%d_%H%M%S)

# 3. 验证备份
ls -la *.tar.gz
ls -la code_backup_*/
```

**预期输出**：

```
-rw-r--r--  1 vino vino  12K Aug  3 16:30 backup_20260803_163000.tar.gz
drwxr-xr-x  8 vino vino 4.0K Aug  3 16:30 code_backup_20260803_163000/
```

### Step 4: 选择性更新代码

⚠️ **不要执行 `git pull`！** 会覆盖服务器定制代码。

```bash
# 4.1 拉取新代码到临时目录
cd /tmp
rm -rf new_version
git clone ssh://vino@192.168.2.27:22/data/git-share/16-dingtalk-daily-info.git new_version
cd new_version
git checkout master

# 4.2 复制新增模块到服务器项目
cd /data/16-dingtalk-daily-info

# 复制 admin 模块
cp -r /tmp/new_version/admin/ code/16-dingtalk-daily-info/

# 复制 tests 目录
cp -r /tmp/new_version/tests/ code/16-dingtalk-daily-info/

# 复制 requirements.txt
cp /tmp/new_version/requirements.txt code/16-dingtalk-daily-info/

# 4.3 复制文档（可选）
cp /tmp/new_version/CHANGELOG.md code/16-dingtalk-daily-info/
cp /tmp/new_version/README.md code/16-dingtalk-daily-info/

# 4.4 验证文件已复制
ls code/16-dingtalk-daily-info/admin/
ls code/16-dingtalk-daily-info/tests/
```

**预期看到 admin/ 目录包含**：

```
__init__.py
app.py
config_editor.py
crawler_runner.py
routes.py
site_tester.py
status_monitor.py
static/
templates/
```

### Step 5: 更新 Dockerfile

```bash
# 5.1 查看差异
diff /tmp/new_version/Dockerfile code/16-dingtalk-daily-info/Dockerfile
```

如果仅 CMD 行不同（`schedule_task_simple.py` → `admin/app.py`），可直接替换：

```bash
# 5.2 替换 CMD 行
sed -i 's|CMD \["python", "schedule_task_simple.py"\]|CMD ["python", "admin/app.py"]|' \
  code/16-dingtalk-daily-info/Dockerfile

# 5.3 验证修改
grep CMD code/16-dingtalk-daily-info/Dockerfile
```

**预期输出**：

```
CMD ["python", "admin/app.py"]
```

如果服务器 Dockerfile 还有其他定制，请手动合并修改：

```bash
nano code/16-dingtalk-daily-info/Dockerfile
```

**完整 Dockerfile 应包含**：

```dockerfile
FROM python:3.11-slim

# 设置时区为东八区
ENV TZ=Asia/Shanghai
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p 00_new_data 01_old_data/01_first_level 01_old_data/02_second_level 01_old_data/03_third_level attachments data logs

# 关键：使用 admin/app.py 启动（包含 Flask 管理后台 + 调度器）
CMD ["python", "admin/app.py"]
```

### Step 6: 更新 docker-compose.yml

```bash
# 6.1 查看差异
diff /tmp/new_version/docker-compose.yml /data/16-dingtalk-daily-info/docker-compose.yml
```

手动合并（推荐使用 nano 或 vim）：

```bash
nano /data/16-dingtalk-daily-info/docker-compose.yml
```

**合并后的完整配置**（保留服务器外部网络，**不暴露 8080 端口**）：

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

    # 端口映射（通过 nginx 反代访问，不直接暴露端口）
    # 访问路径示例: http://<nginx-host>/16-dingtalk-daily-info/
    # nginx 配置见 "Nginx 反向代理配置" 章节
    # ports:
    #   - "8080:8080"

    # 环境变量配置
    env_file:
      - .env

    volumes:
      # 保留所有现有数据卷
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

**关键点**：
- ✅ 保留 `networks: biz-net`（服务器已有外部网络）
- ✅ **不暴露 8080 端口**（通过 nginx 反代访问）
- ✅ 保留所有 `volumes`（数据持久化）
- ✅ 保留 `env_file: .env`（环境变量）

### Step 7: 添加 admin 配置到 config.json

⚠️ **不能覆盖 config.json！** 手动添加 admin 节：

```bash
# 7.1 备份 config.json
cp config.json config.json.bak.$(date +%Y%m%d_%H%M%S)

# 7.2 添加 admin 配置节
python3 <<'EOF'
import json
from collections import OrderedDict

# 读取现有 config
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f, object_pairs_hook=OrderedDict)

# 检查是否已存在
if 'admin' in config:
    print("✓ admin 配置节已存在，跳过")
else:
    # 添加 admin 配置
    config['admin'] = OrderedDict([
        ("enabled", True),
        ("host", "0.0.0.0"),
        ("port", 8080),
        ("debug", False)
    ])

    # 写回（保留原顺序）
    with open('config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    print("✓ admin 配置节已添加")
EOF

# 7.3 验证
python3 -c "import json; print(json.dumps(json.load(open('config.json'))['admin'], indent=2, ensure_ascii=False))"
```

**预期输出**：

```json
{
  "enabled": true,
  "host": "0.0.0.0",
  "port": 8080,
  "debug": false
}
```

### Step 8: 重新构建并启动

```bash
# 8.1 停止旧容器（保留数据卷）
cd /data/16-dingtalk-daily-info
docker compose down

# 8.2 重新构建镜像
docker compose build --no-cache
```

**如果 pip install 慢或失败**：

```bash
# 使用国内镜像
docker compose build --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
```

```bash
# 8.3 启动容器
docker compose up -d

# 8.4 查看状态
docker compose ps
```

**预期输出**（容器内 Flask 监听 8080，但不映射到宿主机）：

```
NAME                      STATUS              PORTS
16-dingtalk-daily-info    Up 10 seconds
```

> 注：因使用 nginx 反代，容器**不暴露端口**到宿主机。所有外部访问通过 nginx 转发。

### Step 9: 验证部署

```bash
# 9.1 等待 Flask 完全启动（首次启动较慢）
sleep 30

# 9.2 查看启动日志
docker logs --tail 50 16-dingtalk-daily-info
```

**预期看到**：

```
✓ 管理后台启动: http://0.0.0.0:8080
✓ 文件清理任务执行完成
✓ 调度器启动成功
```

```bash
# 9.3 验证容器内 Flask 监听（通过 docker exec 进入容器查看）
docker exec 16-dingtalk-daily-info ss -tlnp | grep 8080
```

**预期输出**：

```
LISTEN  0  128  0.0.0.0:8080  0.0.0.0:*  users:(("python",pid=...))
```

```bash
# 9.4 从容器内部测试 API（绕过 nginx）
echo "=== 测试 1: 服务状态 ==="
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/status

echo -e "\n=== 测试 2: 网站列表 ==="
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/sites | head -c 200

echo -e "\n\n=== 测试 3: 白名单 ==="
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/whitelist | head -c 200

echo -e "\n\n=== 测试 4: 时间范围 ==="
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/time-range
```

**预期返回**：

```json
{"data":{"container_running":true,...},"success":true}
```

### Step 10: 验证数据完整性

```bash
# 10.1 检查新数据
echo "=== 00_new_data 文件数 ==="
ls files/16-dingtalk-daily-info/00_new_data/ | wc -l

echo -e "\n=== 00_new_data 最近文件 ==="
ls -lt files/16-dingtalk-daily-info/00_new_data/ | head -5

# 10.2 检查归档数据
echo -e "\n=== 01_old_data 目录 ==="
du -sh files/16-dingtalk-daily-info/01_old_data/*/

# 10.3 检查附件
echo -e "\n=== 附件总大小 ==="
du -sh files/16-dingtalk-daily-info/attachments/

# 10.4 检查日志
echo -e "\n=== 最近日志 ==="
ls -lt logs/16-dingtalk-daily-info/ | head -5
```

**预期**：

- 00_new_data 文件数：≥ 1（包含历史爬取数据）
- 01_old_data：包含三个级别子目录
- attachments：显示文件大小
- 日志：看到最近的 scraper.log

```bash
# 10.5 验证爬虫仍在工作
echo "=== 容器内最近日志 ==="
docker logs 16-dingtalk-daily-info 2>&1 | grep -iE "error|exception" | tail -5

echo -e "\n=== 爬虫调度日志 ==="
docker exec 16-dingtalk-daily-info tail -20 /app/logs/schedule_task.log 2>/dev/null
```

### Step 11: 配置 Nginx 反向代理

⚠️ **重要**：本项目使用 nginx 反代统一管理所有 Web 服务，**不直接暴露 8080 端口**。

#### 11.1 确认 nginx 容器在 `biz-net` 网络中

```bash
# 在 nginx 服务器上执行
docker network inspect biz-net | grep -A 5 nginx
```

如 nginx 容器未加入 `biz-net` 网络：

```bash
docker network connect biz-net <nginx-container-name>
```

#### 11.2 修改 nginx 配置文件

在 nginx 配置文件（如 `/data/program/nginx/conf/default.conf`）的 `server` 块中添加：

```nginx
# 知识产权资讯爬虫 - 管理后台
location /16-dingtalk-daily-info/ {
    proxy_pass http://16-dingtalk-daily-info:8080/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-Prefix /16-dingtalk-daily-info;
    
    proxy_connect_timeout 60s;
    proxy_read_timeout 300s;
}
```

**配置说明**：

| 配置项 | 作用 |
|--------|------|
| `location /16-dingtalk-daily-info/` | URL 路径前缀 |
| `proxy_pass http://16-dingtalk-daily-info:8080/;` | 反代到 Flask 容器（末尾 `/` 用于剥离路径前缀） |
| `proxy_set_header X-Forwarded-Prefix` | 告知 Flask 当前请求的路径前缀 |

#### 11.3 重载 nginx 配置

```bash
# 测试配置语法
docker exec <nginx-container> nginx -t

# 重载配置
docker exec <nginx-container> nginx -s reload

# 或重启 nginx 容器
docker restart <nginx-container>
```

#### 11.4 验证反代

```bash
# 从服务器内部测试
curl -I http://localhost/16-dingtalk-daily-info/

# 预期响应：HTTP/1.1 200 OK

# 测试 API
curl -s http://localhost/16-dingtalk-daily-info/api/status

# 预期响应：{"data":{...},"success":true}
```

#### 11.5 防火墙（可选）

如服务器有外部防火墙，确保 nginx 监听的 80 端口可访问：

```bash
# firewalld
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --reload

# ufw
sudo ufw allow 80/tcp
```

### Step 12: 通知用户

部署完成后，通过企业微信/钉钉/邮件通知团队：

```
【系统通知】知识产权资讯爬虫已升级到 v1.2.0

✨ 新增功能：
- Web 管理后台（通过 nginx 反代访问）
- 访问地址: http://192.168.2.27/16-dingtalk-daily-info/
- 功能：网站管理、URL测试、白名单、时间范围、立即执行、状态监控、爬取结果

⚠️ 注意事项：
- 仅内网访问，请勿外网暴露
- 首次访问可能需要 30 秒加载
- 如有问题联系: [运维负责人]
```

---

## 四、访问管理后台

### 4.1 通过 nginx 反代访问

部署完成后，在**内网任意一台电脑**上打开浏览器：

```
http://192.168.2.27/16-dingtalk-daily-info/
```

**访问路径说明**：

| 访问 URL | 实际后端 | 说明 |
|---------|---------|------|
| `http://192.168.2.27/16-dingtalk-daily-info/` | `http://16-dingtalk-daily-info:8080/` | nginx 剥离路径前缀后转发到 Flask |
| `http://192.168.2.27/16-dingtalk-daily-info/api/sites` | `http://16-dingtalk-daily-info:8080/api/sites` | API 端点同理 |

### 4.2 直接访问（不推荐，仅调试用）

如需在服务器上直接调试，可绕过 nginx：

```bash
# SSH 隧道转发
ssh -L 8080:16-dingtalk-daily-info:8080 vino@192.168.2.27

# 浏览器访问
# http://localhost:8080
```

或在容器内部直接访问：

```bash
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/status
```

### 4.3 9 个功能

1. **网站管理** - 增删改查网站配置
2. **URL 测试** - 验证网站可爬取性
3. **白名单** - 域名白名单维护
4. **时间范围** - 24 小时爬取窗口
5. **立即执行** - 手动触发爬取
6. **系统状态** - 服务运行状态
7. **爬取结果** - 今日爬取的文章
8. **状态栏** - 顶部实时显示（每 30 秒刷新）
9. **配置保存** - 修改自动备份 config.json

### 4.4 首次访问提示

- 首次加载需要 10-30 秒（包含 CDN 资源）
- 如页面空白，按 F5 刷新
- 状态栏显示"运行中"表示正常
- 浏览器开发者工具 Network 面板可查看所有 API 请求

---

## 五、回滚方案

如果部署后出现严重问题，按以下步骤回滚：

### 5.1 快速回滚

```bash
cd /data/16-dingtalk-daily-info

# 1. 停止当前容器
docker compose down

# 2. 恢复代码
rm -rf code/16-dingtalk-daily-info
mv code_backup_YYYYMMDD_HHMMSS code/16-dingtalk-daily-info

# 3. 恢复 config.json
cp config.json.bak.YYYYMMDD_HHMMSS config.json

# 4. 重新构建启动
docker compose up -d --build

# 5. 验证
sleep 30
docker ps
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/status
```

### 5.2 完全回滚（含数据）

```bash
# 1. 停止并删除容器
cd /data/16-dingtalk-daily-info
docker compose down

# 2. 删除当前代码
rm -rf code/16-dingtalk-daily-info

# 3. 解压完整备份
tar -xzf backup_YYYYMMDD_HHMMSS.tar.gz

# 4. 恢复数据（如有 data 备份）
# （files/ 目录一般不需要回滚，数据卷独立）

# 5. 重新启动
docker compose up -d --build
```

### 5.3 紧急禁用管理后台

如只需禁用管理后台（保留爬虫运行）：

```bash
# 编辑 config.json
python3 <<'EOF'
import json
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)
config['admin']['enabled'] = False
with open('config.json', 'w', encoding='utf-8') as f:
    json.dump(config, f, ensure_ascii=False, indent=2)
EOF

# 重启容器
docker compose restart
```

---

## 六、常见问题排查

### Q1: git push 失败

**症状**：`Permission denied` 或 `Host key verification failed`

**解决**：

```bash
# 1. 测试 SSH 连接
ssh -T vino@192.168.2.27

# 2. 如提示"无法建立主机密钥"，按提示添加
ssh-keyscan -H 192.168.2.27 >> ~/.ssh/known_hosts

# 3. 重新推送
git push origin master
```

### Q2: 容器内 8080 端口被占用

**症状**：Flask 启动失败，日志显示 `bind: address already in use`

**原因**：本项目不暴露宿主机端口，**仅在容器内部监听 8080**。如出现冲突，说明容器内其他进程占用了 8080。

**解决**：

```bash
# 1. 进入容器查看占用
docker exec 16-dingtalk-daily-info ss -tlnp | grep 8080

# 2. 找到占用进程
docker exec 16-dingtalk-daily-info ps aux | grep python

# 3. 如需修改 Flask 端口（如 8080 冲突），改 config.json：
nano config.json
# 修改:
#   "admin": { "port": 9080 }
# 然后重启容器
docker compose restart

# 同时更新 nginx 配置中的 proxy_pass 端口
```

### Q3: Flask 启动后立即退出

**症状**：`docker ps` 看不到容器

**解决**：

```bash
# 查看完整日志
docker logs 16-dingtalk-daily-info

# 常见原因：
# 1. config.json 格式错误 - 使用 python -m json.tool 验证
# 2. admin 配置缺失 - 检查 config.json
# 3. 依赖包未安装 - 重新 docker compose build --no-cache
# 4. 容器内 8080 端口冲突 - 见 Q2
```

### Q4: 通过 nginx 无法访问管理后台

**症状**：浏览器访问 `http://192.168.2.27/16-dingtalk-daily-info/` 出现 502/404/超时

**解决**：

```bash
# 1. 容器内先验证 Flask 是否正常（绕过 nginx）
docker exec 16-dingtalk-daily-info curl -s http://localhost:8080/api/status

# 2. 检查 nginx 容器是否在 biz-net 网络中
docker network inspect biz-net | grep -A 3 nginx

# 3. 如 nginx 容器不在该网络，连接：
docker network connect biz-net <nginx-container-name>

# 4. 验证 nginx 配置语法
docker exec <nginx-container> nginx -t

# 5. 重载 nginx
docker exec <nginx-container> nginx -s reload

# 6. 测试反代
curl -I http://localhost/16-dingtalk-daily-info/

# 7. 查看 nginx 错误日志
docker exec <nginx-container> tail -50 /var/log/nginx/error.log
```

### Q5: 数据迁移后发现文件丢失

**解决**：

```bash
# 1. 检查数据卷挂载
docker inspect 16-dingtalk-daily-info | grep -A 10 Mounts

# 2. 进入容器查看
docker exec 16-dingtalk-daily-info ls /app/00_new_data/ | head

# 3. 检查宿主机目录
ls files/16-dingtalk-daily-info/00_new_data/ | head
```

### Q6: 白名单显示为空

**解决**：参考 v1.2.0 已知问题修复（已包含在本次部署中）

如部署后仍出现：

```bash
# 1. 进入容器
docker exec -it 16-dingtalk-daily-info bash

# 2. 查看 config.json
cat /app/config.json | python3 -c "import json,sys; c=json.load(sys.stdin); print(c.get('spider',{}).get('allowed_domains', 'NOT FOUND'))"

# 3. 如果 NOT FOUND，说明 config.json 没有 allowed_domains
#    在宿主机执行：
#    python3 -c "
#    import json
#    c = json.load(open('config.json', encoding='utf-8'))
#    c['spider']['allowed_domains'] = ['www.cnipa.gov.cn', ...]
#    json.dump(c, open('config.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
#    "
#    docker restart 16-dingtalk-daily-info
```

### Q7: 管理后台加载缓慢

**解决**：

```bash
# 1. 检查 CDN 资源
# 浏览器 F12 → Network → 查看 jsdelivr.net 加载情况

# 2. 如公司内网无法访问 jsdelivr
# 方案 A: 修改 admin/templates/index.html，将 CDN 换为本地路径
# 方案 B: 部署到有公网的服务器，使用本地 CDN 缓存
# 方案 C: 改为 unpkg.com 备用
```

### Q8: 性能问题（CPU/内存占用高）

**解决**：

```bash
# 1. 查看资源占用
docker stats 16-dingtalk-daily-info

# 2. 调整资源限制（docker-compose.yml）
nano docker-compose.yml
# 修改:
#   limits:
#     cpus: "1.0"      # 从 0.5 提升
#     memory: "1024M"  # 从 512M 提升

# 3. 重启
docker compose up -d
```

---

## 七、部署检查清单

### 7.1 部署前

- [ ] 本地代码已提交到 Git
- [ ] 远程 Git 仓库可访问
- [ ] 服务器 SSH 可登录
- [ ] 确认服务器有足够磁盘空间（≥ 5GB）
- [ ] 确认 nginx 服务器可访问，且 nginx 容器在 `biz-net` 网络中

### 7.2 部署中

- [ ] 已备份服务器数据（tar.gz + code_backup/）
- [ ] admin/ 目录已复制到 code/16-dingtalk-daily-info/
- [ ] tests/ 目录已复制
- [ ] requirements.txt 已更新
- [ ] Dockerfile CMD 已修改为 `admin/app.py`
- [ ] docker-compose.yml **不暴露 8080 端口**（仅保留注释）
- [ ] config.json 已添加 admin 配置节
- [ ] nginx 已添加 `location /16-dingtalk-daily-info/` 配置
- [ ] nginx 配置重载成功

### 7.3 部署后

- [ ] 容器状态为 `Up`
- [ ] 容器内 Flask 监听 8080 正常（`docker exec ... ss -tlnp | grep 8080`）
- [ ] 容器内 `/api/status` 返回 200
- [ ] 容器内 `/api/whitelist` 返回域名列表
- [ ] 容器内 `/api/sites` 返回网站配置
- [ ] nginx 访问 `http://192.168.2.27/16-dingtalk-daily-info/` 返回 200
- [ ] 浏览器可访问 http://192.168.2.27/16-dingtalk-daily-info/
- [ ] 00_new_data 数据完整
- [ ] 01_old_data 数据完整
- [ ] attachments 数据完整
- [ ] 爬虫调度器正常运行
- [ ] 日志正常写入
- [ ] 已通知团队新版本上线

---

## 八、升级和回滚流程图

```
┌─────────────────────────────────────────────────────────────┐
│                     部署流程图                                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
            ┌──────────────────────────┐
            │ Step 1: 本地 git push    │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 2: SSH 登录服务器    │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 3: 备份数据（重要）   │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 4-7: 选择性更新代码   │
            │ (admin/ tests/ Dockerfile│
            │  compose admin config)   │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 8: docker build     │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 9: docker up -d     │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 10-11: 验证+防火墙   │
            └──────────┬───────────────┘
                       │
                       ▼
            ┌──────────────────────────┐
            │ Step 12: 通知团队        │
            └──────────┬───────────────┘
                       │
                       ▼
                  ┌─────────┐
                  │ 完成 ✓  │
                  └─────────┘

如遇问题 → 见第五章"回滚方案"
```

---

## 九、附录

### 9.1 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v1.2.0 | 2026-08-03 | 新增 Flask 管理后台、9 个核心功能 |

### 9.2 相关文档

- 设计文档: [2026-08-03-admin-panel-design.md](file:///e:/00.AIGC/16-dingtalk-daily-info/docs/superpowers/specs/2026-08-03-admin-panel-design.md)
- 实施计划: [2026-08-03-admin-panel.md](file:///e:/00/AIGC/16-dingtalk-daily-info/docs/superpowers/plans/2026-08-03-admin-panel.md)
- CHANGELOG: [CHANGELOG.md](file:///e:/00.AIGC/16-dingtalk-daily-info/CHANGELOG.md)
- README: [README.md](file:///e:/00.AIGC/16-dingtalk-daily-info/README.md)

### 9.3 联系信息

| 角色 | 联系人 | 联系方式 |
|------|-------|---------|
| 项目负责人 | - | - |
| 运维负责人 | - | - |
| 开发负责人 | - | - |

---

**文档结束**
