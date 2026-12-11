"use strict";

const container = document.getElementById("results-map");
if (container && window.L) {
    const center = [
        Number(container.dataset.latitude),
        Number(container.dataset.longitude),
    ];
    const map = L.map(container).setView(center, 11);
    const bounds = L.latLngBounds([center]);

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    for (const post of document.querySelectorAll("[data-post-latitude]")) {
        const longitude = Number(post.dataset.postLongitude);
        const nearestLongitude = longitude + 360 * Math.round((center[1] - longitude) / 360);
        const point = [Number(post.dataset.postLatitude), nearestLongitude];
        L.circleMarker(point).addTo(map);
        bounds.extend(point);
    }
    map.fitBounds(bounds, {padding: [24, 24], maxZoom: 11});
} else if (container) {
    container.textContent = "The map could not load. Results are listed below.";
}
