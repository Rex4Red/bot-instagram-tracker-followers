// ===== App State =====
const API_BASE = '';
let currentPage = 'dashboard';
let allUnfollowers = [];
let allNfb = [];
let refreshInterval = null;

// ===== Init =====
document.addEventListener('DOMContentLoaded', () => {
    checkAuthAndLoad();
    // Auto-refresh stats every 30 seconds
    refreshInterval = setInterval(loadStats, 30000);
});

async function checkAuthAndLoad() {
    const auth = await fetchAPI('/api/auth/status');
    if (auth && (auth.needs_challenge || auth.needs_2fa)) {
        show2FAModal();
    }
    loadDashboard();
}

// ===== 2FA Authentication =====
function show2FAModal() {
    document.getElementById('modal-2fa').classList.add('show');
    setTimeout(() => {
        document.getElementById('2fa-code').focus();
    }, 300);
}

function hide2FAModal() {
    document.getElementById('modal-2fa').classList.remove('show');
}

async function submit2FA() {
    const codeInput = document.getElementById('2fa-code');
    const submitBtn = document.getElementById('2fa-submit');
    const errorEl = document.getElementById('2fa-error');
    const code = codeInput.value.trim();

    if (!code) {
        errorEl.textContent = 'Please enter the verification code';
        return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Verifying...';
    errorEl.textContent = '';

    try {
        const response = await fetch(`${API_BASE}/api/auth/2fa`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code })
        });
        const result = await response.json();

        if (result.status === 'success') {
            hide2FAModal();
            showToast('Login successful! Running first scan...', 'scanning');
            pollScanStatus();
        } else {
            errorEl.textContent = result.message || 'Invalid code. Try again.';
            codeInput.value = '';
            codeInput.focus();
        }
    } catch (err) {
        errorEl.textContent = 'Connection error. Try again.';
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Verify';
    }
}

// Allow Enter key to submit 2FA
document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && document.getElementById('modal-2fa').classList.contains('show')) {
        submit2FA();
    }
});

// ===== Page Navigation =====
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        const page = item.dataset.page;
        switchPage(page);
    });
});

function switchPage(page) {
    currentPage = page;

    // Update nav active state
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const activeNav = document.querySelector(`[data-page="${page}"]`);
    if (activeNav) activeNav.classList.add('active');

    // Show page
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const activePage = document.getElementById(`page-${page}`);
    if (activePage) activePage.classList.add('active');

    // Load page data
    if (page === 'dashboard') loadDashboard();
    else if (page === 'unfollowers') loadUnfollowers();
    else if (page === 'not-following-back') loadNotFollowingBack();
    else if (page === 'scan-history') loadScanHistory();

    // Close sidebar on mobile
    document.getElementById('sidebar').classList.remove('open');
}

// ===== Mobile Sidebar Toggle =====
function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
}

// ===== API Calls =====
async function fetchAPI(endpoint) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (err) {
        console.error(`API Error [${endpoint}]:`, err);
        return null;
    }
}

// ===== Dashboard =====
async function loadDashboard() {
    await loadStats();
    await loadRecentUnfollowers();
}

async function loadStats() {
    const stats = await fetchAPI('/api/stats');
    if (!stats) return;

    animateNumber('stat-followers-count', stats.followers_count);
    animateNumber('stat-following-count', stats.following_count);
    animateNumber('stat-unfollowers-count', stats.unfollowers_count);
    animateNumber('stat-nfb-count', stats.not_following_back_count);

    // Last scan info
    const lastScanText = document.getElementById('last-scan-text');
    if (stats.last_scan) {
        lastScanText.textContent = `Last scan: ${formatDate(stats.last_scan)}`;
    } else {
        lastScanText.textContent = 'No scan yet';
    }

    // Update scan button state
    const scanBtn = document.getElementById('scan-btn');
    if (stats.is_scanning) {
        scanBtn.classList.add('scanning');
        scanBtn.querySelector('span').textContent = 'Scanning...';
    } else {
        scanBtn.classList.remove('scanning');
        scanBtn.querySelector('span').textContent = 'Scan Now';
    }
}

