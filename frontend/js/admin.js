/**
 * Admin dashboard - loads stats, charts, and crime data table.
 * Uses Chart.js for visualizations.
 */

document.addEventListener('DOMContentLoaded', () => {
    // Check admin access
    if (!isLoggedIn()) {
        window.location.href = '/login';
        return;
    }

    loadStats();
    loadCrimeTypeChart();
    loadHourlyChart();
    loadSeverityChart();
    loadHotspots();
    loadCrimeTable();
    loadSOSAlerts();

    // Retrain model button
    document.getElementById('retrainBtn').addEventListener('click', retrainModel);

    // Refresh button
    document.getElementById('refreshBtn').addEventListener('click', () => {
        loadStats();
        loadCrimeTypeChart();
        loadHourlyChart();
        loadSeverityChart();
        loadHotspots();
        loadCrimeTable();
        loadSOSAlerts();
        showToast('Dashboard refreshed', 'success');
    });
});

// ─── Load Statistics ────────────────────────────────────────────
async function loadStats() {
    try {
        const response = await fetch('/api/admin/stats');
        const stats = await response.json();

        document.getElementById('totalCrimes').textContent = stats.total_crimes.toLocaleString();
        document.getElementById('highSeverity').textContent = stats.high_severity.toLocaleString();
        document.getElementById('mediumSeverity').textContent = stats.medium_severity.toLocaleString();
        document.getElementById('lowSeverity').textContent = stats.low_severity.toLocaleString();
        document.getElementById('crimesMonth').textContent = stats.crimes_this_month.toLocaleString();
        document.getElementById('activeSos').textContent = stats.active_sos.toLocaleString();
        document.getElementById('totalUsers').textContent = stats.total_users.toLocaleString();
        document.getElementById('crimesWeek').textContent = stats.crimes_this_week.toLocaleString();
    } catch (err) {
        console.error('[Admin] Failed to load stats:', err);
    }
}

// ─── Crime Type Chart (Doughnut) ────────────────────────────────
let crimeTypeChartInstance = null;

async function loadCrimeTypeChart() {
    try {
        const response = await fetch('/api/admin/crimes-by-type');
        const data = await response.json();

        const colors = [
            '#6366f1', '#8b5cf6', '#06b6d4', '#10b981', '#f59e0b',
            '#ef4444', '#ec4899', '#14b8a6', '#f97316', '#a855f7'
        ];

        const ctx = document.getElementById('crimeTypeChart').getContext('2d');

        if (crimeTypeChartInstance) crimeTypeChartInstance.destroy();

        crimeTypeChartInstance = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.map(d => d.crime_type.replace('_', ' ').toUpperCase()),
                datasets: [{
                    data: data.map(d => d.count),
                    backgroundColor: colors.slice(0, data.length),
                    borderColor: '#0d1321',
                    borderWidth: 2,
                    hoverBorderColor: '#f1f5f9',
                    hoverBorderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            color: '#94a3b8',
                            font: { family: 'Inter', size: 11 },
                            padding: 12,
                            usePointStyle: true,
                            pointStyleWidth: 8
                        }
                    }
                },
                cutout: '60%'
            }
        });
    } catch (err) {
        console.error('[Admin] Crime type chart error:', err);
    }
}

// ─── Hourly Crime Chart (Bar) ───────────────────────────────────
let hourlyChartInstance = null;

async function loadHourlyChart() {
    try {
        const response = await fetch('/api/admin/crimes-by-hour');
        const data = await response.json();

        const labels = data.map(d => {
            const h = d.hour;
            return h === 0 ? '12AM' : h < 12 ? `${h}AM` : h === 12 ? '12PM' : `${h-12}PM`;
        });

        const values = data.map(d => d.count);
        const maxVal = Math.max(...values);

        const barColors = values.map(v => {
            const ratio = v / maxVal;
            if (ratio > 0.7) return 'rgba(239, 68, 68, 0.8)';
            if (ratio > 0.4) return 'rgba(245, 158, 11, 0.8)';
            return 'rgba(16, 185, 129, 0.8)';
        });

        const ctx = document.getElementById('hourlyChart').getContext('2d');

        if (hourlyChartInstance) hourlyChartInstance.destroy();

        hourlyChartInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Crimes',
                    data: values,
                    backgroundColor: barColors,
                    borderRadius: 4,
                    borderSkipped: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    x: {
                        grid: { color: 'rgba(255,255,255,0.03)' },
                        ticks: { color: '#64748b', font: { family: 'Inter', size: 9 } }
                    },
                    y: {
                        grid: { color: 'rgba(255,255,255,0.03)' },
                        ticks: { color: '#64748b', font: { family: 'Inter', size: 10 } }
                    }
                },
                plugins: {
                    legend: { display: false }
                }
            }
        });
    } catch (err) {
        console.error('[Admin] Hourly chart error:', err);
    }
}

// ─── Severity Chart (Polar Area) ────────────────────────────────
let severityChartInstance = null;

