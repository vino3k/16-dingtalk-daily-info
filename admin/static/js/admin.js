// 管理后台前端逻辑
// 自动检测当前 URL 的路径前缀（适配 nginx 反向代理）
// 例如：浏览器 URL = http://host/16-dingtalk-daily-info/
//       API_BASE = '/16-dingtalk-daily-info'
//       api('/api/sites') → fetch('/16-dingtalk-daily-info/api/sites')
const API_BASE = (() => {
    const path = window.location.pathname;
    // 查找 /admin/、/xx-dingtalk-daily-info/ 等应用前缀
    const match = path.match(/^(\/[^\/]+\/)/);
    return match ? match[1].replace(/\/$/, '') : '';
})();

// ===== 通用工具 =====
async function api(path, options = {}) {
    const response = await fetch(API_BASE + path, {
        headers: { 'Content-Type': 'application/json' },
        ...options
    });
    return await response.json();
}

function showAlert(message, type = 'info') {
    alert(`[${type.toUpperCase()}] ${message}`);
}

// ===== 状态栏 =====
async function refreshStatusBar() {
    try {
        const result = await api('/api/status');
        if (result.success) {
            const s = result.data;
            document.getElementById('statusInfo').textContent =
                `容器: ${s.container_running ? '✓' : '✗'} | ` +
                `调度器: ${s.scheduler_process_running ? '✓' : '✗'} | ` +
                `今日文章: ${s.total_articles_today} | ` +
                `上次爬取: ${s.last_crawl_time || '无'}`;
        }
    } catch (e) {
        document.getElementById('statusInfo').textContent = '状态获取失败';
    }
}

// ===== 网站管理 =====
let currentSites = {};

async function loadSites() {
    const result = await api('/api/sites');
    if (result.success) {
        currentSites = result.data;
        renderSites();
    } else {
        document.getElementById('sitesList').innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
    }
}

function renderSites() {
    const container = document.getElementById('sitesList');
    if (Object.keys(currentSites).length === 0) {
        container.innerHTML = '<p class="text-muted">暂无网站</p>';
        return;
    }

    let html = '<div class="list-group">';
    for (const [key, site] of Object.entries(currentSites)) {
        html += `
            <div class="list-group-item">
                <div class="d-flex justify-content-between align-items-center">
                    <h5>${site.name} <span class="badge bg-secondary">${key}</span></h5>
                    <div>
                        <button class="btn btn-sm btn-warning" onclick="editSite('${key}')">编辑</button>
                        <button class="btn btn-sm btn-info" onclick="showTestModal()">测试</button>
                        <button class="btn btn-sm btn-danger" onclick="deleteSite('${key}')">删除</button>
                    </div>
                </div>
                <ul class="mt-2">
                    ${site.categories.map(cat => `
                        <li>
                            <strong>${cat.name}</strong>:
                            <a href="${cat.url}" target="_blank">${cat.url}</a>
                            <button class="btn btn-sm btn-link" onclick="testSingleUrl('${cat.url}')">测试</button>
                        </li>
                    `).join('')}
                </ul>
            </div>
        `;
    }
    html += '</div>';
    container.innerHTML = html;
}

function showAddSiteModal() {
    document.getElementById('siteModalTitle').textContent = '新增网站';
    document.getElementById('siteKey').value = '';
    document.getElementById('siteKey').disabled = false;
    document.getElementById('siteName').value = '';
    document.getElementById('keyGroup').style.display = 'block';
    document.getElementById('categoriesList').innerHTML = '';
    addCategory();
    new bootstrap.Modal(document.getElementById('siteModal')).show();
}

function editSite(key) {
    const site = currentSites[key];
    document.getElementById('siteModalTitle').textContent = '编辑网站';
    document.getElementById('siteKey').value = key;
    document.getElementById('siteKey').disabled = true;
    document.getElementById('siteName').value = site.name;
    document.getElementById('keyGroup').style.display = 'none';
    document.getElementById('categoriesList').innerHTML = '';
    site.categories.forEach(cat => addCategory(cat.name, cat.url));
    new bootstrap.Modal(document.getElementById('siteModal')).show();
}

function addCategory(name = '', url = '') {
    const div = document.createElement('div');
    div.className = 'input-group mb-2';
    div.innerHTML = `
        <input type="text" class="form-control cat-name" placeholder="栏目名" value="${name}">
        <input type="text" class="form-control cat-url" placeholder="URL" value="${url}">
        <button class="btn btn-outline-danger" type="button" onclick="this.parentElement.remove()">删除</button>
    `;
    document.getElementById('categoriesList').appendChild(div);
}

