"use strict";

const API = "/api";

const state = {
  modulation: "bpsk",
};

const MOD_COLORS = { bpsk: "#57d9c4", gmsk: "#e8a33d", afsk: "#7c9fe8" };
const MOD_LABELS = { bpsk: "BPSK", gmsk: "GMSK", afsk: "AFSK" };

// ---------- DOM refs ----------

const el = (id) => document.getElementById(id);
const fDest = el("fDest"), fSrc = el("fSrc"), fMsg = el("fMsg"), fCountry = el("fCountry");
const fSnr = el("fSnr"), vSnr = el("vSnr");
const fDoppler = el("fDoppler"), vDoppler = el("vDoppler");
const fFading = el("fFading"), vFading = el("vFading");

// ---------- Slider live labels ----------

fSnr.addEventListener("input", () => { vSnr.textContent = `${parseFloat(fSnr.value).toFixed(1)} dB`; });
fDoppler.addEventListener("input", () => { vDoppler.textContent = `${fDoppler.value} Hz`; });
fFading.addEventListener("input", () => { vFading.textContent = parseFloat(fFading.value).toFixed(2); });

// ---------- Modulation segmented control ----------

document.querySelectorAll(".seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.modulation = btn.dataset.mod;
  });
});

// ---------- Backend connectivity ----------

async function checkConnection() {
  const dot = el("connStatus"), label = el("connLabel");
  try {
    const res = await fetch(`${API}/health`);
    if (!res.ok) throw new Error("unhealthy");
    dot.className = "status-dot ok";
    label.textContent = "backend connecté";
  } catch (e) {
    dot.className = "status-dot err";
    label.textContent = "backend hors ligne";
  }
}

// ---------- Pays (coordonnees_afrique.csv) ----------

let countryMessages = {};

async function loadCountries() {
  try {
    const res = await fetch(`${API}/countries`);
    const list = await res.json();
    countryMessages = {};
    list.forEach((c, i) => {
      const value = `c${i}`;
      countryMessages[value] = c.message;
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = `${c.pays} — ${c.capitale}`;
      fCountry.appendChild(opt);
    });
  } catch (e) {
    // base non disponible : le champ message reste libre, sans bloquer l'outil
  }
}

fCountry.addEventListener("change", () => {
  if (fCountry.value && countryMessages[fCountry.value]) {
    fMsg.value = countryMessages[fCountry.value];
  }
});

// ---------- Request builder ----------

function currentParams() {
  return {
    destination: fDest.value || "CSUM",
    source: fSrc.value || "DIAMNI",
    message: fMsg.value || "",
    modulation: state.modulation,
    snr_db: parseFloat(fSnr.value),
    doppler_hz: parseFloat(fDoppler.value),
    fading_gain: parseFloat(fFading.value),
  };
}

// ---------- Run simulation ----------

el("btnRun").addEventListener("click", runSimulation);

async function runSimulation() {
  const btn = el("btnRun");
  btn.disabled = true;
  btn.textContent = "Simulation en cours…";
  try {
    const res = await fetch(`${API}/simulate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(currentParams()),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(JSON.stringify(err.detail));
    }
    const data = await res.json();
    renderResult(data);
    renderFrameHex(data.tx_frame_hex);
    drawConstellation(data.constellation);
    drawSpectrum(data.spectrum_freq, data.spectrum_db);
    drawWaveform(data.waveform_i, data.waveform_q);
  } catch (e) {
    el("decodeConsole").textContent = `Erreur: ${e.message}`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Lancer la simulation";
  }
}

function renderResult(data) {
  const badge = el("crcBadge");
  const anyOk = data.frames.some((f) => f.crc_ok);
  badge.textContent = anyOk ? "CRC OK" : "CRC ÉCHEC";
  badge.className = "badge " + (anyOk ? "ok" : "fail");

  el("decodeConsole").innerHTML = renderFramesHtml(
    data.frames, null, "Aucune trame détectée dans le flux démodulé.",
  );

  el("mBer").textContent = data.ber.toExponential(3);
  el("mErrors").textContent = `${data.errors} / ${data.bits_compared}`;
  el("mBits").textContent = data.bits_compared;
}

function escapeHtml(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// ---------- Export IQ ----------

el("btnExport").addEventListener("click", async () => {
  const res = await fetch(`${API}/simulate/iq`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(currentParams()),
  });
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `signal_${state.modulation}_${fSnr.value}dB.iq`;
  a.click();
  URL.revokeObjectURL(url);
});

// ---------- Trame brute : export (hex) ----------

let lastFrameHex = "";

function renderFrameHex(hex) {
  lastFrameHex = hex || "";
  const bytes = lastFrameHex.length / 2;
  el("frameLen").textContent = `${bytes} octets`;
  el("frameHexOut").textContent = formatHex(lastFrameHex);
}

function formatHex(hex) {
  const pairs = hex.toUpperCase().match(/.{1,2}/g);
  return pairs ? pairs.join(" ") : "";
}

function frameBuildParams() {
  return {
    destination: fDest.value || "CSUM",
    source: fSrc.value || "DIAMNI",
    message: fMsg.value || "",
  };
}

el("btnCopyHex").addEventListener("click", async () => {
  if (!lastFrameHex) return;
  await navigator.clipboard.writeText(lastFrameHex);
  const btn = el("btnCopyHex");
  const original = btn.textContent;
  btn.textContent = "Copié ✓";
  setTimeout(() => { btn.textContent = original; }, 1200);
});

el("btnDownloadFrame").addEventListener("click", async () => {
  const res = await fetch(`${API}/frame/build/download`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(frameBuildParams()),
  });
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `trame_${fDest.value || "CSUM"}_${fSrc.value || "DIAMNI"}.bin`;
  a.click();
  URL.revokeObjectURL(url);
});

// ---------- Trame brute : import / decodage ----------

const fImportHex = el("fImportHex");

el("fImportFile").addEventListener("change", async (ev) => {
  const file = ev.target.files[0];
  if (!file) return;
  const buf = await file.arrayBuffer();
  const bytes = new Uint8Array(buf);
  const hex = Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join(" ");
  fImportHex.value = hex;
});

el("btnDecodeImport").addEventListener("click", async () => {
  const btn = el("btnDecodeImport");
  const out = el("importConsole");
  const hex = fImportHex.value.trim();
  if (!hex) {
    out.textContent = "Collez une trame en hexadecimal ou chargez un fichier binaire.";
    return;
  }
  btn.disabled = true;
  btn.textContent = "Décodage…";
  try {
    const res = await fetch(`${API}/frame/decode`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ hex }),
    });
    const data = await res.json();
    if (!res.ok) {
      out.innerHTML = `<span class="fail-line">Erreur : ${escapeHtml(data.detail || "requete invalide")}</span>`;
      return;
    }
    out.innerHTML = renderFramesHtml(data.frames, data.raw_length_bytes);
  } catch (e) {
    out.innerHTML = `<span class="fail-line">Erreur : ${escapeHtml(e.message)}</span>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Décoder la trame importée";
  }
});

