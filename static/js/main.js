// 全局状态
const state = {
    products: [],
    page: 1,
    pageSize: 20,
    total: 0,
    keyword: '',
    category: '数码',  // 默认筛选数码分类
    sortBy: 'article_time',
    sortOrder: 'desc',
    loading: false,
    currentTab: 'products',
    monitors: [],
    alerts: [],
    unreadCount: 0
};

// DOM 元素
const elements = {
    // 通用
    tabBtns: document.querySelectorAll('.tab-btn'),
    alertBadge: document.getElementById('alert-badge'),
    // 商品页面
    productsPage: document.getElementById('products-page'),
    productsControls: document.getElementById('products-controls'),
    grid: document.getElementById('products-grid'),
    search: document.getElementById('search'),
    categorySelect: document.getElementById('category-select'),
    sortSelect: document.getElementById('sort-select'),
    refreshBtn: document.getElementById('refresh-btn'),
    loadMoreBtn: document.getElementById('load-more-btn'),
    totalCount: document.getElementById('total-count'),
    lastUpdate: document.getElementById('last-update'),
    // 监控页面
    monitorPage: document.getElementById('monitor-page'),
    monitorControls: document.getElementById('monitor-controls'),
    monitorKeyword: document.getElementById('monitor-keyword'),
    monitorMaxPrice: document.getElementById('monitor-max-price'),
    monitorPreferences: document.getElementById('monitor-preferences'),
    addMonitorBtn: document.getElementById('add-monitor-btn'),
    crawlMonitorBtn: document.getElementById('crawl-monitor-btn'),
    monitorList: document.getElementById('monitor-list'),
    alertsList: document.getElementById('alerts-list'),
    markAllReadBtn: document.getElementById('mark-all-read-btn'),
    clearAllBtn: document.getElementById('clear-all-btn'),
    // 设置页面
    settingsPage: document.getElementById('settings-page')
};

// API 调用
const api = {
    async getProducts(params) {
        const query = new URLSearchParams();
        for (const [key, value] of Object.entries(params)) {
            if (value !== undefined && value !== null && value !== '') {
                query.append(key, value);
            }
        }
        const response = await fetch(`/api/products?${query.toString()}`);
        if (!response.ok) throw new Error('Failed to fetch products');
        return response.json();
    },

    async startCrawler(maxPages = 5) {
        const response = await fetch(`/api/crawler/start?max_pages=${maxPages}`, { method: 'POST' });
        return response.json();
    },

    async getStats() {
        const response = await fetch('/api/stats');
        return response.json();
    },

    async getCrawlerStatus() {
        const response = await fetch('/api/crawler/status');
        return response.json();
    },

    // 监控相关 API
    async getMonitors() {
        const response = await fetch('/api/monitor/list');
        return response.json();
    },

    async addMonitor(keyword, maxPrice, preferences) {
        const params = new URLSearchParams({ keyword });
        if (maxPrice) params.append('max_price', maxPrice);
        if (preferences) params.append('preferences', preferences);
        const response = await fetch(`/api/monitor/add?${params.toString()}`, { method: 'POST' });
        return response.json();
    },

    async deleteMonitor(monitorId) {
        const response = await fetch(`/api/monitor/delete/${monitorId}`, { method: 'POST' });
        return response.json();
    },

    async toggleMonitor(monitorId) {
        const response = await fetch(`/api/monitor/toggle/${monitorId}`, { method: 'POST' });
        return response.json();
    },

    async getAlerts(unreadOnly = false) {
        const response = await fetch(`/api/monitor/alerts?unread_only=${unreadOnly}`);
        return response.json();
    },

    async markAlertRead(alertId) {
        const response = await fetch(`/api/monitor/alerts/read/${alertId}`, { method: 'POST' });
        return response.json();
    },

    async markGroupRead(groupId) {
        const response = await fetch(`/api/monitor/alerts/group/read/${groupId}`, { method: 'POST' });
        return response.json();
    },

    async markAllAlertsRead() {
        const response = await fetch('/api/monitor/alerts/read-all', { method: 'POST' });
        return response.json();
    },

    async clearAllAlerts() {
        const response = await fetch('/api/monitor/alerts/clear-all', { method: 'POST' });
        return response.json();
    },

    // 定向爬取
    async searchCrawl(keyword) {
        const response = await fetch(`/api/crawler/search?keyword=${encodeURIComponent(keyword)}`, { method: 'POST' });
        return response.json();
    },

    // 搜索日志相关 API
    async getSearchLogs(monitorId = null, limit = 50) {
        const params = new URLSearchParams({ limit });
        if (monitorId) params.append('monitor_id', monitorId);
        const response = await fetch(`/api/monitor/search-logs?${params.toString()}`);
        return response.json();
    },

    async getSearchLogDetail(logId) {
        const response = await fetch(`/api/monitor/search-logs/${logId}`);
        return response.json();
    },

    async getLatestSearchLog(monitorId) {
        const response = await fetch(`/api/monitor/search-logs/latest/${monitorId}`);
        return response.json();
    }
};

