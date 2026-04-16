/**
 * Leaflet Map initialization, heatmap layer, and map interactions.
 * Centers on Pune, India with dark tile layer.
 */

// ─── Map Configuration ─────────────────────────────────────────
const MAP_CONFIG = {
    center: [18.5204, 73.8567],  // Pune, India
    zoom: 13,
    minZoom: 11,
    maxZoom: 18
};

let map;
let heatmapLayer = null;
let heatmapVisible = true;
let startMarker = null;
let endMarker = null;
let routeLayers = [];
let selectionMode = 'start'; // 'start' or 'end'
let crimeMarkers = [];

// ─── Custom Map Icons ───────────────────────────────────────────
const startIcon = L.divIcon({
    className: 'custom-marker',
    html: `<div style="
        width: 28px; height: 28px; 
        background: linear-gradient(135deg, #10b981, #059669);
        border-radius: 50%; 
        border: 3px solid white;
        box-shadow: 0 2px 8px rgba(16,185,129,0.5);
        display: flex; align-items: center; justify-content: center;
        font-size: 14px;
    ">🅐</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14]
});

const endIcon = L.divIcon({
    className: 'custom-marker',
    html: `<div style="
        width: 28px; height: 28px; 
        background: linear-gradient(135deg, #ef4444, #dc2626);
        border-radius: 50%; 
        border: 3px solid white;
        box-shadow: 0 2px 8px rgba(239,68,68,0.5);
        display: flex; align-items: center; justify-content: center;
        font-size: 14px;
    ">🅑</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14]
});

// ─── Initialize Map ─────────────────────────────────────────────
function initMap() {
    map = L.map('map', {
        center: MAP_CONFIG.center,
        zoom: MAP_CONFIG.zoom,
        minZoom: MAP_CONFIG.minZoom,
        maxZoom: MAP_CONFIG.maxZoom,
        zoomControl: false
    });

    // Dark tile layer (CartoDB Dark Matter)
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 19
    }).addTo(map);

    // Add zoom control to top-left
    L.control.zoom({ position: 'topleft' }).addTo(map);

    // Map click handler for route selection
    map.on('click', handleMapClick);

    // Right-click for risk check
    map.on('contextmenu', handleRightClick);

    // Load heatmap data
    loadHeatmapData();

    console.log('[Map] Initialized with center:', MAP_CONFIG.center);
}

// ─── Map Click Handler (Route Selection) ────────────────────────
function handleMapClick(e) {
    const { lat, lng } = e.latlng;

    if (selectionMode === 'start') {
        setStartPoint(lat, lng);
        selectionMode = 'end';
    } else {
        setEndPoint(lat, lng);
        selectionMode = 'start';
    }
}

function setStartPoint(lat, lng) {
    if (startMarker) map.removeLayer(startMarker);
    startMarker = L.marker([lat, lng], { icon: startIcon }).addTo(map);
    startMarker.bindPopup(`<h4>Start Point</h4><p>${lat.toFixed(5)}, ${lng.toFixed(5)}</p>`);

    document.getElementById('startInput').value = `${lat.toFixed(5)}, ${lng.toFixed(5)}`;
    checkRouteReady();
}

function setEndPoint(lat, lng) {
    if (endMarker) map.removeLayer(endMarker);
    endMarker = L.marker([lat, lng], { icon: endIcon }).addTo(map);
    endMarker.bindPopup(`<h4>End Point</h4><p>${lat.toFixed(5)}, ${lng.toFixed(5)}</p>`);

    document.getElementById('endInput').value = `${lat.toFixed(5)}, ${lng.toFixed(5)}`;
    checkRouteReady();
}

function checkRouteReady() {
    const btn = document.getElementById('findRouteBtn');
    const startVal = document.getElementById('startInput').value;
    const endVal = document.getElementById('endInput').value;
    btn.disabled = !(startVal && endVal);
}

