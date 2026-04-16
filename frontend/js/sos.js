/**
 * SOS Alert functionality with live location sharing.
 */

let userLocation = null;

// ─── SOS Button Handler ─────────────────────────────────────────
function initSOS() {
    const sosButton = document.getElementById('sosButton');
    const sosModal = document.getElementById('sosModal');
    const closeSosModal = document.getElementById('closeSosModal');
    const cancelSos = document.getElementById('cancelSos');
    const confirmSos = document.getElementById('confirmSos');

    // Open SOS modal
    sosButton.addEventListener('click', () => {
        if (!isLoggedIn()) {
            showToast('Please login to use SOS feature', 'warning');
            setTimeout(() => { window.location.href = '/login'; }, 1500);
            return;
        }

        sosModal.classList.add('active');
        getUserLocation();
    });

    // Close modal
    closeSosModal.addEventListener('click', () => {
        sosModal.classList.remove('active');
    });

    cancelSos.addEventListener('click', () => {
        sosModal.classList.remove('active');
    });

    // Close on backdrop click
    sosModal.addEventListener('click', (e) => {
        if (e.target === sosModal) {
            sosModal.classList.remove('active');
        }
    });

    // Confirm SOS
    confirmSos.addEventListener('click', sendSOSAlert);
}

// ─── Get User Location ──────────────────────────────────────────
function getUserLocation() {
    const display = document.getElementById('sosLocationDisplay');
    display.innerHTML = '📍 Getting your location...';

    if (!navigator.geolocation) {
        display.innerHTML = '❌ Geolocation not supported. Using map center.';
        userLocation = {
            latitude: map.getCenter().lat,
            longitude: map.getCenter().lng
        };
        return;
    }

    navigator.geolocation.getCurrentPosition(
        (pos) => {
            userLocation = {
                latitude: pos.coords.latitude,
                longitude: pos.coords.longitude
            };
            display.innerHTML = `📍 Location: ${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(5)} <span style="color: var(--success);">✓ Accurate</span>`;
        },
        (err) => {
            display.innerHTML = '⚠️ Could not get precise location. Using map center.';
            userLocation = {
                latitude: map.getCenter().lat,
                longitude: map.getCenter().lng
            };
        },
        {
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 0
        }
    );
}

// ─── Send SOS Alert ─────────────────────────────────────────────
async function sendSOSAlert() {
    const confirmBtn = document.getElementById('confirmSos');
    const message = document.getElementById('sosMessage').value;

    if (!userLocation) {
        showToast('Still getting your location. Please wait...', 'warning');
        return;
    }

    confirmBtn.disabled = true;
    confirmBtn.innerHTML = '<div class="spinner"></div> Sending...';

    try {
        const response = await apiFetch('/api/sos/', {
            method: 'POST',
            body: JSON.stringify({
                latitude: userLocation.latitude,
                longitude: userLocation.longitude,
                message: message || 'Emergency! I need help!'
            })
        });

        if (response && response.ok) {
            const data = await response.json();
            showToast('🚨 SOS Alert sent successfully! Help is on the way.', 'success');

            // Add SOS marker on map
            addSOSMarker(userLocation.latitude, userLocation.longitude, data.id);

            // Close modal
            document.getElementById('sosModal').classList.remove('active');
        } else {
            const err = response ? await response.json() : {};
            showToast(err.detail || 'Failed to send SOS alert', 'error');
        }
    } catch (err) {
        showToast('Connection error. Could not send SOS.', 'error');
    } finally {
        confirmBtn.disabled = false;
        confirmBtn.innerHTML = '🚨 Send SOS Alert';
    }
}

// ─── Add SOS Marker on Map ──────────────────────────────────────
function addSOSMarker(lat, lng, alertId) {
    const sosIcon = L.divIcon({
        className: 'sos-map-marker',
        html: `<div style="
            width: 36px; height: 36px;
            background: linear-gradient(135deg, #ef4444, #dc2626);
            border-radius: 50%;
            border: 3px solid white;
            box-shadow: 0 0 20px rgba(239,68,68,0.6);
            display: flex; align-items: center; justify-content: center;
            font-size: 16px;
            animation: sosPulse 1.5s ease-in-out infinite;
        ">🆘</div>`,
        iconSize: [36, 36],
        iconAnchor: [18, 18]
    });

    const marker = L.marker([lat, lng], { icon: sosIcon }).addTo(map);
    marker.bindPopup(`
        <h4 style="color: #ef4444;">🆘 SOS Alert #${alertId}</h4>
        <p>Emergency alert active</p>
        <p style="font-size: 0.75rem;">Location: ${lat.toFixed(5)}, ${lng.toFixed(5)}</p>
    `);

    // Pan to SOS location
    map.setView([lat, lng], 16);
}

// ─── Load Active SOS Alerts on Map ──────────────────────────────
async function loadActiveSOSAlerts() {
    try {
        const response = await fetch('/api/sos/active');
        if (response.ok) {
            const alerts = await response.json();
            alerts.forEach(alert => {
                addSOSMarkerPassive(alert.latitude, alert.longitude, alert.id, alert.username);
            });
        }
    } catch (err) {
        console.log('[SOS] Could not load active alerts');
    }
}

function addSOSMarkerPassive(lat, lng, alertId, username) {
    const sosIcon = L.divIcon({
        className: 'sos-map-marker',
        html: `<div style="
            width: 24px; height: 24px;
            background: rgba(239,68,68,0.8);
            border-radius: 50%;
            border: 2px solid white;
            box-shadow: 0 0 12px rgba(239,68,68,0.4);
            display: flex; align-items: center; justify-content: center;
            font-size: 11px;
        ">🆘</div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12]
    });

    L.marker([lat, lng], { icon: sosIcon }).addTo(map)
        .bindPopup(`<h4 style="color: #ef4444;">SOS Alert #${alertId}</h4><p>User: ${username || 'Unknown'}</p>`);
}
