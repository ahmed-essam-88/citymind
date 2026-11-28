"use client";
import { useEffect, useRef } from "react";
import { CAT_COLOR, PRIORITY_COLOR } from "@/lib/api";

export type Pt = { id: number; lat: number; lon: number; title: string; status: string; priority: string; category: string; category_name: string; weight: number };
type Props = {
  points?: Pt[]; hoods?: any; heat?: boolean; cluster?: boolean; showHoods?: boolean; density?: { lat: number; lon: number; count: number }[];
  picker?: { lat: number; lon: number } | null; onPick?: (lat: number, lon: number) => void; onSelect?: (id: number) => void;
  flyTo?: { lat: number; lon: number; z?: number; key?: number } | null; me?: { lat: number; lon: number } | null; height?: string;
  center?: [number, number]; zoom?: number;
};

export default function MapView(p: Props) {
  const el = useRef<HTMLDivElement>(null);
  const st = useRef<any>({});
  const cb = useRef({ onPick: p.onPick, onSelect: p.onSelect });
  cb.current = { onPick: p.onPick, onSelect: p.onSelect };

  useEffect(() => {
    let dead = false;
    (async () => {
      const L: any = (await import("leaflet")).default || (await import("leaflet"));
      (window as any).L = L;
      await import("leaflet.markercluster");
      await import("leaflet.heat");
      if (dead || !el.current || st.current.map) return;
      const map = L.map(el.current, { center: p.center || [30.0444, 31.2357], zoom: p.zoom || 11, zoomControl: true });
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }).addTo(map);
      map.on("click", (e: any) => cb.current.onPick?.(e.latlng.lat, e.latlng.lng));
      st.current = { map, L, markers: null, heat: null, hoods: null, picker: null, me: null, dens: null };
      st.current.ready = true;
      draw();
    })();
    return () => { dead = true; st.current.map?.remove(); st.current = {}; };
    // eslint-disable-next-line
  }, []);

  function draw() {
    const s = st.current;
    if (!s.ready) return;
    const { map, L } = s;
    s.markers && map.removeLayer(s.markers);
    s.heat && map.removeLayer(s.heat);
    s.hoods && map.removeLayer(s.hoods);
    s.dens && map.removeLayer(s.dens);
    const pts = p.points || [];
    if (p.heat && pts.length) { s.heat = L.heatLayer(pts.map((x) => [x.lat, x.lon, x.weight]), { radius: 28, blur: 22, maxZoom: 16 }).addTo(map); }
    if (!p.heat || p.cluster) {
      const group = p.cluster ? L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 50 }) : L.layerGroup();
      pts.forEach((x) => {
        const color = CAT_COLOR[x.category] || "#64748b";
        const icon = L.divIcon({ className: "pin", iconSize: [22, 22], iconAnchor: [11, 11],
          html: `<div style="width:22px;height:22px;border-radius:50%;background:${color};border:3px solid ${PRIORITY_COLOR[x.priority]};box-shadow:0 1px 4px #0006;opacity:${["resolved", "closed"].includes(x.status) ? 0.45 : 1}"></div>` });
        const m = L.marker([x.lat, x.lon], { icon });
        const d = document.createElement("div");
        d.innerHTML = `<b></b><br/><small></small><br/>`;
        (d.querySelector("b") as HTMLElement).textContent = x.title;
        (d.querySelector("small") as HTMLElement).textContent = `${x.category_name} · ${x.status.replace("_", " ")} · ${x.priority}`;
        const a = document.createElement("a"); a.textContent = "Open report"; a.href = `/reports/${x.id}`; a.style.color = "#0891b2"; a.style.fontWeight = "600"; d.appendChild(a);
        m.bindPopup(d);
        m.on("click", () => cb.current.onSelect?.(x.id));
        group.addLayer(m);
      });
      s.markers = group.addTo(map);
    }
    if (p.density?.length) {
      const max = Math.max(...p.density.map((d) => d.count));
      s.dens = L.layerGroup(p.density.map((d) => L.circle([d.lat, d.lon], { radius: 150, color: "#dc2626", weight: 1, fillOpacity: 0.12 + 0.5 * (d.count / max) }).bindTooltip(`${d.count} report(s)`))).addTo(map);
    }
    if (p.showHoods && p.hoods?.features?.length) {
      s.hoods = L.geoJSON(p.hoods, { style: { color: "#0e7490", weight: 2, fillOpacity: 0.04, dashArray: "4" }, onEachFeature: (f: any, l: any) => l.bindTooltip(f.properties.name + (f.properties.is_demo ? " (demo)" : ""), { sticky: true }) }).addTo(map);
    }
  }
  useEffect(draw, [p.points, p.heat, p.cluster, p.showHoods, p.hoods, p.density]);

  useEffect(() => {
    const s = st.current; if (!s.ready) return;
    s.picker && s.map.removeLayer(s.picker);
    if (p.picker) s.picker = s.L.marker([p.picker.lat, p.picker.lon]).addTo(s.map);
  }, [p.picker]);
  useEffect(() => {
    const s = st.current; if (!s.ready) return;
    s.me && s.map.removeLayer(s.me);
    if (p.me) s.me = s.L.circleMarker([p.me.lat, p.me.lon], { radius: 8, color: "#fff", weight: 3, fillColor: "#2563eb", fillOpacity: 1 }).bindTooltip("You are here").addTo(s.map);
  }, [p.me]);
  useEffect(() => { const s = st.current; if (s.ready && p.flyTo) s.map.flyTo([p.flyTo.lat, p.flyTo.lon], p.flyTo.z || 16); }, [p.flyTo]);
  // fit once when points first arrive
  useEffect(() => {
    const s = st.current; if (!s.ready || s.fitted || !p.points?.length || p.flyTo) return;
    s.fitted = true; s.map.fitBounds(s.L.latLngBounds(p.points.map((x) => [x.lat, x.lon])).pad(0.2), { maxZoom: 15 });
  }, [p.points]);

  return <div ref={el} style={{ height: p.height || "100%", width: "100%", minHeight: 300 }} className="z-0 rounded-xl" />;
}
