#Requires -Version 5.1
<#
.SYNOPSIS
    本地 Docker 一键启动脚本：构建并后台运行 16-dingtalk-daily-info 容器。
.DESCRIPTION
    1. 自动创建宿主机挂载目录
    2. 通过 NTFS 目录联接 (mklink /J) 兼容 docker-compose.yml 中的
       build: ./code/16-dingtalk-daily-info 路径（Dockerfile 实际位于项目根）
    3. 创建/复用外部网络 biz-net
    4. 强制重建镜像（--no-cache）以保证使用当前工作区最新代码
    5. 后台启动容器并打印状态与最近日志
.PARAMETER ServiceName
    容器服务名，默认 16-dingtalk-daily-info
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\start_local.ps1
.NOTES
    依赖：Docker Desktop 已启动且 docker CLI 在 PATH 中。
#>

[CmdletBinding()]
param(
    [string]$ServiceName = '16-dingtalk-daily-info',
    [string]$ComposeFile = '.\docker-compose.yml'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path -Path $PSScriptRoot).Path
Set-Location -LiteralPath $ProjectRoot

function Write-Step($msg) { Write-Host "`n>>> $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "    [OK] $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "    [WARN] $msg" -ForegroundColor Yellow }
function Write-Err($msg)  { Write-Host "    [ERR] $msg" -ForegroundColor Red }

# ---------- 0. 前置检查 ----------
Write-Step "检查 Docker 环境"
$DockerExe = $null
$dockerCandidates = @(
    (Get-Command docker -ErrorAction SilentlyContinue).Source,
    (Get-Command docker.exe -ErrorAction SilentlyContinue).Source,
    'C:\Program Files\Docker\Docker\resources\bin\docker.exe',
    "$env:ProgramFiles\Docker\Docker\resources\bin\docker.exe",
    "$env:ProgramW6432\Docker\Docker\resources\bin\docker.exe"
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1

if ($dockerCandidates) {
    $DockerExe = (Resolve-Path -LiteralPath $dockerCandidates).Path
}

if (-not $DockerExe) {
    Write-Err "未检测到 docker 可执行文件，请先启动 Docker Desktop。"
    exit 1
}
Write-Ok ("使用 docker: " + $DockerExe)

# 临时把 docker 所在目录加入 PATH，让 compose 子命令能正常解析
$env:Path = "$(Split-Path -Parent $DockerExe);$env:Path"

if (-not (Test-Path -LiteralPath $ComposeFile)) {
    Write-Err "未找到 $ComposeFile，请确认在项目根目录执行本脚本。"
    exit 1
}

# ---------- 1. 准备挂载目录 ----------
Write-Step "创建宿主机挂载目录"
$mountPaths = @(
    '.\files\16-dingtalk-daily-info\00_new_data',
    '.\files\16-dingtalk-daily-info\01_old_data\01_first_level',
    '.\files\16-dingtalk-daily-info\01_old_data\02_second_level',
    '.\files\16-dingtalk-daily-info\01_old_data\03_third_level',
    '.\files\16-dingtalk-daily-info\attachments',
    '.\files\16-dingtalk-daily-info\data',
    '.\logs\16-dingtalk-daily-info'
)
foreach ($p in $mountPaths) {
    New-Item -ItemType Directory -Force -Path $p | Out-Null
    Write-Ok "已就绪: $p"
}

# ---------- 2. 创建目录联接，兼容 compose 中的 ./code/16-dingtalk-daily-info ----------
Write-Step "创建/复用目录联接 code\16-dingtalk-daily-info -> 项目根"
$linkPath = Join-Path $ProjectRoot 'code\16-dingtalk-daily-info'

if (Test-Path -LiteralPath $linkPath) {
    $item = Get-Item -LiteralPath $linkPath -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        Write-Ok "目录联接已存在: $linkPath"
    } elseif ($item.PSIsContainer) {
        Write-Warn "$linkPath 已是普通目录（不是联接）。compose 仍会使用该目录；若与项目根文件冲突，请改为 mklink 形式。"
    } else {
        Write-Err "$linkPath 存在但不是目录，无法继续。"
        exit 1
    }
} else {
    New-Item -ItemType Junction -Path $linkPath -Target $ProjectRoot | Out-Null
    Write-Ok "已创建联接: $linkPath -> $ProjectRoot"
}

# ---------- 3. 外部网络 ----------
Write-Step "确保外部网络 biz-net 存在"
$existing = & docker network ls --filter name=biz-net --format '{{.Name}}' 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Err "查询网络失败: $existing"
    exit 1
}
if ($existing -match '^biz-net$') {
    Write-Ok "biz-net 已存在"
} else {
    & docker network create biz-net | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Ok "已创建 biz-net" } else { Write-Err "创建 biz-net 失败"; exit 1 }
}

# ---------- 4. 停旧容器 + 重建镜像 ----------
Write-Step "停止并移除旧容器（如有）"
& docker compose -f $ComposeFile down --remove-orphans
if ($LASTEXITCODE -ne 0) { Write-Warn "down 步骤返回非零，继续尝试构建" }

Write-Step "强制重建镜像（--no-cache，保证使用最新代码）"
& docker compose -f $ComposeFile build --no-cache $ServiceName
if ($LASTEXITCODE -ne 0) { Write-Err "构建失败，请查看上方 Docker 输出"; exit 1 }
Write-Ok "镜像构建完成"

# ---------- 5. 后台启动 ----------
Write-Step "后台启动服务"
& docker compose -f $ComposeFile up -d $ServiceName
if ($LASTEXITCODE -ne 0) { Write-Err "启动失败"; exit 1 }
Write-Ok "已发起 up -d"

# ---------- 6. 校验状态 ----------
Write-Step "容器状态"
& docker ps --filter "name=$ServiceName" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
if ($LASTEXITCODE -ne 0) { Write-Warn "docker ps 查询失败" }

Write-Step "最近日志（按 Ctrl+C 中断跟踪）"
Start-Sleep -Seconds 3
& docker logs --tail 80 $ServiceName
