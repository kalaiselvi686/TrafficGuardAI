// Reusable Google Maps integration helper for TrafficGuard AI
// Supports:
//  1. Full Google Maps JavaScript API (with TrafficLayer, Directions, Places) when a real API key is set.
//  2. Working keyless Google Maps embed iframe + deep links when no API key is configured yet.
window.TrafficGuardGMaps = (function () {
  let loadPromise = null;

  const DARK_MAP_STYLE = [
    { elementType: "geometry", stylers: [{ color: "#0c1a33" }] },
    { elementType: "labels.text.stroke", stylers: [{ color: "#081227" }] },
    { elementType: "labels.text.fill", stylers: [{ color: "#8fb0dc" }] },
    { featureType: "road", elementType: "geometry", stylers: [{ color: "#1d3557" }] },
    { featureType: "road.highway", elementType: "geometry", stylers: [{ color: "#2563eb" }] },
    { featureType: "water", elementType: "geometry", stylers: [{ color: "#050c1b" }] },
    { featureType: "poi.park", elementType: "geometry", stylers: [{ color: "#102a2e" }] },
  ];

  function load(apiKey) {
    if (!apiKey) {
      return Promise.reject(new Error("GOOGLE_MAPS_API_KEY is not configured."));
    }
    if (window.google && window.google.maps) {
      return Promise.resolve(window.google.maps);
    }
    if (loadPromise) return loadPromise;

    loadPromise = new Promise((resolve, reject) => {
      window.gm_authFailure = function () {
        const err = new Error("Google Maps rejected the API key (gm_authFailure). Check key restrictions, enabled APIs, and billing.");
        reject(err);
      };
      const script = document.createElement("script");
      script.src =
        "https://maps.googleapis.com/maps/api/js?key=" +
        encodeURIComponent(apiKey) +
        "&libraries=places";
      script.async = true;
      script.defer = true;
      script.onload = () => resolve(window.google.maps);
      script.onerror = () => {
        loadPromise = null;
        reject(new Error("Failed to load Google Maps JS API. Check your API key and network."));
      };
      document.head.appendChild(script);
    });
    return loadPromise;
  }

  function directionsUrl(originLat, originLon, destLat, destLon) {
    return (
      `https://www.google.com/maps/dir/?api=1` +
      `&origin=${encodeURIComponent(originLat + "," + originLon)}` +
      `&destination=${encodeURIComponent(destLat + "," + destLon)}` +
      `&travelmode=driving`
    );
  }

  function searchUrl(lat, lon, query) {
    const q = query ? `${query}` : `${lat},${lon}`;
    return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}`;
  }

  function createDarkMap(containerEl, lat, lon, zoom) {
    return new google.maps.Map(containerEl, {
      center: { lat: Number(lat), lng: Number(lon) },
      zoom: Number(zoom || 12),
      styles: DARK_MAP_STYLE,
      mapTypeControl: true,
      streetViewControl: false,
      fullscreenControl: true,
    });
  }

  // Render a real working Google Map iframe (no API key required!) plus an optional
  // compact banner explaining how to upgrade to the full JS API (Traffic Layer / Places).
  function showSetupNotice(containerEl, opts) {
    const o = opts || {};
    const lat = o.lat ?? 12.9716;
    const lon = o.lon ?? 77.5946;
    const zoom = o.zoom ?? 12;
    let iframeSrc = `https://maps.google.com/maps?q=${encodeURIComponent(lat + "," + lon)}&z=${zoom}&output=embed`;
    let openUrl = searchUrl(lat, lon);
    if (o.originLat != null && o.originLon != null && o.destLat != null && o.destLon != null) {
      iframeSrc = `https://maps.google.com/maps?saddr=${encodeURIComponent(o.originLat + "," + o.originLon)}&daddr=${encodeURIComponent(o.destLat + "," + o.destLon)}&output=embed`;
      openUrl = directionsUrl(o.originLat, o.originLon, o.destLat, o.destLon);
    } else if (o.query) {
      iframeSrc = `https://maps.google.com/maps?q=${encodeURIComponent(o.query)}&z=${zoom}&output=embed`;
      openUrl = searchUrl(lat, lon, o.query);
    }

    containerEl.innerHTML = `
      <div class="d-flex flex-column h-100" style="border-radius:12px; overflow:hidden;">
        <div class="px-3 py-2 small d-flex flex-wrap align-items-center justify-content-between gap-2"
             style="background:rgba(14,29,58,0.95); border-bottom:1px solid rgba(56,189,248,0.25);">
          <span class="text-info">
            <i class="bi bi-google me-1"></i>
            <strong>Google Maps Preview Mode</strong> — no valid API key set yet.
            Add a real 39-char <code>AIza...</code> key in <code>django_app/.env</code> for Live Traffic Layer &amp; Places API.
          </span>
          <a href="${openUrl}" target="_blank" rel="noopener" class="btn btn-sm btn-outline-light py-0 px-2">
            Open Full Google Maps ↗
          </a>
        </div>
        <iframe
          src="${iframeSrc}"
          style="border:0; width:100%; flex:1; min-height:320px;"
          loading="lazy"
          referrerpolicy="no-referrer-when-downgrade"
          allowfullscreen
          title="Google Maps Preview"></iframe>
      </div>`;
  }

  // Free, no-API-key, no-watermark Leaflet basemap layers (Esri ArcGIS public tiles)
  function addLeafletBaseLayers(map) {
    const darkBase = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
      { maxZoom: 16, attribution: "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, OpenStreetMap contributors" }
    );
    const darkLabels = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
      { maxZoom: 16 }
    );
    const darkGroup = L.layerGroup([darkBase, darkLabels]);

    const street = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
      { maxZoom: 19, attribution: "Tiles &copy; Esri &mdash; Source: Esri, OpenStreetMap contributors" }
    ).addTo(map);

    const satellite = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      { maxZoom: 19, attribution: "Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics" }
    );

    L.control.layers({
      "Street Map": street,
      "Dark City Map": darkGroup,
      "Satellite": satellite,
    }).addTo(map);
  }

  return { load, directionsUrl, searchUrl, createDarkMap, showSetupNotice, addLeafletBaseLayers, DARK_MAP_STYLE };
})();
