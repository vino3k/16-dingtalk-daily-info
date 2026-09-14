// 管理后台前端逻辑（企业级重构版）
// 自动检测当前 URL 的路径前缀（适配 nginx 反向代理）
// 例如：浏览器 URL = http://host/16-dingtalk-daily-info/
//       API_BASE = '/16-dingtalk-daily-info'
//       api('/api/sites') → fetch('/16-dingtalk-daily-info/api/sites')

const API_BASE = (() => {
    const path = window.location.pathname;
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

// Toast 提示（替代 alert）
let toastTimer = null;
function showToast(message, type = 'info') {
    const el = document.getElementById('toast');
    if (!el) {
        alert(message);
        return;
    }
    el.className = 'toast toast-' + type + ' show';
    el.textContent = message;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
        el.classList.remove('show');
    }, 2500);
}

// 模态框控制（替代 bootstrap.Modal）
// 用 .show 类显示，用 .hidden + 移除 .show 隐藏
function openModal(id) {
    const modal = document.getElementById(id);
    if (modal) {
        modal.classList.remove('hidden');
        modal.classList.add('show');
    }
}

function closeModal(id) {
    const modal = document.getElementById(id);
    if (modal) {
        modal.classList.remove('show');
        modal.classList.add('hidden');
    }
}

// 关闭模态框的通用绑定（[data-close] 元素）
document.addEventListener('click', (e) => {
    if (e.target.matches('[data-close]')) {
        const modal = e.target.closest('.modal');
        if (modal) modal.classList.add('hidden');
    }
});

// 标签页切换（侧边栏菜单）
function switchTab(targetId) {
    // 切换 menu-title active
    document.querySelectorAll('.menu-title').forEach(el => el.classList.remove('active'));
    const activeMenu = document.querySelector('.menu-title[data-target="' + targetId + '"]');
    if (activeMenu) activeMenu.classList.add('active');

    // 切换 page 显示
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const targetPage = document.getElementById(targetId);
    if (targetPage) targetPage.classList.add('active');

    // 触发对应加载
    onTabShow(targetId);
}

document.querySelectorAll('.menu-title').forEach(el => {
    el.addEventListener('click', (e) => {
        e.preventDefault();
        switchTab(el.dataset.target);
    });
});

async function onTabShow(targetId) {
    if (targetId === 'tabSites') await loadSites();
    else if (targetId === 'tabWhitelist') await loadWhitelist();
    else if (targetId === 'tabTimeRange') {
        await loadTimeRange();
        await loadSchedule();
    }
    else if (targetId === 'tabCrawl') await refreshCrawlStatus();
    else if (targetId === 'tabStatus') await loadSystemStatus();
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
        document.getElementById('sitesList').innerHTML =
            `<div class="alert alert-danger">加载失败：${escapeHtml(result.error)}</div>`;
    }
}

function renderSites() {
    const container = document.getElementById('sitesList');
    const keys = Object.keys(currentSites);
    if (keys.length === 0) {
        container.innerHTML = '<div class="empty-state">暂无网站，点击右上角"新增网站"开始</div>';
        return;
    }

    let html = '';
    for (const key of keys) {
        const site = currentSites[key];
        html += `
            <div class="list-card">
                <div class="list-card-header">
                    <h3 class="list-card-title">${escapeHtml(site.name)}<span class="key-badge">${escapeHtml(key)}</span></h3>
                    <div class="list-card-actions">
                        <button class="btn btn-sm btn-secondary" onclick="editSite('${escapeAttr(key)}')">编辑</button>
                        <button class="btn btn-sm btn-info" onclick="showTestModal()">测试</button>
                        <button class="btn btn-sm btn-gray" onclick="deleteSite('${escapeAttr(key)}')">删除</button>
                    </div>
                </div>
                <ul class="category-list">
                    ${(site.categories || []).map(cat => `
                        <li>
                            <span class="category-name">${escapeHtml(cat.name)}</span>
                            <a href="${escapeAttr(cat.url)}" target="_blank" class="category-url">${escapeHtml(cat.url)}</a>
                            <button class="btn btn-sm btn-gray" onclick="testSingleUrl('${escapeAttr(cat.url)}')">测试</button>
                        </li>
                    `).join('')}
                </ul>
            </div>
        `;
    }
    container.innerHTML = html;
}

