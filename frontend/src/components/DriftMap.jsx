import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import L from "leaflet";
import "leaflet.heat";

// Fix default icon paths for webpack
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

// CartoDB Voyager tiles — clean, ocean-friendly
const TILE_URL = "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png";
const TILE_ATTR =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/attributions">CARTO</a>';

function debrisColor(density) {
  if (density >= 5000) return "#c62828";
  if (density >= 1500) return "#ef6c00";
  if (density >= 500) return "#f9a825";
  return "#1565c0";
}

function priorityColor(priority) {
  switch (priority) {
    case "critical":
      return "#d63636";
    case "high":
      return "#e07a00";
    case "medium":
      return "#0f8ea6";
    default:
      return "#7a8b92";
  }
}

const DriftMap = forwardRef(function DriftMap(
  { debris = [], gyres = [], zones = [], selected, simulation, layers, onPick },
  ref
) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRefs = useRef({
    debris: null,
    gyres: null,
    zones: null,
    selectedMarker: null,
    meanPath: null,
    ensemble: null,
    envelope: null,
    heat: null,
  });

  useImperativeHandle(ref, () => ({
    flyTo(lat, lon, zoom = 5) {
      if (mapRef.current) mapRef.current.flyTo([lat, lon], zoom, { duration: 1.0 });
    },
  }));

  // Init map
  useEffect(() => {
    if (mapRef.current || !containerRef.current) return;
    const map = L.map(containerRef.current, {
      center: [15, 0],
      zoom: 2,
      minZoom: 2,
      worldCopyJump: true,
      zoomControl: true,
      attributionControl: true,
    });
    L.tileLayer(TILE_URL, { attribution: TILE_ATTR, maxZoom: 10 }).addTo(map);
    mapRef.current = map;

    map.on("click", (e) => {
      onPick(e.latlng.lat, e.latlng.lng, { kind: "map-click" });
    });

    // legend
    const legend = L.control({ position: "bottomleft" });
    legend.onAdd = function () {
      const div = L.DomUtil.create("div", "dc-panel");
      div.style.fontSize = "11px";
      div.style.padding = "10px 12px";
      div.style.lineHeight = "1.5";
      div.style.maxWidth = "220px";
      div.style.backgroundColor = "rgba(255,255,255,0.95)";
      div.innerHTML = `
        <div style="font-weight:600;font-family:Outfit,sans-serif;margin-bottom:6px">Legend</div>
        <div><span style="display:inline-block;width:10px;height:10px;background:#c62828;border-radius:50%;margin-right:6px"></span>Debris 5000+ items/km²</div>
        <div><span style="display:inline-block;width:10px;height:10px;background:#ef6c00;border-radius:50%;margin-right:6px"></span>1500–5000</div>
        <div><span style="display:inline-block;width:10px;height:10px;background:#f9a825;border-radius:50%;margin-right:6px"></span>500–1500</div>
        <div><span style="display:inline-block;width:10px;height:10px;background:#1565c0;border-radius:50%;margin-right:6px"></span>&lt; 500</div>
        <div style="margin-top:6px;padding-top:6px;border-top:1px dashed #cbd5e1">
          <span style="display:inline-block;width:16px;height:3px;background:#0f8ea6;margin-right:6px;vertical-align:middle"></span>Predicted path
        </div>
        <div><span style="display:inline-block;width:16px;height:10px;background:rgba(15,142,166,0.18);border:1px solid #0f8ea6;margin-right:6px;vertical-align:middle"></span>Confidence envelope</div>
      `;
      return div;
    };
    legend.addTo(map);

    return () => {
      map.remove();
      mapRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Debris layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (layerRefs.current.debris) {
      map.removeLayer(layerRefs.current.debris);
      layerRefs.current.debris = null;
    }
    if (!layers.debris || debris.length === 0) return;
    const group = L.layerGroup();
    debris.forEach((d) => {
      const radius = 5 + Math.min(10, Math.log10(Math.max(1, d.density_km2)) * 2);
      const marker = L.circleMarker([d.lat, d.lon], {
        radius,
        color: debrisColor(d.density_km2),
        weight: 1.5,
        fillColor: debrisColor(d.density_km2),
        fillOpacity: 0.55,
      });
      marker.bindPopup(
        `<div style="font-family:'DM Sans',sans-serif;min-width:180px">
          <div style="font-family:'Outfit',sans-serif;font-weight:600;margin-bottom:4px">${d.note || "Observation"}</div>
          <div style="font-size:12px;color:#475569">
            <div><b>${Math.round(d.density_km2).toLocaleString()}</b> items / km²</div>
            <div style="margin-top:2px">Source: ${d.source}</div>
            <div style="margin-top:2px;font-variant-numeric:tabular-nums">${d.lat.toFixed(2)}°, ${d.lon.toFixed(2)}°</div>
          </div>
          <button data-pick="${d.id}" style="margin-top:8px;background:#0f8ea6;color:#fff;border:none;border-radius:999px;padding:4px 10px;font-size:11px;font-family:Outfit,sans-serif;cursor:pointer">Use as origin →</button>
        </div>`
      );
      marker.on("popupopen", (e) => {
        const btn = e.popup._contentNode.querySelector("button[data-pick]");
        if (btn) {
          btn.onclick = () => {
            onPick(d.lat, d.lon, { kind: "debris", ...d });
            map.closePopup();
          };
        }
      });
      group.addLayer(marker);
    });
    group.addTo(map);
    layerRefs.current.debris = group;
  }, [debris, layers.debris, onPick]);

  // Gyres layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (layerRefs.current.gyres) {
      map.removeLayer(layerRefs.current.gyres);
      layerRefs.current.gyres = null;
    }
    if (!layers.gyres || gyres.length === 0) return;
    const group = L.layerGroup();
    gyres.forEach((g) => {
      const severityColor = { critical: "#c62828", high: "#ef6c00", moderate: "#f9a825" }[g.severity] || "#ef6c00";
      const circle = L.circle([g.lat, g.lon], {
        radius: g.radius_km * 1000,
        color: severityColor,
        weight: 1,
        fillColor: severityColor,
        fillOpacity: 0.08,
        dashArray: "4 4",
      });
      circle.bindTooltip(`<b>${g.name}</b><br/>~${g.radius_km} km radius · ${g.severity}`, {
        direction: "top",
        opacity: 0.95,
      });
      group.addLayer(circle);
    });
    group.addTo(map);
    layerRefs.current.gyres = group;
  }, [gyres, layers.gyres]);

  // Zones layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (layerRefs.current.zones) {
      map.removeLayer(layerRefs.current.zones);
      layerRefs.current.zones = null;
    }
    if (!layers.zones || zones.length === 0) return;
    const group = L.layerGroup();
    zones.forEach((z) => {
      const rect = L.rectangle(
        [
          [z.lat_min, z.lon_min],
          [z.lat_max, z.lon_max],
        ],
        {
          color: "#16a34a",
          weight: 1,
          fillColor: "#16a34a",
          fillOpacity: 0.08,
        }
      );
      rect.bindTooltip(`<b>${z.name}</b><br/>${z.category} · weight ${z.weight}`, {
        direction: "top",
        opacity: 0.95,
        sticky: true,
      });
      group.addLayer(rect);
    });
    group.addTo(map);
    layerRefs.current.zones = group;
  }, [zones, layers.zones]);

  // Selected origin marker
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    if (layerRefs.current.selectedMarker) {
      map.removeLayer(layerRefs.current.selectedMarker);
      layerRefs.current.selectedMarker = null;
    }
    if (!selected) return;
    const pulsingIcon = L.divIcon({
      className: "",
      html: `
        <div style="position:relative">
          <div style="width:16px;height:16px;border-radius:50%;background:#0f8ea6;border:3px solid #fff;box-shadow:0 0 0 2px #0f8ea6, 0 2px 8px rgba(0,0,0,0.3)"></div>
          <div style="position:absolute;inset:-8px;border-radius:50%;border:2px solid #0f8ea6;animation:pulseRing 1.4s infinite;"></div>
        </div>
      `,
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });
    const marker = L.marker([selected.lat, selected.lon], { icon: pulsingIcon, interactive: false });
    marker.addTo(map);
    layerRefs.current.selectedMarker = marker;
  }, [selected]);

  // Simulation rendering
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    // clear prev
    ["meanPath", "ensemble", "envelope", "heat"].forEach((k) => {
      if (layerRefs.current[k]) {
        map.removeLayer(layerRefs.current[k]);
        layerRefs.current[k] = null;
      }
    });
    if (!simulation) return;
    const { result, hotspot_points } = simulation;

    // envelope polygon (lo line then reversed hi line)
    if (layers.envelope) {
      const env = result.envelope;
      const loPts = env.map((e) => [e.lat_lo, e.lon_lo]);
      const hiPts = env.map((e) => [e.lat_hi, e.lon_hi]).reverse();
      const poly = L.polygon([[...loPts, ...hiPts]], {
        color: "#0f8ea6",
        weight: 1,
        fillColor: "#0f8ea6",
        fillOpacity: 0.14,
        dashArray: "2 4",
      });
      poly.addTo(map);
      layerRefs.current.envelope = poly;
    }

    // ensemble thin polylines
    if (layers.ensemble) {
      const group = L.layerGroup();
      result.ensemble.forEach((track) => {
        const pts = track.map((p) => [p.lat, p.lon]);
        L.polyline(pts, { color: "#0f8ea6", weight: 1, opacity: 0.35 }).addTo(group);
      });
      group.addTo(map);
      layerRefs.current.ensemble = group;
    }

    // mean path
    const meanPts = result.mean_path.map((p) => [p.lat, p.lon]);
    const meanLine = L.polyline(meanPts, {
      color: "#0f8ea6",
      weight: 4,
      opacity: 0.95,
      lineCap: "round",
    });
    // End marker (arrow-ish)
    const end = meanPts[meanPts.length - 1];
    const endIcon = L.divIcon({
      className: "",
      html: `<div style="width:14px;height:14px;border-radius:50%;background:#c62828;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.3)"></div>`,
      iconSize: [20, 20],
      iconAnchor: [10, 10],
    });
    const endMarker = L.marker(end, { icon: endIcon }).bindTooltip(
      `Predicted end (day ${Math.round(result.total_hours / 24)})`,
      { direction: "top" }
    );
    const group = L.layerGroup([meanLine, endMarker]);
    group.addTo(map);
    layerRefs.current.meanPath = group;

    // Heatmap of hotspot points
    if (layers.hotspots && hotspot_points && hotspot_points.length > 0) {
      const heat = L.heatLayer(
        hotspot_points.map((p) => [p.lat, p.lon, p.weight || 1]),
        { radius: 25, blur: 20, max: 1.0, gradient: { 0.2: "#0f8ea6", 0.5: "#f9a825", 0.8: "#ef6c00", 1.0: "#c62828" } }
      );
      heat.addTo(map);
      layerRefs.current.heat = heat;
    }

    // Fit bounds to path + origin
    const bounds = L.latLngBounds(meanPts);
    if (selected) bounds.extend([selected.lat, selected.lon]);
    map.flyToBounds(bounds.pad(0.3), { duration: 1.0, maxZoom: 5 });
  }, [simulation, layers.envelope, layers.ensemble, layers.hotspots, selected]);

  return (
    <div className="w-full h-full" style={{ minHeight: 400 }}>
      <div ref={containerRef} className="w-full h-full" data-testid="driftcast-map" />
    </div>
  );
});

export default DriftMap;