async function saveSite() {
    const key = document.getElementById('siteKey').value.trim();
    const name = document.getElementById('siteName').value.trim();
    const categories = [];
    document.querySelectorAll('#categoriesList .input-group').forEach(group => {
        const catName = group.querySelector('.cat-name').value.trim();
        const catUrl = group.querySelector('.cat-url').value.trim();
        if (catName && catUrl) {
            categories.push({ name: catName, url: catUrl });
        }
    });

    if (!key || !name || categories.length === 0) {
        showAlert('请填写完整信息', 'warning');
        return;
    }

    const data = { name, categories };
    const isEdit = document.getElementById('siteKey').disabled;

    const result = isEdit
        ? await api(`/api/sites/${key}`, { method: 'PUT', body: JSON.stringify(data) })
        : await api('/api/sites', { method: 'POST', body: JSON.stringify({ key, ...data }) });

    if (result.success) {
        showAlert('保存成功');
        bootstrap.Modal.getInstance(document.getElementById('siteModal')).hide();
        await loadSites();
    } else {
        showAlert('保存失败: ' + result.error, 'error');
    }
}

async function deleteSite(key) {
    if (!confirm(`确定删除网站 "${key}" 吗？`)) return;
    const result = await api(`/api/sites/${key}`, { method: 'DELETE' });
    if (result.success) {
        showAlert('删除成功');
        await loadSites();
    } else {
        showAlert('删除失败: ' + result.error, 'error');
    }
}

// ===== URL 测试 =====
function showTestModal() {
    document.getElementById('testUrl').value = '';
    document.getElementById('testResult').innerHTML = '';
    new bootstrap.Modal(document.getElementById('testModal')).show();
}

function testSingleUrl(url) {
    document.getElementById('testUrl').value = url;
    showTestModal();
}

async function runTest() {
    const url = document.getElementById('testUrl').value.trim();
    if (!url) {
        showAlert('请输入 URL', 'warning');
        return;
    }

    document.getElementById('testResult').innerHTML = '<p>测试中...</p>';
    const result = await api('/api/test', { method: 'POST', body: JSON.stringify({ url }) });

    if (result.success) {
        const r = result.data;
        const status = r.is_simple_page ? '✅ 简单页面' : '⚠️ 复杂页面';
        const color = r.is_simple_page ? 'success' : 'warning';
        document.getElementById('testResult').innerHTML = `
            <div class="alert alert-${color}">
                <h6>${status}</h6>
                <ul class="mb-0">
                    <li>状态码: ${r.status_code || 'N/A'}</li>
                    <li>响应时间: ${r.response_time_ms} ms</li>
                    <li>内容大小: ${r.content_length} 字节</li>
                    <li>链接数: ${r.link_count}</li>
                    <li>是否动态: ${r.is_dynamic ? '是' : '否'}</li>
                    <li>标题: ${r.title || '(无)'}</li>
                    ${r.error ? `<li class="text-danger">错误: ${r.error}</li>` : ''}
                </ul>
            </div>
        `;
    } else {
        document.getElementById('testResult').innerHTML = `<div class="alert alert-danger">${result.error}</div>`;
    }
}

// ===== 白名单 =====
async function loadWhitelist() {
    const result = await api('/api/whitelist');
    if (result.success) {
        document.getElementById('whitelistText').value = result.data.join('\n');
    }
}

async function saveWhitelist() {
    const text = document.getElementById('whitelistText').value;
    const domains = text.split('\n').map(s => s.trim()).filter(s => s);
    const result = await api('/api/whitelist', { method: 'POST', body: JSON.stringify({ domains }) });
    if (result.success) {
        showAlert('保存成功');
    } else {
        showAlert('保存失败: ' + result.error, 'error');
    }
}

// ===== 时间范围 =====
async function loadTimeRange() {
    const result = await api('/api/time-range');
    if (result.success) {
        document.getElementById('timeRangeHours').value = result.data.hours;
    }
}

async function saveTimeRange() {
    const hours = parseInt(document.getElementById('timeRangeHours').value);
    const result = await api('/api/time-range', { method: 'POST', body: JSON.stringify({ hours }) });
    if (result.success) {
        showAlert('保存成功');
    } else {
        showAlert('保存失败: ' + result.error, 'error');
    }
}