// 格式化时间
function formatTime(dateStr) {
    if (!dateStr) return '--';
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;

    if (diff < 3600000) {
        const minutes = Math.floor(diff / 60000);
        return `${minutes} 分钟前`;
    }
    if (diff < 86400000) {
        const hours = Math.floor(diff / 3600000);
        return `${hours} 小时前`;
    }
    if (diff < 604800000) {
        const days = Math.floor(diff / 86400000);
        return `${days} 天前`;
    }
    return date.toLocaleDateString('zh-CN', {
        month: 'numeric',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 渲染商品卡片
function renderProductCard(product) {
    const card = document.createElement('div');
    card.className = 'product-card';
    card.onclick = () => window.open(product.url, '_blank');

    const timeStr = formatTime(product.article_time);
    const defaultImg = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect fill="%23f0f0f0" width="100" height="100"/><text x="50" y="55" text-anchor="middle" fill="%23999" font-size="14">No Image</text></svg>';

    // 显示分类标签
    const categoryBadge = product.category ? `<span class="category-badge">${product.category}</span>` : '';

    card.innerHTML = `
        <div class="image-container">
            <img src="${product.pic_url || defaultImg}"
                 alt="${product.title}"
                 referrerpolicy="no-referrer"
                 onerror="this.src='${defaultImg}'">
            ${product.mall ? `<span class="mall-badge">${product.mall}</span>` : ''}
            ${categoryBadge}
        </div>
        <div class="content">
            <h3 class="title" title="${product.title}">${product.title}</h3>
            <div class="price">${product.price || '价格待定'}</div>
            <div class="meta">
                <div class="stats">
                    <span title="点值">&#x1F44D; ${product.voted}</span>
                    <span title="评论">&#x1F4AC; ${product.comments}</span>
                </div>
                <span class="time">${timeStr}</span>
            </div>
        </div>
    `;

    return card;
}

// 渲染加载占位符
function renderLoadingCards(count = 6) {
    let html = '';
    for (let i = 0; i < count; i++) {
        html += '<div class="loading-card"><div class="shimmer"></div></div>';
    }
    return html;
}

// 渲染空状态
function renderEmptyState() {
    return `
        <div class="empty-state">
            <h3>暂无数据</h3>
            <p>点击"刷新数据"按钮获取最新优惠信息</p>
        </div>
    `;
}

// 加载商品数据
async function loadProducts(append = false) {
    if (state.loading) return;
    state.loading = true;

    try {
        if (!append) {
            elements.grid.innerHTML = renderLoadingCards();
            state.page = 1;
        }

        const [sortBy, sortOrder] = elements.sortSelect.value.split('-');

        const data = await api.getProducts({
            page: state.page,
            page_size: state.pageSize,
            category: state.category || undefined,
            keyword: state.keyword || undefined,
            sort_by: sortBy,
            sort_order: sortOrder
        });

        state.total = data.total;
        elements.totalCount.textContent = `共 ${data.total} 条优惠`;

        if (!append) {
            elements.grid.innerHTML = '';
        }

        if (data.items.length === 0 && !append) {
            elements.grid.innerHTML = renderEmptyState();
        } else {
            data.items.forEach(product => {
                elements.grid.appendChild(renderProductCard(product));
            });
        }

        const hasMore = state.page * state.pageSize < state.total;
        elements.loadMoreBtn.style.display = hasMore ? 'inline-block' : 'none';

    } catch (error) {
        console.error('Failed to load products:', error);
        elements.grid.innerHTML = `
            <div class="empty-state">
                <h3>加载失败</h3>
                <p>请检查网络连接后重试</p>
            </div>
        `;
    } finally {
        state.loading = false;
    }
}

// 加载统计信息
async function loadStats() {
    try {
        const stats = await api.getStats();
        if (stats.last_update) {
            elements.lastUpdate.textContent = `最后更新: ${formatTime(stats.last_update)}`;
        }
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

// 刷新爬虫数据
async function refreshData() {
    elements.refreshBtn.disabled = true;
    elements.refreshBtn.textContent = '正在刷新...';

    try {
        const result = await api.startCrawler(5);

        if (result.success) {
            const checkStatus = async () => {
                const status = await api.getCrawlerStatus();
                if (status.is_running) {
                    elements.refreshBtn.textContent = '爬取中...';
                    setTimeout(checkStatus, 3000);
                } else {
                    elements.refreshBtn.disabled = false;
                    elements.refreshBtn.textContent = '刷新数据';
                    loadProducts();
                    loadStats();
                }
            };

            setTimeout(checkStatus, 3000);
        } else {
            alert(result.message);
            elements.refreshBtn.disabled = false;
            elements.refreshBtn.textContent = '刷新数据';
        }
    } catch (error) {
        console.error('Failed to start crawler:', error);
        elements.refreshBtn.disabled = false;
        elements.refreshBtn.textContent = '刷新数据';
        alert('启动爬虫失败，请重试');
    }
}

// 搜索防抖
let searchTimeout;
function handleSearch(e) {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
        state.keyword = e.target.value.trim();
        loadProducts();
    }, 500);
}

// 分类变更
function handleCategoryChange(e) {
    state.category = e.target.value;
    loadProducts();
}

// ================== 监控功能 ==================

// 切换 Tab
function switchTab(tab) {
    state.currentTab = tab;

    // 更新 Tab 按钮状态
    elements.tabBtns.forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tab);
    });

    // 切换页面显示
    if (tab === 'products') {
        elements.productsPage.style.display = 'block';
        elements.productsControls.style.display = 'flex';
        elements.monitorPage.style.display = 'none';
        elements.monitorControls.style.display = 'none';
        if (elements.settingsPage) elements.settingsPage.style.display = 'none';
    } else if (tab === 'monitor') {
        elements.productsPage.style.display = 'none';
        elements.productsControls.style.display = 'none';
        elements.monitorPage.style.display = 'block';
        elements.monitorControls.style.display = 'flex';
        if (elements.settingsPage) elements.settingsPage.style.display = 'none';
        loadMonitors();
        loadAlerts();
    } else if (tab === 'settings') {
        elements.productsPage.style.display = 'none';
        elements.productsControls.style.display = 'none';
        elements.monitorPage.style.display = 'none';
        elements.monitorControls.style.display = 'none';
        if (elements.settingsPage) elements.settingsPage.style.display = 'block';
        // 刷新 cookies 状态
        if (typeof updateCookiesStatus === 'function') {
            updateCookiesStatus();
        }
    }
}

