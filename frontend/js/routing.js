/**
 * Route finding and display using the Dijkstra-based backend API.
 * Handles route requests, result rendering, and route highlighting.
 */

let currentRoutes = [];
let activeRouteIndex = 0;

// ─── Find Routes ────────────────────────────────────────────────
async function findRoutes() {
    const startVal = document.getElementById('startInput').value;
    const endVal = document.getElementById('endInput').value;

    if (!startVal || !endVal) {
        showToast('Please set both start and end points on the map', 'warning');
        return;
    }

    const [startLat, startLng] = startVal.split(',').map(s => parseFloat(s.trim()));
    const [endLat, endLng] = endVal.split(',').map(s => parseFloat(s.trim()));

    const hourSelect = document.getElementById('hourSelect');
    const daySelect = document.getElementById('daySelect');

    const now = new Date();
    const hour = hourSelect.value !== '' ? parseInt(hourSelect.value) : now.getHours();
    const dayOfWeek = parseInt(daySelect.value);
    const month = now.getMonth() + 1;

    const btn = document.getElementById('findRouteBtn');
    btn.disabled = true;
    btn.innerHTML = '<div class="spinner"></div> Finding routes...';

    try {
        const response = await fetch('/api/routes/find', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                start_lat: startLat,
                start_lng: startLng,
                end_lat: endLat,
                end_lng: endLng,
                hour: hour,
                day_of_week: dayOfWeek,
                month: month
            })
        });

        const data = await response.json();

        if (data.routes && data.routes.length > 0) {
            currentRoutes = data.routes;
            displayRoutes(data.routes);
            drawRoutes(data.routes);
            showToast(`Found ${data.routes.length} route(s)!`, 'success');
        } else {
            showToast('No routes found. Try different points.', 'warning');
        }

    } catch (err) {
        showToast('Failed to find routes. Check server connection.', 'error');
        console.error('[Routing] Error:', err);
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🔍 Find Safest Route';
    }
}

// ─── Display Route Cards in Sidebar ─────────────────────────────
function displayRoutes(routes) {
    const section = document.getElementById('routeResultsSection');
    const container = document.getElementById('routeResults');
    section.style.display = 'block';
    container.innerHTML = '';

    routes.forEach((route, index) => {
        const cardClass = index === 0 ? 'safest' : (index === 1 ? 'balanced' : 'fastest');
        const isActive = index === activeRouteIndex;

        const card = document.createElement('div');
        card.className = `route-card ${cardClass} ${isActive ? 'active' : ''}`;
        card.innerHTML = `
            <div class="route-card-header">
                <h5>${route.label}</h5>
                <span class="risk-badge ${route.risk_level}">${route.risk_level}</span>
            </div>
            <div class="route-card-stats">
                <div class="route-stat">
                    Distance: <strong>${route.distance_km} km</strong>
                </div>
                <div class="route-stat">
                    Avg Risk: <strong>${route.avg_risk.toFixed(1)}</strong>
                </div>
                <div class="route-stat">
                    Total Risk: <strong>${route.total_risk.toFixed(0)}</strong>
                </div>
                <div class="route-stat">
                    Points: <strong>${route.points.length}</strong>
                </div>
            </div>
        `;

        card.addEventListener('click', () => {
            activeRouteIndex = index;
            highlightRoute(index);
            // Update active card
            container.querySelectorAll('.route-card').forEach((c, i) => {
                c.classList.toggle('active', i === index);
            });
        });

        container.appendChild(card);
    });
}

// ─── Draw Routes on Map ─────────────────────────────────────────
function drawRoutes(routes) {
    // Clear existing route layers
    routeLayers.forEach(layer => map.removeLayer(layer));
    routeLayers = [];

    // Draw routes in reverse order so safest is on top
    for (let i = routes.length - 1; i >= 0; i--) {
        const route = routes[i];
        const coords = route.points.map(p => [p.lat, p.lng]);

        // Background line (wider, more transparent)
        const bgLine = L.polyline(coords, {
            color: route.color,
            weight: i === activeRouteIndex ? 10 : 6,
            opacity: i === activeRouteIndex ? 0.3 : 0.15,
            lineJoin: 'round',
            lineCap: 'round'
        }).addTo(map);

        // Foreground line
        const fgLine = L.polyline(coords, {
            color: route.color,
            weight: i === activeRouteIndex ? 5 : 3,
            opacity: i === activeRouteIndex ? 1 : 0.5,
            lineJoin: 'round',
            lineCap: 'round',
            dashArray: i === 0 ? null : '8 6'
        }).addTo(map);

        fgLine.bindPopup(`
            <h4>${route.label}</h4>
            <p><strong>Distance:</strong> ${route.distance_km} km</p>
            <p><strong>Avg Risk:</strong> ${route.avg_risk.toFixed(1)}/100</p>
            <p><strong>Risk Level:</strong> ${route.risk_level.toUpperCase()}</p>
        `);

        routeLayers.push(bgLine, fgLine);
    }

    // Fit map to show all routes
    if (routes.length > 0) {
        const allCoords = routes.flatMap(r => r.points.map(p => [p.lat, p.lng]));
        const bounds = L.latLngBounds(allCoords);
        map.fitBounds(bounds, { padding: [60, 60] });
    }
}

// ─── Highlight Active Route ─────────────────────────────────────
function highlightRoute(index) {
    // Redraw to update styling
    drawRoutes(currentRoutes);
}

// ─── Populate Time Controls ─────────────────────────────────────
function initTimeControls() {
    const hourSelect = document.getElementById('hourSelect');
    const now = new Date();

    for (let h = 0; h < 24; h++) {
        const option = document.createElement('option');
        option.value = h;
        const period = h < 12 ? 'AM' : 'PM';
        const displayHour = h === 0 ? 12 : (h > 12 ? h - 12 : h);
        option.textContent = `${displayHour}:00 ${period}`;
        if (h === now.getHours()) option.selected = true;
        hourSelect.appendChild(option);
    }

    // Set current day
    const daySelect = document.getElementById('daySelect');
    const today = (now.getDay() + 6) % 7; // Convert to Monday=0
    daySelect.value = today;
}
