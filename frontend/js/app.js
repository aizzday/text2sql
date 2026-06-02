/**
 * Text2SQL 翻译器 — 前端交互逻辑
 *
 * 功能：
 * 1. 表结构（Schema）管理 — 添加 / 勾选 / 删除
 * 2. 自然语言查询 → 调用后端 API → 展示 SQL
 * 3. 一键复制 SQL
 * 4. 查询历史
 */

// ============================================================
// 后端 API 基础地址（开发环境前后端分离，实际部署时可改为相对路径）
// ============================================================
const API_BASE = '/api';

// ============================================================
// DOM 引用
// ============================================================
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const schemaListEl = $('#schema-list');              // 左侧表结构列表容器
const queryInput = $('#query-input');                // 自然语言输入框
const btnTranslate = $('#btn-translate');            // "翻译为 SQL" 按钮
const sqlOutput = $('#sql-output');                  // SQL 结果展示区域
const loadingEl = $('#loading');                     // 加载中提示
const errorEl = $('#error-msg');                     // 错误提示
const btnCopy = $('#btn-copy');                      // "复制 SQL" 按钮
const providerSelect = $('#provider-select');        // LLM 提供商下拉框
const historyList = $('#history-list');              // 历史记录列表

// 添加 DDL 弹窗相关
const modalOverlay = $('#modal-overlay');
const btnAddSchema = $('#btn-add-schema');
const btnModalClose = $('#btn-modal-close');
const btnModalCancel = $('#btn-modal-cancel');
const btnModalSave = $('#btn-modal-save');
const modalDdl = $('#modal-ddl');
const modalNote = $('#modal-note');

// ============================================================
// 工具函数
// ============================================================

/** 显示加载状态 */
function showLoading() {
    loadingEl.classList.remove('hidden');
    errorEl.classList.add('hidden');
    btnTranslate.disabled = true;
}

/** 隐藏加载状态 */
function hideLoading() {
    loadingEl.classList.add('hidden');
    btnTranslate.disabled = false;
}

/** 显示错误信息 */
function showError(msg) {
    errorEl.textContent = msg;
    errorEl.classList.remove('hidden');
    loadingEl.classList.add('hidden');
}

/** 隐藏错误信息 */
function hideError() {
    errorEl.classList.add('hidden');
}

// ============================================================
// 1. Schema（表结构）管理
// ============================================================

/**
 * 从后端加载所有表结构并渲染到左侧列表。
 * 每次加载会先清空再重新绘制，保证与后端状态一致。
 */
async function loadSchemas() {
    try {
        const res = await fetch(`${API_BASE}/schemas`);
        if (!res.ok) throw new Error('加载表结构失败');
        const schemas = await res.json();
        renderSchemas(schemas);
    } catch (err) {
        console.error('加载表结构出错:', err);
        schemaListEl.innerHTML = `<p class="empty-hint">加载失败：${err.message}</p>`;
    }
}

/**
 * 将表结构列表渲染为左侧的勾选列表。
 * 每个条目包含：复选框、表名、备注、删除按钮。
 */
function renderSchemas(schemas) {
    if (!schemas || schemas.length === 0) {
        schemaListEl.innerHTML = '<p class="empty-hint">暂无表结构，点击上方按钮添加</p>';
        return;
    }

    schemaListEl.innerHTML = schemas.map(s => `
        <div class="schema-item" data-id="${s.id}">
            <input type="checkbox" class="schema-checkbox" value="${s.id}" checked>
            <div class="schema-info">
                <div class="schema-name">${escapeHtml(s.table_name)}</div>
                ${s.note ? `<div class="schema-note">${escapeHtml(s.note)}</div>` : ''}
            </div>
            <div class="schema-actions">
                <button class="btn btn-sm btn-delete-schema" data-id="${s.id}">删除</button>
            </div>
        </div>
    `).join('');

    // 为每个删除按钮绑定事件
    $$('.btn-delete-schema').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            e.stopPropagation();
            const id = btn.dataset.id;
            if (confirm('确定要删除这个表结构吗？')) {
                await deleteSchema(id);
            }
        });
    });
}

/** 调后端 API 删除指定表结构 */
async function deleteSchema(id) {
    try {
        const res = await fetch(`${API_BASE}/schemas/${id}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('删除失败');
        await loadSchemas();  // 重新加载列表
    } catch (err) {
        alert('删除失败：' + err.message);
    }
}

/** 获取当前所有勾选的 schema ID */
function getSelectedSchemaIds() {
    return Array.from($$('.schema-checkbox:checked')).map(cb => parseInt(cb.value));
}

// ============================================================
// 2. 添加 DDL 弹窗
// ============================================================

/** 打开弹窗，清空输入 */
function openModal() {
    modalDdl.value = '';
    modalNote.value = '';
    modalOverlay.classList.remove('hidden');
    modalDdl.focus();
}

/** 关闭弹窗 */
function closeModal() {
    modalOverlay.classList.add('hidden');
}

/** 保存 DDL：调后端 API */
async function saveSchema() {
    const ddl = modalDdl.value.trim();
    if (!ddl) {
        alert('请输入 CREATE TABLE 语句');
        return;
    }

    try {
        const res = await fetch(`${API_BASE}/schemas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ddl, note: modalNote.value.trim() }),
        });
        if (!res.ok) {
            const data = await res.json();
            throw new Error(data.detail || '保存失败');
        }
        closeModal();
        await loadSchemas();  // 刷新列表
    } catch (err) {
        alert('保存失败：' + err.message);
    }
}