// 更新未读数量徽章
function updateAlertBadge(count) {
    state.unreadCount = count;
    if (count > 0) {
        elements.alertBadge.textContent = count > 99 ? '99+' : count;
        elements.alertBadge.style.display = 'inline-block';
    } else {
        elements.alertBadge.style.display = 'none';
    }
}

// 加载监控列表
async function loadMonitors() {
    try {
        const data = await api.getMonitors();
        state.monitors = data.items || [];
        renderMonitorList();
    } catch (error) {
        console.error('Failed to load monitors:', error);
    }
}

// 渲染监控列表
function renderMonitorList() {
    if (state.monitors.length === 0) {
        elements.monitorList.innerHTML = '<div class="empty-list">暂无监控，添加一个吧</div>';
        return;
    }

    elements.monitorList.innerHTML = state.monitors.map(monitor => `
        <div class="monitor-item ${monitor.enabled ? '' : 'disabled'}">
            <div class="monitor-info">
                <span class="monitor-keyword">${monitor.keyword}</span>
                ${monitor.max_price ? `<span class="monitor-price">≤ ¥${monitor.max_price}</span>` : ''}
                ${monitor.preferences ? `<span class="monitor-pref" title="${monitor.preferences}">偏好: ${monitor.preferences.substring(0, 15)}${monitor.preferences.length > 15 ? '...' : ''}</span>` : ''}
            </div>
            <div class="monitor-actions">
                <button class="btn-search" onclick="searchMonitor('${monitor.keyword}')">搜索</button>
                <button class="btn-log" onclick="viewSearchLog(${monitor.id}, '${monitor.keyword}')">日志</button>
                <button class="btn-toggle ${monitor.enabled ? '' : 'off'}" onclick="toggleMonitor(${monitor.id})">
                    ${monitor.enabled ? '已启用' : '已禁用'}
                </button>
                <button class="btn-delete" onclick="deleteMonitor(${monitor.id})">删除</button>
            </div>
        </div>
    `).join('');
}

