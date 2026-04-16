/**
 * Main application entry point.
 * Initializes all modules and binds event listeners.
 */

document.addEventListener('DOMContentLoaded', () => {
    console.log('[App] SafeRoute AI initializing...');

    // Initialize map
    initMap();

    // Initialize time controls
    initTimeControls();

    // Initialize SOS
    initSOS();

    // Load active SOS alerts
    loadActiveSOSAlerts();

    // ─── Event Listeners ────────────────────────────────────────

    // Find route button
    document.getElementById('findRouteBtn').addEventListener('click', findRoutes);

    // Clear route button
    document.getElementById('clearRouteBtn').addEventListener('click', clearRoute);

    // Toggle sidebar (mobile)
    document.getElementById('toggleSidebar').addEventListener('click', () => {
        document.getElementById('sidebar').classList.toggle('open');
    });

    // Locate me button
    document.getElementById('locateMe').addEventListener('click', locateUser);

    // Toggle heatmap button
    document.getElementById('toggleHeatmap').addEventListener('click', toggleHeatmap);

    // Heatmap toggle in sidebar
    document.getElementById('heatmapToggle').addEventListener('click', toggleHeatmap);

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.getElementById('sosModal').classList.remove('active');
            document.getElementById('sidebar').classList.remove('open');
        }
        if (e.key === 'h' && !e.ctrlKey && !e.target.matches('input, textarea')) {
            toggleHeatmap();
        }
    });

    console.log('[App] SafeRoute AI ready! 🛡️');
});