function escapeHtml(s) {
    if (s === null || s === undefined) return '';
    return String(s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function escapeAttr(s) {
    return escapeHtml(s);
}

function showAddSiteModal() {
    document.getElementById('siteModalTitle').textContent = '新增网站';
    document.getElementById('siteKey').value = '';
    document.getElementById('siteKey').disabled = false;
    document.getElementById('siteName').value = '';
    document.getElementById('keyGroup').style.display = 'block';
    document.getElementById('categoriesList').innerHTML = '';
    addCategory();
    openModal('siteModal');
}

function editSite(key) {
    const site = currentSites[key];
    if (!site) return;
    document.getElementById('siteModalTitle').textContent = '编辑网站';
    document.getElementById('siteKey').value = key;
    document.getElementById('siteKey').disabled = true;
    document.getElementById('siteName').value = site.name || '';
    document.getElementById('keyGroup').style.display = 'none';
    document.getElementById('categoriesList').innerHTML = '';
    (site.categories || []).forEach(cat => addCategory(cat.name, cat.url));
    openModal('siteModal');
}

function addCategory(name = '', url = '') {
    const div = document.createElement('div');
    div.className = 'category-input-row';
    div.innerHTML = `
        <input type="text" class="form-input cat-name" placeholder="栏目名" value="${escapeAttr(name)}">
        <input type="text" class="form-input cat-url" placeholder="URL" value="${escapeAttr(url)}">
        <button class="btn btn-sm btn-gray" type="button" onclick="this.parentElement.remove()">删除</button>
    `;
    document.getElementById('categoriesList').appendChild(div);
}

async function saveSite() {
    const key = document.getElementById('siteKey').value.trim();
    const name = document.getElementById('siteName').value.trim();
    const categories = [];
    document.querySelectorAll('#categoriesList .category-input-row').forEach(row => {
        const catName = row.querySelector('.cat-name').value.trim();
        const catUrl = row.querySelector('.cat-url').value.trim();
        if (catName && catUrl) {
            categories.push({ name: catName, url: catUrl });
        }
    });

    if (!key || !name || categories.length === 0) {
        showToast('请填写完整信息', 'warning');
        return;
    }

    const data = { name, categories };
    const isEdit = document.getElementById('siteKey').disabled;

    const result = isEdit
        ? await api(`/api/sites/${encodeURIComponent(key)}`, { method: 'PUT', body: JSON.stringify(data) })
        : await api('/api/sites', { method: 'POST', body: JSON.stringify({ key, ...data }) });

    if (result.success) {
        showToast('保存成功', 'success');
        closeModal('siteModal');
        await loadSites();
    } else {
        showToast('保存失败: ' + result.error, 'error');
    }
}

async function deleteSite(key) {
    if (!confirm(`确定删除网站 "${key}" 吗？`)) return;
    const result = await api(`/api/sites/${encodeURIComponent(key)}`, { method: 'DELETE' });
    if (result.success) {
        showToast('删除成功', 'success');
        await loadSites();
    } else {
        showToast('删除失败: ' + result.error, 'error');
    }
}

// ===== URL 测试 =====
function showTestModal() {
    document.getElementById('testUrl').value = '';
    document.getElementById('testResult').style.display = 'none';
    document.getElementById('testResult').innerHTML = '';
    openModal('testModal');
}

function testSingleUrl(url) {
    document.getElementById('testUrl').value = url;
    showTestModal();
}

async function runTest() {
    const url = document.getElementById('testUrl').value.trim();
    if (!url) {
        showToast('请输入 URL', 'warning');
        return;
    }

    const resultBox = document.getElementById('testResult');
    resultBox.style.display = 'block';
    resultBox.className = 'info-block';
    resultBox.innerHTML = '<p>测试中...</p>';

    const result = await api('/api/test', { method: 'POST', body: JSON.stringify({ url }) });

    if (result.success) {
        const r = result.data;
        const status = r.is_simple_page ? '✅ 简单页面' : '⚠️ 复杂页面';
        const alertClass = r.is_simple_page ? 'alert-success' : 'alert-warning';
        resultBox.className = 'alert ' + alertClass;
        resultBox.innerHTML = `
            <h4>${status}</h4>
            <ul style="margin: 8px 0 0 0; padding-left: 20px;">
                <li>状态码: ${r.status_code || 'N/A'}</li>
                <li>响应时间: ${r.response_time_ms} ms</li>
                <li>内容大小: ${r.content_length} 字节</li>
                <li>链接数: ${r.link_count}</li>
                <li>是否动态: ${r.is_dynamic ? '是' : '否'}</li>
                <li>标题: ${escapeHtml(r.title) || '(无)'}</li>
                ${r.error ? `<li class="text-danger">错误: ${escapeHtml(r.error)}</li>` : ''}
            </ul>
        `;
    } else {
        resultBox.className = 'alert alert-danger';
        resultBox.innerHTML = '测试失败：' + escapeHtml(result.error);
    }
}

// ===== 白名单 =====
async function loadWhitelist() {
    const result = await api('/api/whitelist');
    if (result.success) {
        document.getElementById('whitelistText').value = (result.data || []).join('\n');
    }
}

async function saveWhitelist() {
    const text = document.getElementById('whitelistText').value;
    const domains = text.split('\n').map(s => s.trim()).filter(s => s);
    const result = await api('/api/whitelist', {
        method: 'POST',
        body: JSON.stringify({ domains })
    });
    if (result.success) {
        showToast('保存成功', 'success');
    } else {
        showToast('保存失败: ' + result.error, 'error');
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
    if (isNaN(hours) || hours < 1) {
        showToast('请输入有效的小时数（≥1）', 'warning');
        return;
    }
    const result = await api('/api/time-range', {
        method: 'POST',
        body: JSON.stringify({ hours })
    });
    if (result.success) {
        showToast('保存成功', 'success');
    } else {
        showToast('保存失败: ' + result.error, 'error');
    }
}

// ===== 定时执行时间 =====
async function loadSchedule() {
    const result = await api('/api/schedule');
    if (result.success) {
        const s = result.data;
        document.getElementById('scheduleHour').value = s.execution_hour;
        document.getElementById('scheduleMinute').value = s.execution_minute;
    }
}

async function saveSchedule() {
    const hour = parseInt(document.getElementById('scheduleHour').value);
    const minute = parseInt(document.getElementById('scheduleMinute').value);
    if (isNaN(hour) || hour < 0 || hour > 23) {
        showToast('小时必须在 0-23 之间', 'warning');
        return;
    }
    if (isNaN(minute) || minute < 0 || minute > 59) {
        showToast('分钟必须在 0-59 之间', 'warning');
        return;
    }
    const result = await api('/api/schedule', {
        method: 'POST',
        body: JSON.stringify({ hour, minute })
    });
    if (result.success) {
        const hh = String(hour).padStart(2, '0');
        const mm = String(minute).padStart(2, '0');
        showToast('已设置每天 ' + hh + ':' + mm + ' 自动爬取', 'success');
    } else {
        showToast('保存失败: ' + result.error, 'error');
    }
}

// ===== 立即执行 =====
let currentTaskId = null;

async function startCrawl() {
    const result = await api('/api/crawl', { method: 'POST', body: JSON.stringify({}) });
    if (result.success) {
        currentTaskId = result.task_id;
        showToast('爬取任务已启动: ' + currentTaskId, 'success');
        await refreshCrawlStatus();
    } else {
        showToast('启动失败: ' + result.error, 'error');
    }
}

async function refreshCrawlStatus() {
    const statusBox = document.getElementById('crawlStatus');
    if (!currentTaskId) {
        statusBox.className = 'info-block';
        statusBox.innerHTML = '<p class="text-muted">点击"开始爬取"启动任务</p>';
    } else {
        const result = await api(`/api/crawl/${encodeURIComponent(currentTaskId)}`);
        if (result.success) {
            const s = result.data;
            const badge = s.status === 'running' ? 'warning' : s.status === 'success' ? 'success' : 'secondary';
            statusBox.className = 'task-status';
            statusBox.innerHTML = `
                <div class="task-meta">
                    <h4>任务: ${escapeHtml(s.task_id || '')}</h4>
                    <span class="level-badge level-${s.status === 'success' ? 3 : s.status === 'running' ? 2 : 1}">${escapeHtml(s.status || '')}</span>
                </div>
                <p class="task-info">开始时间: ${escapeHtml(s.started_at || '-')}</p>
                <p class="task-info">退出码: ${s.exit_code !== null ? s.exit_code : '运行中'}</p>
                <details>
                    <summary>最近日志</summary>
                    <pre>${escapeHtml(s.log_tail || '(无)')}</pre>
                </details>
            `;
        } else {
            statusBox.className = 'alert alert-danger';
            statusBox.innerHTML = '状态获取失败：' + escapeHtml(result.error);
        }
    }

    // 同时刷新结果
    await loadResults();
}

async function loadResults() {
    const tag = document.getElementById('resultTagFilter').value || '';
    const url = '/api/results?limit=50' + (tag ? '&tag=' + encodeURIComponent(tag) : '');
    const result = await api(url);
    if (result.success) {
        const articles = result.data || [];
        const counts = result.counts || {};
        const box = document.getElementById('crawlResults');
        const countBox = document.getElementById('resultCount');
        const total = articles.length;
        if (countBox) {
            const tagLabel = tag === 'nightly_crawl' ? '调度器自动'
                : tag === 'manual_crawl' ? '手动触发'
                : tag === 'retry_crawl' ? '失败重试'
                : '全部';
            countBox.textContent = `${tagLabel}：${total} 条  ·  总计 ${counts.all || 0}  ·  自动 ${counts.nightly_crawl || 0}  ·  手动 ${counts.manual_crawl || 0}`;
        }
        if (total === 0) {
            box.innerHTML = '<div class="empty-state">暂无爬取结果</div>';
            return;
        }
        let html = '';
        articles.forEach(a => {
            let level = 3;
            if (a.category && a.category.includes('一级')) level = 1;
            else if (a.category && a.category.includes('二级')) level = 2;

            // 来源标签：自动 / 手动 / 重试
            const tagBadges = [];
            const t = a.tags || '';
            if (t.includes('nightly_crawl')) tagBadges.push('<span class="tag-badge tag-auto">⏰ 自动</span>');
            if (t.includes('manual_crawl')) tagBadges.push('<span class="tag-badge tag-manual">🖱️ 手动</span>');
            if (t.includes('retry_crawl')) tagBadges.push('<span class="tag-badge tag-retry">🔁 重试</span>');
            const crawlCount = a.crawl_count && a.crawl_count > 1
                ? `<span class="tag-badge tag-count">×${a.crawl_count}</span>` : '';

            html += `
                <div class="list-card">
                    <div class="list-card-header">
                        <h3 class="list-card-title">
                            <span class="level-badge level-${level}">${escapeHtml(a.category || '')}</span>
                            ${tagBadges.join(' ')}
                            ${crawlCount}
                            ${escapeHtml(a.source || '')}
                        </h3>
                        <small class="text-muted">${escapeHtml(a.created_at || '')}</small>
                    </div>
                    <div class="list-card-body">
                        <a href="${escapeAttr(a.url)}" target="_blank" style="color: var(--color-primary); text-decoration: none;">${escapeHtml(a.title || '')}</a>
                    </div>
                </div>
            `;
        });
        box.innerHTML = html;
    }
}

// ===== 系统状态 =====
async function loadSystemStatus() {
    const result = await api('/api/status');
    if (result.success) {
        const s = result.data;
        document.getElementById('statusContent').innerHTML = `
            <table class="status-table">
                <tr><th>容器运行</th><td>${s.container_running ? '<span class="text-success">✅ 是</span>' : '<span class="text-danger">❌ 否</span>'}</td></tr>
                <tr><th>调度器运行</th><td>${s.scheduler_process_running ? '<span class="text-success">✅ 是</span>' : '<span class="text-danger">❌ 否</span>'}</td></tr>
                <tr><th>上次爬取时间</th><td>${escapeHtml(s.last_crawl_time) || '无'}</td></tr>
                <tr><th>今日文章数</th><td>${s.total_articles_today}</td></tr>
                <tr><th>日志文件大小</th><td>${s.log_file_size_kb} KB</td></tr>
                <tr><th>磁盘总量</th><td>${s.disk_usage.total_mb} MB</td></tr>
                <tr><th>磁盘已用</th><td>${s.disk_usage.used_mb} MB</td></tr>
                <tr><th>磁盘可用</th><td>${s.disk_usage.free_mb} MB</td></tr>
            </table>
        `;
    }
}

// ===== 事件绑定 =====
document.getElementById('btnAddSite').addEventListener('click', showAddSiteModal);
document.getElementById('btnAddCategory').addEventListener('click', () => addCategory());
document.getElementById('btnSaveSite').addEventListener('click', saveSite);
document.getElementById('btnRunTest').addEventListener('click', runTest);
document.getElementById('btnSaveWhitelist').addEventListener('click', saveWhitelist);
document.getElementById('btnSaveTimeRange').addEventListener('click', saveTimeRange);
document.getElementById('btnSaveSchedule').addEventListener('click', saveSchedule);
document.getElementById('btnStartCrawl').addEventListener('click', startCrawl);
document.getElementById('btnRefreshCrawl').addEventListener('click', refreshCrawlStatus);
document.getElementById('resultTagFilter').addEventListener('change', loadResults);

// ===== 初始化 =====
(async function init() {
    await refreshStatusBar();
    await loadSites();
    setInterval(refreshStatusBar, 30000);  // 每 30 秒刷新状态栏
})();
