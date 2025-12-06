// This function will run once the page's HTML is fully loaded.
$(function () {
    // Find the map container element in the HTML
    const mapContainer = $('#map');

    // If the map container doesn't exist on the page, stop running the script.
    if (mapContainer.length === 0) {
        return;
    }
    try {
        const latlngs = mapContainer.data('polygon');
        const ng_eastings = mapContainer.data('ng-eastings');
        const ng_northings = mapContainer.data('ng-northings');

        const mapOptions = {
            minZoom: 7,
            maxZoom: 20,
            zoom: 20,
            maxBounds: [
                [49.528423, -10.76418],
                [61.331151, 1.9134116]
            ],
            attributionControl: false,
            zoomControl: false
        };
        const map = L.map('map', mapOptions);

        
        // Use the standard OpenStreetMap tile layer
        var basemap = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);
        
        // Create the polygon shape from our data
        const shape = L.polygon(latlngs, {
            color: '#970d2c',
            weight: 3
        }).addTo(map);
        
        // Zoom and center the map to fit the polygon shape
        map.fitBounds(shape.getBounds());


    } catch (err) {
        console.error("Map rendering failed:", err);
        mapContainer.html('<p class="text-danger p-3">Sorry, the map could not be loaded.</p>');
    }
});