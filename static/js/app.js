"use strict";

// ---- DOM ---------------------------------------------------------------
const $ = (id) => document.getElementById(id);
const els = {
  route: $("route"),
  pv: $("processVariance"), pvVal: $("pvVal"),
  mv: $("measurementVariance"), mvVal: $("mvVal"),
  smoother: $("useSmoother"),
  injectNoise: $("injectNoise"),
  noiseRow: $("noiseRow"), noiseM: $("injectNoiseM"), noiseVal: $("noiseVal"),
  runBtn: $("runBtn"), status: $("status"),
  metrics: $("metrics"), log: $("log"),
};

// ---- Map ---------------------------------------------------------------
const map = L.map("map").setView([39.9, 116.4], 13);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);
let mapLayers = [];

function clearMap() {
  mapLayers.forEach((l) => map.removeLayer(l));
  mapLayers = [];
}

function drawMap(raw, filtered) {
  clearMap();
  const rawLL = raw.map((p) => [p.lat, p.lon]);
  const filtLL = filtered.map((p) => [p.lat, p.lon]);
  const rawLine = L.polyline(rawLL, { color: "#ef4444", weight: 2, opacity: 0.65 });
  const filtLine = L.polyline(filtLL, { color: "#3b82f6", weight: 3, opacity: 0.9 });
  const start = L.circleMarker(filtLL[0], {
    radius: 7, color: "#fff", weight: 2, fillColor: "#22c55e", fillOpacity: 1,
  });
  const end = L.circleMarker(filtLL[filtLL.length - 1], {
    radius: 7, color: "#fff", weight: 2, fillColor: "#ef4444", fillOpacity: 1,
  });
  [rawLine, filtLine, start, end].forEach((l) => { l.addTo(map); mapLayers.push(l); });
  map.fitBounds(rawLine.getBounds(), { padding: [20, 20] });
}

// ---- Charts ------------------------------------------------------------
Chart.defaults.color = "#94a3b8";
Chart.defaults.borderColor = "rgba(148,163,184,0.15)";
const charts = {};

function lineChart(canvasId, datasets, xTitle, yTitle, isScatter) {
  if (charts[canvasId]) charts[canvasId].destroy();
  charts[canvasId] = new Chart($(canvasId).getContext("2d"), {
    type: isScatter ? "scatter" : "line",
    data: { datasets },
    options: {
      animation: false,
      maintainAspectRatio: false,
      parsing: false,
      elements: { point: { radius: 0 } },
      plugins: { legend: { display: datasets.length > 1, labels: { boxWidth: 12 } } },
      scales: {
        x: { type: "linear", title: { display: true, text: xTitle } },
        y: { title: { display: true, text: yTitle } },
      },
    },
  });
}

function drawCharts(series, raw, filtered) {
  const t = series.time_seconds;
  const pts = (ys) => t.map((x, i) => ({ x, y: ys[i] }));

  lineChart("correctionChart",
    [{ label: "보정 거리 (m)", data: pts(series.correction_m), borderColor: "#f59e0b", borderWidth: 1.5, showLine: true }],
    "시간 (초)", "미터");

  lineChart("speedChart", [
    { label: "원본", data: pts(series.raw_speed_mps), borderColor: "#ef4444", borderWidth: 1, showLine: true },
    { label: "필터 결과", data: pts(series.filtered_speed_mps), borderColor: "#3b82f6", borderWidth: 1.5, showLine: true },
  ], "시간 (초)", "m/s");

  // Offline XY: recompute local meters from returned lat/lon (origin = first raw point)
  const R = 6371000, lat0 = raw[0].lat, lon0 = raw[0].lon, c = Math.cos((lat0 * Math.PI) / 180);
  const toXY = (p) => ({ x: R * ((p.lon - lon0) * Math.PI) / 180 * c, y: R * ((p.lat - lat0) * Math.PI) / 180 });
  lineChart("xyChart", [
    { label: "원본", data: raw.map(toXY), borderColor: "#ef4444", borderWidth: 1, showLine: true },
    { label: "필터 결과", data: filtered.map(toXY), borderColor: "#3b82f6", borderWidth: 1.5, showLine: true },
  ], "동쪽 (m)", "북쪽 (m)", true);
}

// ---- Metrics -----------------------------------------------------------
const fmtDist = (m) => (m >= 1000 ? (m / 1000).toFixed(2) + " km" : m.toFixed(0) + " m");
function fmtDuration(s) {
  const mm = Math.floor(s / 60), ss = Math.round(s % 60);
  return `${mm}m ${ss}s`;
}

function drawMetrics(meta, metrics) {
  const cards = [
    ["GPS 점 개수", meta.num_points],
    ["이동 시간", fmtDuration(meta.duration_seconds)],
    ["원본 거리", fmtDist(metrics.raw_path_length_m)],
    ["필터 후 거리", fmtDist(metrics.filtered_path_length_m)],
    ["평균 보정", metrics.average_correction_m.toFixed(1) + " m"],
    ["최대 보정", metrics.max_correction_m.toFixed(1) + " m"],
    ["흔들림 감소", metrics.jitter_reduction_percent.toFixed(1) + " %"],
  ];
  els.metrics.innerHTML = cards
    .map(([k, v]) => `<div class="card"><div class="k">${k}</div><div class="v">${v}</div></div>`)
    .join("");
}

// ---- Run ---------------------------------------------------------------
async function run() {
  els.runBtn.disabled = true;
  els.status.classList.remove("error");
  els.status.textContent = "필터 실행 중...";
  const params = new URLSearchParams({
    route: els.route.value,
    process_variance: els.pv.value,
    measurement_variance: els.mv.value,
    use_smoother: els.smoother.checked,
    inject_noise_m: els.injectNoise.checked ? els.noiseM.value : 0,
  });
  try {
    const resp = await fetch("/api/run?" + params.toString());
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || ("HTTP " + resp.status));
    drawMap(data.raw, data.filtered);
    drawCharts(data.series, data.raw, data.filtered);
    drawMetrics(data.meta, data.metrics);
    els.log.textContent = data.logs.join("\n");
    els.status.textContent = `완료: ${data.meta.num_points}개 GPS 점`;
  } catch (err) {
    els.status.textContent = "오류: " + err.message;
    els.status.classList.add("error");
    els.log.textContent = String(err);
  } finally {
    els.runBtn.disabled = false;
  }
}

// ---- Wiring ------------------------------------------------------------
function syncLabels() {
  els.pvVal.textContent = Number(els.pv.value).toFixed(2);
  els.mvVal.textContent = Number(els.mv.value).toFixed(0);
  els.noiseVal.textContent = Number(els.noiseM.value).toFixed(0);
}
[els.pv, els.mv, els.noiseM].forEach((s) => s.addEventListener("input", syncLabels));
els.injectNoise.addEventListener("change", () => {
  els.noiseRow.classList.toggle("hidden", !els.injectNoise.checked);
});
els.runBtn.addEventListener("click", run);

syncLabels();
run();