// ─── Right-Click Risk Check ─────────────────────────────────────
async function handleRightClick(e) {
    e.originalEvent.preventDefault();
    const { lat, lng } = e.latlng;
    const now = new Date();

    try {
        const response = await fetch(`/api/crimes/predict`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                latitude: lat,
                longitude: lng,
                hour: now.getHours(),
                day_of_week: (now.getDay() + 6) % 7, // Convert to Monday=0
                month: now.getMonth() + 1
            })
        });

        const data = await response.json();

        // Update risk meter in sidebar
        const riskMeter = document.getElementById('riskMeter');
        const riskValue = document.getElementById('riskValue');
        const riskFill = document.getElementById('riskFill');
        const riskLocation = document.getElementById('riskLocation');
        const riskHint = document.getElementById('riskHint');

        riskMeter.style.display = 'block';
        riskHint.style.display = 'none';
        riskValue.textContent = data.risk_score.toFixed(1);
        riskValue.className = `risk-meter-value ${data.risk_level}`;
        riskFill.style.width = `${data.risk_score}%`;
        riskLocation.textContent = `📍 ${lat.toFixed(4)}, ${lng.toFixed(4)} | Risk: ${data.risk_level.toUpperCase()}`;

        // Show popup on map
        L.popup()
            .setLatLng([lat, lng])
            .setContent(`
                <h4>Area Risk Assessment</h4>
                <p><strong>Risk Score:</strong> ${data.risk_score.toFixed(1)} / 100</p>
                <p><strong>Level:</strong> <span style="color: ${
                    data.risk_level === 'low' ? '#10b981' :
                    data.risk_level === 'medium' ? '#f59e0b' : '#ef4444'
                }; font-weight: 600;">${data.risk_level.toUpperCase()}</span></p>
                <p style="font-size: 0.75rem; opacity: 0.7;">At ${now.toLocaleTimeString()}</p>
            `)
            .openOn(map);

    } catch (err) {
        showToast('Failed to check area risk', 'error');
    }
}

// ─── Heatmap Layer ──────────────────────────────────────────────
async function loadHeatmapData() {
    try {
        const response = await fetch('/api/crimes/heatmap');
        const data = await response.json();

        if (data.length === 0) {
            console.log('[Map] No crime data for heatmap');
            return;
        }

        const heatData = data.map(c => [c.lat, c.lng, c.intensity]);

        heatmapLayer = L.heatLayer(heatData, {
            radius: 30,
            blur: 20,
            maxZoom: 16,
            max: 1.0,
            gradient: {
                0.0: '#1a1a2e',
                0.2: '#16213e',
                0.4: '#0f3460',
                0.5: '#f59e0b',
                0.7: '#e67e22',
                0.85: '#ef4444',
                1.0: '#ff0000'
            }
        });

        if (heatmapVisible) {
            heatmapLayer.addTo(map);
        }

        console.log(`[Map] Heatmap loaded with ${data.length} points`);
    } catch (err) {
        console.error('[Map] Failed to load heatmap:', err);
    }
}

function toggleHeatmap() {
    if (!heatmapLayer) return;

    heatmapVisible = !heatmapVisible;

    if (heatmapVisible) {
        heatmapLayer.addTo(map);
    } else {
        map.removeLayer(heatmapLayer);
    }

    // Update toggle UI
    const track = document.getElementById('heatmapTrack');
    if (track) {
        track.classList.toggle('active', heatmapVisible);
    }
}

// ─── Clear Route ────────────────────────────────────────────────
function clearRoute() {
    if (startMarker) { map.removeLayer(startMarker); startMarker = null; }
    if (endMarker) { map.removeLayer(endMarker); endMarker = null; }

    routeLayers.forEach(layer => map.removeLayer(layer));
    routeLayers = [];

    document.getElementById('startInput').value = '';
    document.getElementById('endInput').value = '';
    document.getElementById('findRouteBtn').disabled = true;
    document.getElementById('routeResultsSection').style.display = 'none';
    document.getElementById('routeResults').innerHTML = '';

    selectionMode = 'start';
}

// ─── Locate User ────────────────────────────────────────────────
function locateUser() {
    if (!navigator.geolocation) {
        showToast('Geolocation is not supported', 'error');
        return;
    }

    navigator.geolocation.getCurrentPosition(
        (pos) => {
            const { latitude, longitude } = pos.coords;
            map.setView([latitude, longitude], 15);

            L.circle([latitude, longitude], {
                radius: 100,
                color: '#6366f1',
                fillColor: '#6366f1',
                fillOpacity: 0.15,
                weight: 2
            }).addTo(map);

            L.marker([latitude, longitude], {
                icon: L.divIcon({
                    className: 'user-location',
                    html: `<div style="
                        width: 16px; height: 16px;
                        background: #6366f1;
                        border-radius: 50%;
                        border: 3px solid white;
                        box-shadow: 0 0 12px rgba(99,102,241,0.6);
                    "></div>`,
                    iconSize: [16, 16],
                    iconAnchor: [8, 8]
                })
            }).addTo(map).bindPopup('<h4>Your Location</h4>');

            showToast('Location found!', 'success');
        },
        (err) => {
            showToast('Could not get your location', 'warning');
        },
        { enableHighAccuracy: true }
    );
}