function renderFramesHtml(frames, rawLength, emptyMessage) {
  const lines = [];
  if (rawLength !== null && rawLength !== undefined) {
    lines.push(`<span class="label">${rawLength} octets analysés</span>`);
  }
  if (!frames || frames.length === 0) {
    lines.push(emptyMessage || "Aucune trame AX.25 valide trouvée (recherche des flags 0x7E).");
    return lines.join("\n");
  }
  frames.forEach((f, i) => {
    lines.push(`<span class="label">--- Trame ${i + 1} ---</span>`);
    lines.push(`Destination : ${escapeHtml(f.destination)}`);
    lines.push(`Source      : ${escapeHtml(f.source)}`);
    lines.push(`Control     : 0x${f.control.toString(16).padStart(2, "0")}`);
    lines.push(`PID         : 0x${f.pid.toString(16).padStart(2, "0")}`);
    lines.push(`Info        : ${escapeHtml(f.info)}`);
    lines.push(`FCS reçu    : 0x${f.fcs_received.toString(16).padStart(4, "0")}`);
    lines.push(`FCS calculé : 0x${f.fcs_calculated.toString(16).padStart(4, "0")}`);
    lines.push(`CRC         : <span class="${f.crc_ok ? "ok-line" : "fail-line"}">${f.crc_ok ? "VALIDE" : "INVALIDE"}</span>`);
  });
  return lines.join("\n");
}

// ---------- Canvas helpers ----------

function setupCanvas(canvas) {
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || canvas.width;
  const cssH = canvas.clientHeight || canvas.height;
  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w: cssW, h: cssH };
}

function drawGrid(ctx, w, h, divisions = 4) {
  ctx.strokeStyle = "#1a2029";
  ctx.lineWidth = 1;
  for (let i = 1; i < divisions; i++) {
    const x = (w / divisions) * i;
    const y = (h / divisions) * i;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }
  ctx.strokeStyle = "#212833";
  ctx.strokeRect(0.5, 0.5, w - 1, h - 1);
}

// ---------- Constellation ----------