// ---- 弹窗事件绑定 ----
btnAddSchema.addEventListener('click', openModal);
btnModalClose.addEventListener('click', closeModal);
btnModalCancel.addEventListener('click', closeModal);
btnModalSave.addEventListener('click', saveSchema);

// 点击弹窗遮罩层也关闭
modalOverlay.addEventListener('click', (e) => {
    if (e.target === modalOverlay) closeModal();
});

// ============================================================
// 3. 翻译功能
// ============================================================

/**
 * 核心翻译函数：
 * 1. 获取勾选的表结构 ID 和用户输入
 * 2. 调后端 /api/translate 接口
 * 3. 展示生成的 SQL 或错误信息
 */
async function translate() {
    // ---- 前置校验 ----
    const query = queryInput.value.trim();
    if (!query) {
        showError('请输入查询需求');
        return;
    }

    const schemaIds = getSelectedSchemaIds();
    if (schemaIds.length === 0) {
        showError('请至少勾选一个表结构');
        return;
    }

    // ---- 发起请求 ----
    showLoading();
    hideError();

    try {
        const res = await fetch(`${API_BASE}/translate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                query: query,
                schema_ids: schemaIds,
                provider: providerSelect.value,
            }),
        });

        const data = await res.json();

        if (!res.ok) {
            throw new Error(data.detail || '翻译请求失败');
        }

        // 展示 SQL
        sqlOutput.textContent = data.sql;
        btnCopy.disabled = false;
        hideLoading();

        // 刷新历史记录
        loadHistory();
    } catch (err) {
        hideLoading();
        showError('生成 SQL 失败：' + err.message);
    }
}

/** 绑定翻译按钮点击事件 */
btnTranslate.addEventListener('click', translate);

/** 支持 Ctrl+Enter 快捷键触发翻译 */
queryInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        translate();
    }
});

// ============================================================
// 4. 复制 SQL 到剪贴板
// ============================================================

btnCopy.addEventListener('click', async () => {
    const sql = sqlOutput.textContent;
    if (!sql) return;

    try {
        await navigator.clipboard.writeText(sql);
        // 短暂改变按钮文字提示复制成功
        const originalText = btnCopy.textContent;
        btnCopy.textContent = '已复制！';
        setTimeout(() => {
            btnCopy.textContent = originalText;
        }, 1500);
    } catch (err) {
        // 降级方案：如果 Clipboard API 不可用，使用 textarea 选中复制
        const textarea = document.createElement('textarea');
        textarea.value = sql;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        btnCopy.textContent = '已复制！';
        setTimeout(() => {
            btnCopy.textContent = '复制 SQL';
        }, 1500);
    }
});

// ============================================================
// 5. 查询历史
// ============================================================

/** 从后端加载翻译历史并渲染 */
async function loadHistory() {
    try {
        const res = await fetch(`${API_BASE}/translate/history`);
        if (!res.ok) return;
        const history = await res.json();
        renderHistory(history);
    } catch (err) {
        console.error('加载历史记录失败:', err);
    }
}

/** 渲染历史记录列表 */
function renderHistory(history) {
    if (!history || history.length === 0) {
        historyList.innerHTML = '<p class="empty-hint">暂无历史记录</p>';
        return;
    }

    historyList.innerHTML = history.map(h => `
        <div class="history-item">
            <div class="history-item-header">
                <span class="h-query">Q: ${escapeHtml(h.query)}</span>
                <button class="btn-delete-history btn btn-sm" data-id="${h.id}">删除</button>
            </div>
            <div class="h-sql">SQL: ${escapeHtml(h.sql_result)}</div>
            <div style="font-size:12px;color:var(--text-secondary);margin-top:2px;">
                ${h.created_at} · ${h.provider || 'default'}
            </div>
        </div>
    `).join('');

    // 为每个历史删除按钮绑定事件
    document.querySelectorAll('.btn-delete-history').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            e.stopPropagation();
            const id = btn.dataset.id;
            await deleteHistory(id);
        });
    });
}

/** 删除单条历史记录 */
async function deleteHistory(id) {
    try {
        const res = await fetch(`${API_BASE}/translate/history/${id}`, { method: 'DELETE' });
        if (!res.ok) throw new Error('删除失败');
        await loadHistory();
    } catch (err) {
        console.error('删除历史记录失败:', err);
    }
}

// ============================================================
// 6. 辅助：防 XSS 转义
// ============================================================

/** 简单的 HTML 转义，防止用户输入内容被当作 HTML 解析 */
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ============================================================
// 7. 初始化：页面加载时获取表结构和历史记录
// ============================================================

async function init() {
    await loadSchemas();
    await loadHistory();
}

init();
