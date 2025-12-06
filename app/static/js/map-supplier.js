$(function() {
    const mapContainer = $('#map');
    if (mapContainer.length === 0) { return; }

    try {
        const zonePolygons = mapContainer.data('zones');
        const map = new L.Map('map');
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);

        const drawnItems = new L.FeatureGroup();
        map.addLayer(drawnItems);

        if (zonePolygons && Array.isArray(zonePolygons) && zonePolygons.length > 0) {
            zonePolygons.forEach(polygonData => {
                if (polygonData && polygonData.length > 0) {
                    const shape = L.polygon(polygonData, { color: '#3a6d8e', weight: 3 });
                    drawnItems.addLayer(shape);
                }
            });
            // Zoom the map to fit all the drawn polygons
            map.fitBounds(drawnItems.getBounds().pad(0.1));
        } else {
            // If no zones, default to a view of the UK
            map.setView([54.5, -2.5], 6);
        }

    } catch (err) {
        console.error("Map rendering failed:", err);
        mapContainer.html('<p class="alert alert-danger">Sorry, the map could not be loaded.</p>');
    }
}); 