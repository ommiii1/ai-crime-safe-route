/**
 * Authentication utilities - shared across all pages.
 * Handles token management, user state, and toast notifications.
 */

const API_BASE = '';

// ─── Token Management ──────────────────────────────────────────
function getToken() {
    return localStorage.getItem('token');
}

function getUser() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
}

function isLoggedIn() {
    return !!getToken();
}

function isAdmin() {
    const user = getUser();
    return user && user.is_admin;
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/login';
}

function authHeaders() {
    const token = getToken();
    return token ? { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' };
}

// ─── API Helper ─────────────────────────────────────────────────
async function apiFetch(url, options = {}) {
    const defaultHeaders = authHeaders();
    options.headers = { ...defaultHeaders, ...options.headers };

    const response = await fetch(`${API_BASE}${url}`, options);

    if (response.status === 401) {
        logout();
        return null;
    }

    return response;
}

// ─── Toast Notifications ────────────────────────────────────────
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || 'ℹ️'}</span>
        <span class="toast-message">${message}</span>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ─── Update Navigation Based on Auth State ──────────────────────
function updateAuthNav() {
    const authNav = document.getElementById('authNav');
    const adminNav = document.getElementById('navAdmin');

    if (!authNav) return;

    if (isLoggedIn()) {
        const user = getUser();
        authNav.innerHTML = `
            <div class="user-badge" onclick="logout()" title="Click to logout">
                <div class="user-avatar">${(user.username || 'U')[0].toUpperCase()}</div>
                <span>${user.username}</span>
            </div>
        `;
        if (adminNav && isAdmin()) {
            adminNav.style.display = '';
        }
    } else {
        authNav.innerHTML = `<a href="/login">🔐 Login</a>`;
    }
}

// Run on page load
document.addEventListener('DOMContentLoaded', updateAuthNav);