// 加载提醒列表
async function loadAlerts() {
    try {
        const data = await api.getAlerts();
        state.alerts = data.items || [];
        updateAlertBadge(data.unread_count || 0);
        renderAlertsList();
    } catch (error) {
        console.error('Failed to load alerts:', error);
    }
}

// 渲染提醒列表（支持聚合模式）
function renderAlertsList() {
    if (state.alerts.length === 0) {
        elements.alertsList.innerHTML = '<div class="empty-list">暂无命中提醒</div>';
        return;
    }

    elements.alertsList.innerHTML = state.alerts.map(alert => {
        // 判断是聚合组还是普通告警
        const isGroup = alert.sku_name !== undefined;

        if (isGroup) {
            // 聚合组显示
            const title = alert.sku_name || '未命名商品';
            const price = alert.min_price ? `¥${alert.min_price}` : '价格待定';
            const url = alert.min_price_url || '#';
            const linkCount = alert.link_count || 1;

            // 渲染子告警列表
            const alertsHtml = (alert.alerts || []).map(a => `
                <div class="sub-alert" onclick="event.stopPropagation(); window.open('${a.url}', '_blank')">
                    <span class="sub-title" title="${a.title}">${a.title}</span>
                    <span class="sub-price">${a.price || '价格待定'}</span>
                    ${a.mall ? `<span class="sub-mall">${a.mall}</span>` : ''}
                </div>
            `).join('');

            return `
                <div class="alert-item alert-group ${alert.is_read ? 'read' : ''}" onclick="openAlertGroup(${alert.id}, '${url}')">
                    <div class="alert-header">
                        <span class="alert-title">${title}</span>
                        <span class="alert-time">${formatTime(alert.created_at)}</span>
                    </div>
                    <div class="alert-meta">
                        <span class="alert-price">${price}</span>
                        <span class="alert-links">${linkCount} 个链接</span>
                        ${alert.min_price_mall ? `<span class="alert-mall">${alert.min_price_mall}</span>` : ''}
                    </div>
                    ${alert.ai_analysis ? `<div class="alert-ai"><strong>AI 分析</strong><br>${alert.ai_analysis}</div>` : ''}
                    ${alertsHtml ? `<div class="sub-alerts">${alertsHtml}</div>` : ''}
                </div>
            `;
        } else {
            // 普通告警显示（向后兼容）
            return `
                <div class="alert-item ${alert.is_read ? 'read' : ''}" onclick="openAlert(${alert.id}, '${alert.url}')">
                    <div class="alert-header">
                        <span class="alert-title">${alert.title}</span>
                        <span class="alert-time">${formatTime(alert.created_at)}</span>
                    </div>
                    <div class="alert-meta">
                        <span class="alert-price">${alert.price || '价格待定'}</span>
                        ${alert.mall ? `<span class="alert-mall">${alert.mall}</span>` : ''}
                    </div>
                    ${alert.ai_analysis ? `<div class="alert-ai">${alert.ai_analysis}</div>` : ''}
                </div>
            `;
        }
    }).join('');
}

