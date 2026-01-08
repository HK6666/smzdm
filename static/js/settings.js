// ===== 设置页面功能 =====

// 设置页面 DOM 元素
const settingsElements = {
    settingsPage: document.getElementById('settings-page'),
    cookiesStatus: document.getElementById('cookies-status'),
    cookiesInput: document.getElementById('cookies-input'),
    saveCookiesBtn: document.getElementById('save-cookies-btn'),
    deleteCookiesBtn: document.getElementById('delete-cookies-btn'),
    testCookiesBtn: document.getElementById('test-cookies-btn'),
    testResult: document.getElementById('test-result'),
    testResultContent: document.getElementById('test-result-content')
};

// Cookies API 调用
const cookiesApi = {
    async getStatus() {
        const response = await fetch('/api/settings/cookies/status');
        return response.json();
    },

    async save(cookiesJson) {
        const response = await fetch('/api/settings/cookies/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ cookies: cookiesJson })
        });
        return response.json();
    },

    async delete() {
        const response = await fetch('/api/settings/cookies/delete', {
            method: 'DELETE'
        });
        return response.json();
    },

    async test() {
        const response = await fetch('/api/crawler/search?keyword=测试&max_pages=1', {
            method: 'POST'
        });
        return response.json();
    }
};

// 更新 Cookies 状态显示
async function updateCookiesStatus() {
    try {
        const result = await cookiesApi.getStatus();

        let statusHtml = '';
        if (result.configured) {
            statusHtml = `
                <div class="status-configured">
                    <strong>✅ Cookies 已配置</strong><br>
                    ${result.message}
                </div>
            `;
        } else {
            statusHtml = `
                <div class="status-not-configured">
                    <strong>⚠️ 未配置 Cookies</strong><br>
                    配置 Cookies 可绕过验证码限制，提升爬取成功率
                </div>
            `;
        }

        settingsElements.cookiesStatus.innerHTML = statusHtml;
    } catch (error) {
        settingsElements.cookiesStatus.innerHTML = `
            <div class="status-error">
                <strong>❌ 状态检查失败</strong><br>
                ${error.message}
            </div>
        `;
    }
}

// 保存 Cookies
async function saveCookies() {
    const cookiesJson = settingsElements.cookiesInput.value.trim();

    if (!cookiesJson) {
        alert('请先粘贴 Cookies JSON');
        return;
    }

    try {
        // 验证 JSON 格式
        JSON.parse(cookiesJson);

        const result = await cookiesApi.save(cookiesJson);

        if (result.success) {
            alert(result.message);
            await updateCookiesStatus();
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        if (error instanceof SyntaxError) {
            alert('JSON 格式无效，请检查格式');
        } else {
            alert('保存失败: ' + error.message);
        }
    }
}

// 删除 Cookies
async function deleteCookies() {
    if (!confirm('确定要删除 Cookies 配置吗？')) {
        return;
    }

    try {
        const result = await cookiesApi.delete();

        if (result.success) {
            alert(result.message);
            settingsElements.cookiesInput.value = '';
            await updateCookiesStatus();
        } else {
            alert('删除失败: ' + result.message);
        }
    } catch (error) {
        alert('删除失败: ' + error.message);
    }
}

// 测试 Cookies 连接
async function testCookies() {
    settingsElements.testResult.style.display = 'block';
    settingsElements.testResultContent.innerHTML = '<div class="status-loading">测试中...</div>';

    try {
        const result = await cookiesApi.test();

        let resultHtml = '';
        if (result.success) {
            resultHtml = `
                <div class="test-success">
                    <strong>✅ 测试成功</strong><br>
                    新增: ${result.new_count || 0} 条<br>
                    命中: ${result.alert_count || 0} 条监控
                </div>
            `;
        } else {
            resultHtml = `
                <div class="test-error">
                    <strong>❌ 测试失败</strong><br>
                    ${result.message || '未知错误'}
                </div>
            `;
        }

        settingsElements.testResultContent.innerHTML = resultHtml;
    } catch (error) {
        settingsElements.testResultContent.innerHTML = `
            <div class="test-error">
                <strong>❌ 测试失败</strong><br>
                ${error.message}
            </div>
        `;
    }
}

// 初始化设置页面事件
function initSettingsPage() {
    if (!settingsElements.saveCookiesBtn) return;

    settingsElements.saveCookiesBtn.addEventListener('click', saveCookies);
    settingsElements.deleteCookiesBtn.addEventListener('click', deleteCookies);
    settingsElements.testCookiesBtn.addEventListener('click', testCookies);

    // 初始加载状态
    updateCookiesStatus();
}

// 在 DOM 加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    initSettingsPage();
});