async function loadSeverityChart() {
    try {
        const response = await fetch('/api/admin/crimes-by-severity');
        const data = await response.json();

        const labels = data.map(d => `Severity ${d.severity}`);
        const colors = ['#10b981', '#22d3ee', '#f59e0b', '#f97316', '#ef4444'];

        const ctx = document.getElementById('severityChart').getContext('2d');

        if (severityChartInstance) severityChartInstance.destroy();

        severityChartInstance = new Chart(ctx, {
            type: 'polarArea',
            data: {
                labels: labels,
                datasets: [{
                    data: data.map(d => d.count),
                    backgroundColor: data.map((d, i) => colors[i] + '80'),
                    borderColor: data.map((d, i) => colors[i]),
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    r: {
                        grid: { color: 'rgba(255,255,255,0.05)' },
                        ticks: { display: false }
                    }
                },
                plugins: {
                    legend: {
                        position: 'right',
                        labels: {
                            color: '#94a3b8',
                            font: { family: 'Inter', size: 11 },
                            padding: 12,
                            usePointStyle: true
                        }
                    }
                }
            }
        });
    } catch (err) {
        console.error('[Admin] Severity chart error:', err);
    }
}

// ─── Hotspots Table ─────────────────────────────────────────────
async function loadHotspots() {
    try {
        const response = await fetch('/api/admin/hotspots?limit=8');
        const data = await response.json();

        const tbody = document.getElementById('hotspotsBody');
        tbody.innerHTML = data.map(h => `
            <tr>
                <td>${h.latitude.toFixed(4)}, ${h.longitude.toFixed(4)}</td>
                <td><strong>${h.crime_count}</strong></td>
                <td>
                    <span class="severity-dot s${Math.round(h.avg_severity)}"></span>
                    ${h.avg_severity.toFixed(1)}
                </td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('[Admin] Hotspots error:', err);
    }
}

// ─── Crime Data Table ───────────────────────────────────────────
async function loadCrimeTable() {
    try {
        const response = await fetch('/api/crimes/?limit=50');
        const crimes = await response.json();

        const tbody = document.getElementById('crimeTableBody');
        document.getElementById('tableInfo').textContent = `Showing ${crimes.length} records`;

        tbody.innerHTML = crimes.map(c => {
            const date = new Date(c.timestamp);
            const statusColor = c.status === 'resolved' ? 'var(--success)' :
                               c.status === 'verified' ? 'var(--warning)' : 'var(--text-muted)';
            return `
                <tr>
                    <td>#${c.id}</td>
                    <td>${c.crime_type.replace('_', ' ')}</td>
                    <td>
                        <span class="severity-dot s${c.severity}"></span>
                        ${c.severity}/5
                    </td>
                    <td>${c.latitude.toFixed(4)}, ${c.longitude.toFixed(4)}</td>
                    <td>${date.toLocaleDateString()} ${date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</td>
                    <td style="color: ${statusColor}; text-transform: capitalize;">${c.status}</td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        console.error('[Admin] Crime table error:', err);
        document.getElementById('crimeTableBody').innerHTML = `
            <tr><td colspan="6" style="text-align:center; padding:2rem; color: var(--danger);">
                Failed to load crime data
            </td></tr>
        `;
    }
}

// ─── SOS Alerts Table ───────────────────────────────────────────
async function loadSOSAlerts() {
    try {
        const response = await fetch('/api/sos/?limit=20');
        const alerts = await response.json();

        const tbody = document.getElementById('sosTableBody');

        if (alerts.length === 0) {
            tbody.innerHTML = `
                <tr><td colspan="7" style="text-align:center; padding:2rem; color: var(--text-muted);">
                    No SOS alerts
                </td></tr>
            `;
            return;
        }

        tbody.innerHTML = alerts.map(a => {
            const date = new Date(a.created_at);
            const statusColor = a.status === 'active' ? 'var(--danger)' :
                               a.status === 'responded' ? 'var(--warning)' : 'var(--success)';
            return `
                <tr>
                    <td>#${a.id}</td>
                    <td>${a.username || 'Unknown'}</td>
                    <td>${a.latitude.toFixed(4)}, ${a.longitude.toFixed(4)}</td>
                    <td>${a.message || '-'}</td>
                    <td>${date.toLocaleDateString()} ${date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</td>
                    <td style="color: ${statusColor}; text-transform: capitalize; font-weight: 600;">
                        ${a.status}
                    </td>
                    <td>
                        ${a.status === 'active' ? `
                            <button class="btn btn-sm btn-glass" onclick="resolveAlert(${a.id})">
                                ✓ Resolve
                            </button>
                        ` : '—'}
                    </td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        console.error('[Admin] SOS alerts error:', err);
    }
}

// ─── Resolve SOS Alert ──────────────────────────────────────────
async function resolveAlert(alertId) {
    try {
        const response = await apiFetch(`/api/sos/${alertId}`, {
            method: 'PUT',
            body: JSON.stringify({ status: 'resolved' })
        });

        if (response && response.ok) {
            showToast('SOS alert resolved', 'success');
            loadSOSAlerts();
            loadStats();
        } else {
            showToast('Failed to resolve alert', 'error');
        }
    } catch (err) {
        showToast('Error resolving alert', 'error');
    }
}

// ─── Retrain ML Model ───────────────────────────────────────────
async function retrainModel() {
    const btn = document.getElementById('retrainBtn');
    btn.disabled = true;
    btn.innerHTML = '<div class="spinner"></div> Training...';

    try {
        const response = await apiFetch('/api/admin/retrain', {
            method: 'POST'
        });

        if (response && response.ok) {
            const data = await response.json();
            showToast(`Model retrained with ${data.records_used} records!`, 'success');
        } else {
            const err = response ? await response.json() : {};
            showToast(err.detail || 'Retraining failed', 'error');
        }
    } catch (err) {
        showToast('Error retraining model', 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🧠 Retrain ML Model';
    }
}