// 添加监控
async function addMonitor() {
    const keyword = elements.monitorKeyword.value.trim();
    const maxPrice = elements.monitorMaxPrice.value;
    const preferences = elements.monitorPreferences.value.trim();

    if (!keyword) {
        alert('请输入监控关键词');
        return;
    }

    try {
        elements.addMonitorBtn.disabled = true;
        const result = await api.addMonitor(keyword, maxPrice || null, preferences || null);

        if (result.success) {
            elements.monitorKeyword.value = '';
            elements.monitorMaxPrice.value = '';
            elements.monitorPreferences.value = '';
            loadMonitors();
        } else {
            alert(result.message || '添加失败');
        }
    } catch (error) {
        console.error('Failed to add monitor:', error);
        alert('添加监控失败');
    } finally {
        elements.addMonitorBtn.disabled = false;
    }
}

// 删除监控
async function deleteMonitor(monitorId) {
    if (!confirm('确定要删除这个监控吗？')) return;

    try {
        await api.deleteMonitor(monitorId);
        loadMonitors();
    } catch (error) {
        console.error('Failed to delete monitor:', error);
        alert('删除失败');
    }
}

// 切换监控状态
async function toggleMonitor(monitorId) {
    try {
        await api.toggleMonitor(monitorId);
        loadMonitors();
    } catch (error) {
        console.error('Failed to toggle monitor:', error);
    }
}

// 打开提醒（标记已读并跳转）
async function openAlert(alertId, url) {
    try {
        await api.markAlertRead(alertId);
        updateAlertBadge(Math.max(0, state.unreadCount - 1));
        // 更新本地状态
        const alert = state.alerts.find(a => a.id === alertId);
        if (alert) alert.is_read = true;
        renderAlertsList();
    } catch (error) {
        console.error('Failed to mark alert as read:', error);
    }
    window.open(url, '_blank');
}

// 打开聚合组（标记已读并跳转到最低价链接）
async function openAlertGroup(groupId, url) {
    try {
        await api.markGroupRead(groupId);
        updateAlertBadge(Math.max(0, state.unreadCount - 1));
        // 更新本地状态
        const group = state.alerts.find(a => a.id === groupId);
        if (group) group.is_read = true;
        renderAlertsList();
    } catch (error) {
        console.error('Failed to mark group as read:', error);
    }
    if (url && url !== '#') {
        window.open(url, '_blank');
    }
}

// 全部标记已读
async function markAllAlertsRead() {
    try {
        await api.markAllAlertsRead();
        updateAlertBadge(0);
        state.alerts.forEach(a => a.is_read = true);
        renderAlertsList();
    } catch (error) {
        console.error('Failed to mark all as read:', error);
    }
}

// 清空所有告警
async function clearAllAlerts() {
    if (!confirm('确定要清空所有告警吗？此操作不可恢复！')) return;

    try {
        const result = await api.clearAllAlerts();
        if (result.success) {
            state.alerts = [];
            updateAlertBadge(0);
            renderAlertsList();
            alert(result.message);
        }
    } catch (error) {
        console.error('Failed to clear alerts:', error);
        alert('清空失败');
    }
}