function drawConstellation(points) {
  const { ctx, w, h } = setupCanvas(el("cvConst"));
  ctx.clearRect(0, 0, w, h);
  drawGrid(ctx, w, h);

  if (!points || points.length === 0) return;
  const maxAbs = Math.max(0.2, ...points.flat().map(Math.abs));
  const cx = w / 2, cy = h / 2;
  const scale = (Math.min(w, h) / 2 - 14) / maxAbs;

  // axes
  ctx.strokeStyle = "#2a323d";
  ctx.beginPath(); ctx.moveTo(0, cy); ctx.lineTo(w, cy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(cx, 0); ctx.lineTo(cx, h); ctx.stroke();

  ctx.fillStyle = MOD_COLORS[state.modulation] + "b0";
  points.forEach(([re, im]) => {
    ctx.beginPath();
    ctx.arc(cx + re * scale, cy - im * scale, 2, 0, Math.PI * 2);
    ctx.fill();
  });
}

// ---------- Spectrum ----------

function drawSpectrum(freqs, mags) {
  const { ctx, w, h } = setupCanvas(el("cvSpectrum"));
  ctx.clearRect(0, 0, w, h);
  drawGrid(ctx, w, h);
  if (!freqs || freqs.length === 0) return;

  const minDb = Math.min(...mags), maxDb = Math.max(...mags);
  const pad = 6;
  const range = Math.max(1, maxDb - minDb);
  const xAt = (i) => (i / (freqs.length - 1)) * w;
  const yAt = (db) => h - pad - ((db - minDb) / range) * (h - 2 * pad);

  ctx.strokeStyle = MOD_COLORS[state.modulation];
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  mags.forEach((db, i) => {
    const x = xAt(i), y = yAt(db);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();

  ctx.fillStyle = "#4d5763";
  ctx.font = "10px ui-monospace, Consolas, monospace";
  ctx.fillText(`${(freqs[0] / 1000).toFixed(1)}k`, 4, h - 4);
  ctx.textAlign = "right";
  ctx.fillText(`${(freqs[freqs.length - 1] / 1000).toFixed(1)}k Hz`, w - 4, h - 4);
  ctx.textAlign = "left";
}

// ---------- Waveform ----------

function drawWaveform(wi, wq) {
  const { ctx, w, h } = setupCanvas(el("cvWaveform"));
  ctx.clearRect(0, 0, w, h);
  drawGrid(ctx, w, h);
  if (!wi || wi.length === 0) return;

  const maxAbs = Math.max(0.2, ...wi.map(Math.abs), ...wq.map(Math.abs));
  const cy = h / 2;
  const scale = (h / 2 - 8) / maxAbs;
  const xAt = (i) => (i / (wi.length - 1)) * w;

  const plotLine = (data, color) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    data.forEach((v, i) => {
      const x = xAt(i), y = cy - v * scale;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  };
  plotLine(wi, MOD_COLORS[state.modulation]);
  plotLine(wq, "#4d5763");
}

// ---------- BER/PER sweep ----------

el("btnSweep").addEventListener("click", runSweep);

async function runSweep() {
  const btn = el("btnSweep");
  btn.disabled = true;
  btn.textContent = "Balayage…";
  try {
    const body = {
      destination: fDest.value || "CSUM",
      source: fSrc.value || "DIAMNI",
      message: fMsg.value || "",
      doppler_hz: parseFloat(fDoppler.value),
      fading_gain: parseFloat(fFading.value),
      snr_min: parseFloat(el("sMin").value),
      snr_max: parseFloat(el("sMax").value),
      snr_step: parseFloat(el("sStep").value),
      trials: parseInt(el("sTrials").value, 10),
    };
    const res = await fetch(`${API}/sweep/compare`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    drawSweep(data.series);
  } finally {
    btn.disabled = false;
    btn.textContent = "Lancer le balayage";
  }
}

function drawSweep(series) {
  const { ctx, w, h } = setupCanvas(el("cvSweep"));
  ctx.clearRect(0, 0, w, h);
  drawGrid(ctx, w, h, 5);

  const pad = { l: 40, r: 12, t: 10, b: 22 };
  const plotW = w - pad.l - pad.r, plotH = h - pad.t - pad.b;

  const allSnr = series.bpsk.map((p) => p.snr_db);
  const snrMin = Math.min(...allSnr), snrMax = Math.max(...allSnr);
  const xAt = (snr) => pad.l + ((snr - snrMin) / (snrMax - snrMin || 1)) * plotW;
  const yAt = (ber) => {
    const clamped = Math.max(ber, 1e-5);
    const logv = Math.log10(clamped); // -5 .. 0
    return pad.t + (1 - (logv + 5) / 5) * plotH;
  };

  // y-axis labels (BER log scale)
  ctx.fillStyle = "#4d5763";
  ctx.font = "10px ui-monospace, Consolas, monospace";
  [0, -1, -2, -3, -4, -5].forEach((exp) => {
    const y = pad.t + (1 - (exp + 5) / 5) * plotH;
    ctx.fillText(`1e${exp}`, 2, y + 3);
    ctx.strokeStyle = "#161b22";
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
  });
  ctx.fillText(`SNR (dB) →`, w - pad.r - 60, h - 6);

  Object.entries(series).forEach(([mod, points]) => {
    ctx.strokeStyle = MOD_COLORS[mod];
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    points.forEach((p, i) => {
      const x = xAt(p.snr_db), y = yAt(p.ber_mean);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    points.forEach((p) => {
      ctx.fillStyle = MOD_COLORS[mod];
      ctx.beginPath();
      ctx.arc(xAt(p.snr_db), yAt(p.ber_mean), 2.2, 0, Math.PI * 2);
      ctx.fill();
    });
  });

  const legend = el("sweepLegend");
  legend.innerHTML = "";
  Object.keys(series).forEach((mod) => {
    const item = document.createElement("span");
    item.className = "legend-item";
    item.innerHTML = `<span class="legend-swatch" style="background:${MOD_COLORS[mod]}"></span>${MOD_LABELS[mod]}`;
    legend.appendChild(item);
  });
}

// ---------- Init ----------

checkConnection();
loadCountries();
runSimulation();
