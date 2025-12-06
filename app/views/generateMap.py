import sys
import json
import traceback
import base64
import io
from shapely.geometry import Polygon
import asyncio
from playwright.async_api import async_playwright

def GenerateGeoJson(LongLatList, name):
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": { "name": name },
                "geometry": {
                    "coordinates": [LongLatList],
                    "type": "Polygon"
                }
            }
        ]
    }

async def generate_map_image(coordinates, siteName, satalite=False):
    center = Polygon(coordinates).centroid
    geojson = GenerateGeoJson(coordinates, siteName)
    zoom = 16
    width = 1300
    height = 720

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-setuid-sandbox'])
        page = await browser.new_page()
        await page.set_viewport_size({"width": width, "height": height})

        maptiles = "server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}" if satalite else "tile.openstreetmap.org/{z}/{x}/{y}.png"
        map_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <style>
                body, html {{ margin: 0; padding: 0; height: 100%; overflow: hidden; }}
                #map {{ width: 100%; height: 100%; }}
            </style>
        </head>
        <body>
            <div id="map"></div>
            <script>
                const map = L.map('map');
                map.setView([{center.x}, {center.y}], {zoom});
                L.tileLayer('https://{maptiles}', {{
                    attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                }}).addTo(map);
                const geojsonData = {json.dumps(geojson)};
                if (geojsonData) {{
                    const layer = L.geoJSON(geojsonData).addTo(map);
                    map.fitBounds(layer.getBounds());
                    setTimeout(() => {{ window.mapReady = true; }}, 1000);
                }} else {{
                    setTimeout(() => {{ window.mapReady = true; }}, 1000);
                }}
            </script>
        </body>
        </html>
        """

        await page.set_content(map_html, wait_until='networkidle')
        await page.wait_for_function('window.mapReady === true', timeout=30000)
        map_element = page.locator('#map')
        image_buffer = await map_element.screenshot(type='png')
        await browser.close()
        return image_buffer

def main():
    try:
        input_data = json.load(sys.stdin)
        coordinates = input_data.get('coordinates', [[51.5074, -0.1278], [51.5075, -0.1279], [51.5076, -0.1277], [51.5074, -0.1278]])
        site_name = input_data.get('site_name', "notpaassed")
        satalite = input_data.get('satalite', False)
        client = input_data.get('client_id', 0)
        survey_id = input_data.get('survey_id', 0)
        filename = "satellite_map.png" if satalite else "map.png"
        
        image_bytes = asyncio.run(generate_map_image(coordinates, site_name, satalite))
            
        with open(f"/var/www/storm.utilityintel.co.uk/html/uploads/survey_files/client_{client}/survey_{survey_id}/{filename}", "wb") as f:
            f.write(image_bytes)
        
    except Exception as E:
        traceback.print_exc(file=sys.stderr)
        print(f"something went wrong in the subprocess: {E}", file=sys.stderr)

if __name__ == "__main__":
    main()