// 针对某个监控立即搜索
async function searchMonitor(keyword) {
    try {
        elements.crawlMonitorBtn.disabled = true;
        elements.crawlMonitorBtn.textContent = '搜索中...';

        const result = await api.searchCrawl(keyword);

        if (result.success) {
            alert(`搜索完成！新增 ${result.new_count || 0} 条商品，命中 ${result.alert_count || 0} 条监控`);
            loadAlerts();
        } else {
            alert(result.message || '搜索失败');
        }
    } catch (error) {
        console.error('Failed to search:', error);
        alert('搜索失败，请稍后重试');
    } finally {
        elements.crawlMonitorBtn.disabled = false;
        elements.crawlMonitorBtn.textContent = '立即搜索';
    }
}

// 立即搜索（使用输入框的关键词）
async function crawlWithKeyword() {
    const keyword = elements.monitorKeyword.value.trim();
    if (!keyword) {
        alert('请先输入关键词');
        return;
    }
    await searchMonitor(keyword);
}

// 事件绑定
elements.search.addEventListener('input', handleSearch);
elements.categorySelect.addEventListener('change', handleCategoryChange);
elements.sortSelect.addEventListener('change', () => loadProducts());
elements.refreshBtn.addEventListener('click', refreshData);
elements.loadMoreBtn.addEventListener('click', () => {
    state.page++;
    loadProducts(true);
});

// 监控页面事件
elements.tabBtns.forEach(btn => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
});
elements.addMonitorBtn.addEventListener('click', addMonitor);
elements.crawlMonitorBtn.addEventListener('click', crawlWithKeyword);
elements.markAllReadBtn.addEventListener('click', markAllAlertsRead);
elements.clearAllBtn.addEventListener('click', clearAllAlerts);

// 初始化加载
document.addEventListener('DOMContentLoaded', () => {
    loadProducts();
    loadStats();
    // 加载未读数量
    api.getAlerts().then(data => {
        updateAlertBadge(data.unread_count || 0);
    }).catch(() => {});
});

// 查看搜索日志
async function viewSearchLog(monitorId, keyword) {
    // 获取最新搜索日志
    const modal = document.getElementById('log-modal');
    const modalTitle = document.getElementById('log-modal-title');
    const modalContent = document.getElementById('log-modal-content');

    modalTitle.textContent = `搜索日志 - ${keyword}`;
    modalContent.innerHTML = '<div class="log-loading">加载中...</div>';
    modal.style.display = 'block';

    try {
        // 先获取最新的日志
        const latest = await api.getLatestSearchLog(monitorId);

        if (!latest.exists) {
            modalContent.innerHTML = '<div class="log-empty">暂无搜索记录</div>';
            return;
        }

        // 获取详细日志
        const detail = await api.getSearchLogDetail(latest.id);

        let statusClass = 'log-status-running';
        let statusText = '运行中';
        if (latest.status === 'success') {
            statusClass = 'log-status-success';
            statusText = '成功';
        } else if (latest.status === 'failed') {
            statusClass = 'log-status-failed';
            statusText = '失败';
        }

        let html = `
            <div class="log-header">
                <div class="log-info">
                    <span class="log-time">${formatTime(latest.created_at)}</span>
                    <span class="${statusClass}">${statusText}</span>
                </div>
                <div class="log-stats">
                    <span>找到商品: ${latest.products_found || 0}</span>
                    <span>创建告警: ${latest.alerts_created || 0}</span>
                </div>
            </div>
        `;

        if (latest.error_message) {
            html += `<div class="log-error">错误: ${latest.error_message}</div>`;
        }

        if (detail.log_content) {
            html += `<div class="log-content"><pre>${detail.log_content}</pre></div>`;
        } else {
            html += '<div class="log-empty">暂无详细日志</div>';
        }

        modalContent.innerHTML = html;

    } catch (error) {
        console.error('Failed to load search log:', error);
        modalContent.innerHTML = `<div class="log-error">加载失败: ${error.message}</div>`;
    }
}

// 关闭日志模态框
function closeLogModal() {
    document.getElementById('log-modal').style.display = 'none';
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const modal = document.getElementById('log-modal');
    if (event.target === modal) {
        modal.style.display = 'none';
    }
}