async function loadRecentUnfollowers() {
    const unfollowers = await fetchAPI('/api/unfollowers');
    const container = document.getElementById('recent-unfollowers-list');

    if (!unfollowers || unfollowers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1"><circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><circle cx="9" cy="9" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="9" r="1" fill="currentColor" stroke="none"/></svg>
                <p>No unfollowers detected yet</p>
                <span>Run your first scan to start tracking</span>
            </div>
        `;
        return;
    }

    const recent = unfollowers.slice(0, 5);
    container.innerHTML = recent.map(u => createUserItem(u, 'unfollowed')).join('');
}

// ===== Unfollowers Page =====
async function loadUnfollowers() {
    const container = document.getElementById('unfollowers-list');
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Loading...</p></div>`;

    const unfollowers = await fetchAPI('/api/unfollowers');
    allUnfollowers = unfollowers || [];

    if (allUnfollowers.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1"><circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><circle cx="9" cy="9" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="9" r="1" fill="currentColor" stroke="none"/></svg>
                <p>No unfollowers detected</p>
                <span>Everyone is still following you!</span>
            </div>
        `;
        return;
    }

    renderUnfollowersList(allUnfollowers);
}

function renderUnfollowersList(list) {
    const container = document.getElementById('unfollowers-list');
    container.innerHTML = list.map(u => createUserItem(u, 'unfollowed', true)).join('');
}

// ===== Not Following Back Page =====
async function loadNotFollowingBack() {
    const container = document.getElementById('nfb-list');
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Loading...</p></div>`;

    const nfb = await fetchAPI('/api/not-following-back');
    allNfb = nfb || [];

    if (allNfb.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1"><circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><circle cx="9" cy="9" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="9" r="1" fill="currentColor" stroke="none"/></svg>
                <p>Everyone follows you back!</p>
                <span>All the accounts you follow are following you back</span>
            </div>
        `;
        return;
    }

    renderNfbList(allNfb);
}

function renderNfbList(list) {
    const container = document.getElementById('nfb-list');
    container.innerHTML = list.map(u => createUserItem(u, 'not-following')).join('');
}

// ===== Scan History Page =====
async function loadScanHistory() {
    const tbody = document.getElementById('history-tbody');
    tbody.innerHTML = `<tr><td colspan="6" class="loading-cell"><div class="spinner"></div><span>Loading...</span></td></tr>`;

    const history = await fetchAPI('/api/scan-history');

    if (!history || history.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" class="loading-cell"><span>No scan history yet</span></td></tr>`;
        return;
    }

    tbody.innerHTML = history.map(h => `
        <tr>
            <td>${formatDate(h.scan_time)}</td>
            <td>${h.followers_count.toLocaleString()}</td>
            <td>${h.following_count.toLocaleString()}</td>
            <td>${h.new_unfollowers > 0 ? `<span style="color: var(--danger); font-weight: 500;">+${h.new_unfollowers}</span>` : '0'}</td>
            <td>${h.not_following_back_count.toLocaleString()}</td>
            <td><span class="status-badge ${h.status}">${h.status === 'success' ? '✓ Success' : '✕ Error'}</span></td>
        </tr>
    `).join('');
}

// ===== Trigger Scan =====
async function triggerScan() {
    const scanBtn = document.getElementById('scan-btn');
    if (scanBtn.classList.contains('scanning')) return;

    scanBtn.classList.add('scanning');
    scanBtn.querySelector('span').textContent = 'Scanning...';
    showToast('Scanning in progress... This may take a minute.', 'scanning');

    try {
        const response = await fetch(`${API_BASE}/api/scan`, { method: 'POST' });
        const result = await response.json();

        if (result.status === 'started') {
            // Poll for completion
            pollScanStatus();
        } else {
            showToast(result.message || 'Scan failed', 'error');
            scanBtn.classList.remove('scanning');
            scanBtn.querySelector('span').textContent = 'Scan Now';
        }
    } catch (err) {
        showToast('Failed to start scan', 'error');
        scanBtn.classList.remove('scanning');
        scanBtn.querySelector('span').textContent = 'Scan Now';
    }
}

function pollScanStatus() {
    const poll = setInterval(async () => {
        const stats = await fetchAPI('/api/stats');
        if (stats && !stats.is_scanning) {
            clearInterval(poll);
            const scanBtn = document.getElementById('scan-btn');
            scanBtn.classList.remove('scanning');
            scanBtn.querySelector('span').textContent = 'Scan Now';

            if (stats.last_error) {
                showToast(`Scan error: ${stats.last_error}`, 'error');
            } else {
                showToast('Scan completed successfully!', 'success');
            }

            // Refresh current page
            if (currentPage === 'dashboard') loadDashboard();
            else if (currentPage === 'unfollowers') loadUnfollowers();
            else if (currentPage === 'not-following-back') loadNotFollowingBack();
            else if (currentPage === 'scan-history') loadScanHistory();
        }
    }, 3000);

    // Stop polling after 5 minutes
    setTimeout(() => clearInterval(poll), 300000);
}

// ===== Dismiss Unfollower =====
async function dismissUnfollower(id) {
    await fetch(`${API_BASE}/api/dismiss-unfollower/${id}`, { method: 'POST' });
    // Refresh unfollowers
    if (currentPage === 'unfollowers') loadUnfollowers();
    else if (currentPage === 'dashboard') loadDashboard();
    loadStats();
}

// ===== Filter List =====
function filterList(type) {
    const searchInput = type === 'unfollowers'
        ? document.getElementById('search-unfollowers')
        : document.getElementById('search-nfb');

    const query = searchInput.value.toLowerCase().trim();
    const data = type === 'unfollowers' ? allUnfollowers : allNfb;

    if (!query) {
        if (type === 'unfollowers') renderUnfollowersList(data);
        else renderNfbList(data);
        return;
    }

    const filtered = data.filter(u =>
        u.username.toLowerCase().includes(query) ||
        (u.full_name && u.full_name.toLowerCase().includes(query))
    );

    if (type === 'unfollowers') renderUnfollowersList(filtered);
    else renderNfbList(filtered);
}

// ===== Helpers =====

function createUserItem(user, badgeType, showDismiss = false) {
    const initials = getInitials(user.username);
    const avatarContent = user.profile_pic_url
        ? `<img src="${user.profile_pic_url}" alt="${user.username}" onerror="this.parentElement.textContent='${initials}'">`
        : initials;

    const badgeLabel = badgeType === 'unfollowed' ? 'Unfollowed' : 'Not following back';
    const badgeClass = badgeType === 'unfollowed' ? 'unfollowed' : 'not-following';
    const dateStr = user.detected_at ? formatDate(user.detected_at) : '';

    let actions = `
        <a href="https://instagram.com/${user.username}" target="_blank" class="ig-link" title="Open in Instagram">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
        </a>
    `;

    if (showDismiss) {
        actions += `
            <button class="dismiss-btn" onclick="dismissUnfollower(${user.id})" title="Dismiss">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
        `;
    }

    return `
        <div class="user-item">
            <div class="user-avatar">${avatarContent}</div>
            <div class="user-info">
                <div class="user-username">@${user.username}</div>
                <div class="user-fullname">${user.full_name || ''}</div>
            </div>
            <div class="user-meta">
                <span class="badge ${badgeClass}">${badgeLabel}</span>
                ${dateStr ? `<span class="user-date">${dateStr}</span>` : ''}
                ${actions}
            </div>
        </div>
    `;
}

function getInitials(username) {
    return username.substring(0, 2).toUpperCase();
}

function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;

    return date.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: date.getFullYear() !== now.getFullYear() ? 'numeric' : undefined
    });
}

function animateNumber(elementId, target) {
    const el = document.getElementById(elementId);
    if (!el) return;

    const current = parseInt(el.textContent.replace(/[^0-9]/g, '')) || 0;
    if (current === target) {
        el.textContent = target.toLocaleString();
        return;
    }

    const duration = 500;
    const start = performance.now();

    function update(timestamp) {
        const elapsed = timestamp - start;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
        const value = Math.round(current + (target - current) * eased);
        el.textContent = value.toLocaleString();

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
}

function showToast(message, type = 'scanning') {
    const toast = document.getElementById('toast');
    const toastMsg = document.getElementById('toast-message');

    toast.className = 'toast show ' + type;
    toastMsg.textContent = message;

    if (type !== 'scanning') {
        setTimeout(() => {
            toast.classList.remove('show');
        }, 4000);
    }
}