// ===== 立即执行 =====
let currentTaskId = null;

async function startCrawl() {
    const result = await api('/api/crawl', { method: 'POST', body: JSON.stringify({}) });
    if (result.success) {
        currentTaskId = result.task_id;
        showAlert('爬取任务已启动: ' + currentTaskId);
        refreshCrawlStatus();
    } else {
        showAlert('启动失败: ' + result.error, 'error');
    }
}

async function refreshCrawlStatus() {
    if (!currentTaskId) {
        document.getElementById('crawlStatus').innerHTML = '<p class="text-muted">点击"开始爬取"启动任务</p>';
    } else {
        const result = await api(`/api/crawl/${currentTaskId}`);
        if (result.success) {
            const s = result.data;
            const badge = s.status === 'running' ? 'warning' : s.status === 'success' ? 'success' : 'secondary';
            document.getElementById('crawlStatus').innerHTML = `
                <div class="card">
                    <div class="card-body">
                        <h6>任务: ${s.task_id} <span class="badge bg-${badge}">${s.status}</span></h6>
                        <p class="mb-1">开始时间: ${s.started_at}</p>
                        <p class="mb-1">退出码: ${s.exit_code !== null ? s.exit_code : '运行中'}</p>
                        <details>
                            <summary>最近日志</summary>
                            <pre style="max-height: 200px; overflow-y: auto; background: #f5f5f5; padding: 10px;">${s.log_tail || '(无)'}</pre>
                        </details>
                    </div>
                </div>
            `;
        }
    }

    // 同时刷新结果
    loadResults();
}

async function loadResults() {
    const result = await api('/api/results?limit=20');
    if (result.success) {
        const articles = result.data;
        if (articles.length === 0) {
            document.getElementById('crawlResults').innerHTML = '<p class="text-muted">今日暂无爬取结果</p>';
            return;
        }
        let html = '<div class="list-group">';
        articles.forEach(a => {
            const badgeColor = a.category.includes('一级') ? 'danger' : a.category.includes('二级') ? 'warning' : 'info';
            html += `
                <div class="list-group-item">
                    <div class="d-flex justify-content-between">
                        <div>
                            <span class="badge bg-${badgeColor}">${a.category}</span>
                            <strong>${a.source}</strong>
                        </div>
                        <small>${a.created_at}</small>
                    </div>
                    <a href="${a.url}" target="_blank">${a.title}</a>
                </div>
            `;
        });
        html += '</div>';
        document.getElementById('crawlResults').innerHTML = html;
    }
}

// ===== 系统状态 =====
async function loadSystemStatus() {
    const result = await api('/api/status');
    if (result.success) {
        const s = result.data;
        document.getElementById('statusContent').innerHTML = `
            <table class="table">
                <tr><th>容器运行</th><td>${s.container_running ? '✅ 是' : '❌ 否'}</td></tr>
                <tr><th>调度器运行</th><td>${s.scheduler_process_running ? '✅ 是' : '❌ 否'}</td></tr>
                <tr><th>上次爬取时间</th><td>${s.last_crawl_time || '无'}</td></tr>
                <tr><th>今日文章数</th><td>${s.total_articles_today}</td></tr>
                <tr><th>日志文件大小</th><td>${s.log_file_size_kb} KB</td></tr>
                <tr><th>磁盘总量</th><td>${s.disk_usage.total_mb} MB</td></tr>
                <tr><th>磁盘已用</th><td>${s.disk_usage.used_mb} MB</td></tr>
                <tr><th>磁盘可用</th><td>${s.disk_usage.free_mb} MB</td></tr>
            </table>
        `;
    }
}

// ===== Tab 切换加载 =====
document.getElementById('mainTabs').addEventListener('shown.bs.tab', async (e) => {
    const target = e.target.getAttribute('href');
    if (target === '#tabSites') await loadSites();
    else if (target === '#tabWhitelist') await loadWhitelist();
    else if (target === '#tabTimeRange') await loadTimeRange();
    else if (target === '#tabCrawl') await refreshCrawlStatus();
    else if (target === '#tabStatus') await loadSystemStatus();
});

// ===== 初始化 =====
(async function init() {
    await refreshStatusBar();
    await loadSites();
    setInterval(refreshStatusBar, 30000);  // 每 30 秒刷新状态栏
})();
