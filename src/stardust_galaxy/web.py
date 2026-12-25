"""Standalone offline HTML5 spiral-galaxy & live 60 FPS gravitational-lensing sandbox."""

from __future__ import annotations

from pathlib import Path


def generate_html() -> str:
    """Return a self-contained HTML5 interactive lensing sandbox with zero external URLs."""
    return r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>stardust-galaxy — Live Gravitational Lensing Observatory</title>
<style>
  :root {
    --bg: #07090f;
    --panel: #101521;
    --border: #232c42;
    --text: #e6edf7;
    --muted: #8b9bb8;
    --accent: #6cb4ff;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    padding: 18px;
  }
  header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 10px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 10px;
    margin-bottom: 16px;
  }
  h1 { margin: 0; font-size: 1.2rem; color: var(--accent); }
  .hint { color: var(--muted); font-size: 0.82rem; }
  .layout {
    display: grid;
    grid-template-columns: minmax(320px, 720px) minmax(240px, 310px);
    gap: 18px;
    align-items: start;
  }
  @media (max-width: 960px) { .layout { grid-template-columns: 1fr; } }
  canvas {
    width: 100%;
    max-width: 720px;
    aspect-ratio: 4 / 3;
    background: #020308;
    border: 1px solid var(--border);
    border-radius: 8px;
    cursor: grab;
    display: block;
    touch-action: none;
  }
  canvas:active { cursor: grabbing; }
  .panel {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 14px;
  }
  .group { margin-bottom: 14px; }
  .group label {
    display: flex;
    justify-content: space-between;
    font-size: 0.8rem;
    color: var(--muted);
    margin-bottom: 4px;
  }
  input[type="range"] { width: 100%; accent-color: var(--accent); }
  .btns { display: flex; flex-wrap: wrap; gap: 6px; }
  button {
    background: #1a2234;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 9px;
    cursor: pointer;
    font-family: inherit;
    font-size: 0.78rem;
  }
  button:hover { border-color: var(--accent); }
  button.active { background: #1f4f8c; border-color: var(--accent); }
  .readout {
    font-size: 0.76rem;
    color: var(--muted);
    border-top: 1px solid var(--border);
    padding-top: 10px;
    line-height: 1.5;
  }
</style>
</head>
<body>
<header>
  <h1>stardust-galaxy // Lin-Shu Spiral &amp; GR Lensing Sandbox</h1>
  <span class="hint">Drag the foreground lens across the galaxy to bend light in real time</span>
</header>
<div class="layout">
  <canvas id="sky" width="480" height="360"></canvas>
  <div class="panel">
    <div class="group">
      <label><span>Presets</span></label>
      <div class="btns">
        <button onclick="applyPreset('ring')">Einstein Ring</button>
        <button onclick="applyPreset('cross')">Einstein Cross</button>
        <button onclick="applyPreset('bh')">Black Hole</button>
        <button onclick="applyPreset('spiral')">Grand Spiral</button>
      </div>
    </div>
    <div class="group">
      <label><span>Lens Model</span></label>
      <div class="btns">
        <button id="m-point" class="active" onclick="setMode('point')">Point-Mass</button>
        <button id="m-sie" onclick="setMode('sie')">SIE Elliptical</button>
        <button id="m-bh" onclick="setMode('bh')">Black Hole</button>
      </div>
    </div>
    <div class="group">
      <label><span>Einstein Radius (&theta;<sub>E</sub>)</span><span id="v-re">0.42</span></label>
      <input id="s-re" type="range" min="0.00" max="0.72" step="0.01" value="0.42">
    </div>
    <div class="group">
      <label><span>Axis Ratio (q)</span><span id="v-q">0.72</span></label>
      <input id="s-q" type="range" min="0.45" max="1.00" step="0.01" value="0.72">
    </div>
    <div class="group">
      <label><span>External Shear (&gamma;)</span><span id="v-sh">0.03</span></label>
      <input id="s-sh" type="range" min="0.00" max="0.18" step="0.01" value="0.03">
    </div>
    <div class="group">
      <label><span>Lens Angle</span><span id="v-ang">0.20</span></label>
      <input id="s-ang" type="range" min="0.00" max="3.14" step="0.05" value="0.20">
    </div>
    <div class="readout" id="readout"></div>
  </div>
</div>
<script>
var cv = document.getElementById('sky');
var ctx = cv.getContext('2d');
var W = cv.width, H = cv.height, ASPECT = W / H;
var imgData = ctx.createImageData(W, H);
var pix = imgData.data;

// Precompute background spiral galaxy + starfield into float RGB source texture
var srcR = new Float32Array(W * H);
var srcG = new Float32Array(W * H);
var srcB = new Float32Array(W * H);

function buildBackground(compactCenter) {
  var invW = (2 * ASPECT) / W, invH = 2 / H;
  var cosPA = Math.cos(0.35), sinPA = Math.sin(0.35);
  var scale = compactCenter ? 0.42 : 0.85;
  var inc = compactCenter ? 0.78 : 0.58;
  for (var py = 0; py < H; py++) {
    var y = 1 - (py + 0.5) * invH;
    var row = py * W;
    for (var px = 0; px < W; px++) {
      var x = -ASPECT + (px + 0.5) * invW;
      var rx = x * cosPA + y * sinPA;
      var ry = (-x * sinPA + y * cosPA) / inc;
      var r = Math.sqrt(rx * rx + ry * ry);
      var rn = r / scale;
      var rc = 0.004, gc = 0.006, bc = 0.014;
      if (rn < 1.7) {
        var th = Math.atan2(ry, rx);
        var rb = r / (scale * 0.17);
        var bulge = 2.6 * Math.exp(-1.55 * Math.pow(rb, 0.72)) + 3.2 * Math.exp(-6.5 * rb * rb);
        var disk = 0.75 * Math.exp(-2.3 * rn);
        var lr = Math.log(rn + 0.045);
        var turb = 0.55 * Math.sin(3 * th - 7.5 * lr + 1.1) + 0.3 * Math.cos(7 * th - 13 * lr - 0.7);
        var psi = 2 * th - 4.6 * lr + 0.4 + 0.32 * turb;
        var env = (1 - Math.exp(-14 * rn * rn)) * Math.exp(-1.65 * rn);
        var ca = 0.5 + 0.5 * Math.cos(psi);
        var arm = 1.85 * ca * ca * ca * env;
        var kw = 0.5 + 0.5 * Math.sin(9 * th + 18 * lr);
        var hii = 4.0 * Math.pow(ca, 5) * Math.pow(kw, 4) * env;
        var cd = 0.5 + 0.5 * Math.cos(psi + 0.62);
        var atten = Math.max(0.24, 1 - 0.62 * Math.pow(cd, 5) * env);
        rc += (bulge * 1.28 + disk * 0.92 + arm * 0.48 + hii * 1.65) * atten;
        gc += (bulge * 0.96 + disk * 0.88 + arm * 0.78 + hii * 0.36) * atten;
        bc += (bulge * 0.56 + disk * 1.02 + arm * 1.48 + hii * 0.78) * atten;
      }
      srcR[row + px] = rc;
      srcG[row + px] = gc;
      srcB[row + px] = bc;
    }
  }
  // Deterministic background stars
  var seed = 1337;
  function rand() { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }
  for (var i = 0; i < 260; i++) {
    var sx = Math.floor(rand() * (W - 4)) + 2;
    var sy = Math.floor(rand() * (H - 4)) + 2;
    var lum = 0.5 + 3.0 * Math.pow(rand(), 4);
    for (var dy = -1; dy <= 1; dy++) {
      for (var dx = -1; dx <= 1; dx++) {
        var w = Math.exp(-(dx * dx + dy * dy) * 0.9);
        var idx = (sy + dy) * W + (sx + dx);
        srcR[idx] += lum * w * 0.95;
        srcG[idx] += lum * w * 0.98;
        srcB[idx] += lum * w * 1.15;
      }
    }
  }
}

var state = { lx: 0.0, ly: 0.0, re: 0.42, q: 0.72, sh: 0.03, ang: 0.20, mode: 'point', dragging: false };

function toneU8(x) {
  if (x <= 0) return 0;
  var m = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14);
  if (m >= 1) return 255;
  return (Math.pow(m, 0.4545) * 255) | 0;
}

function renderFrame() {
  var t0 = performance.now();
  var invW = (2 * ASPECT) / W, invH = 2 / H;
  var halfW = W * 0.5, halfH = H * 0.5;
  var lx = state.lx, ly = state.ly, re = state.re, re2 = re * re;
  var q = state.q, sh = state.sh, ca = Math.cos(state.ang), sa = Math.sin(state.ang);
  var f = Math.sqrt(Math.max(0.0001, 1 - q * q));
  var pref = re * Math.sqrt(q) / f;
  var mode = state.mode;

  for (var py = 0; py < H; py++) {
    var ty = 1 - (py + 0.5) * invH;
    var row = py * W;
    for (var px = 0; px < W; px++) {
      var tx = -ASPECT + (px + 0.5) * invW;
      var dx = tx - lx, dy = ty - ly;
      var ax = 0, ay = 0, fr = 0, fg = 0, fb = 0, shadow = 1.0;

      if (re > 0.001) {
        if (mode === 'point' || mode === 'bh') {
          var r2 = dx * dx + dy * dy + 0.00008;
          var sc = re2 / r2;
          ax = sc * dx + sh * dx;
          ay = sc * dy - sh * dy;
          var r = Math.sqrt(dx * dx + dy * dy);
          if (mode === 'bh') {
            var rShadow = re * 0.46;
            if (r < rShadow) shadow = 0.0;
            else {
              var pr = Math.exp(-Math.pow((r - rShadow * 1.08) / (re * 0.07), 2));
              fr = pr * 2.2; fg = pr * 1.35; fb = pr * 0.55;
            }
          } else {
            var g = 2.0 * Math.exp(-1.8 * Math.pow(r / 0.10, 0.8));
            fr = g * 1.35; fg = g * 0.96; fb = g * 0.52;
          }
        } else {
          var rx = dx * ca + dy * sa;
          var ry = -dx * sa + dy * ca;
          var axl, ayl;
          if (q > 0.995) {
            var den = Math.sqrt(rx * rx + ry * ry + 0.0001);
            axl = re * rx / den; ayl = re * ry / den;
          } else {
            var psi = Math.sqrt(q * q * rx * rx + ry * ry + 0.00012);
            axl = pref * Math.atan((f * rx) / (psi + 0.01));
            var ayArg = (f * ry) / (psi + q * q * 0.01);
            if (ayArg > 0.999) ayArg = 0.999;
            if (ayArg < -0.999) ayArg = -0.999;
            ayl = pref * Math.atanh(ayArg);
          }
          ax = axl * ca - ayl * sa + sh * dx;
          ay = axl * sa + ayl * ca - sh * dy;
          var gr = Math.sqrt(rx * rx + (ry / q) * (ry / q)) / 0.10;
          var gv = 1.9 * Math.exp(-1.8 * Math.pow(gr, 0.8));
          fr = gv * 1.35; fg = gv * 0.96; fb = gv * 0.52;
        }
      }

      var bx = tx - ax, by = ty - ay;
      var sx = ((bx / ASPECT + 1) * halfW) | 0;
      var sy = ((1 - by) * halfH) | 0;
      var sr = 0.004, sg = 0.006, sb = 0.014;
      if (sx >= 0 && sx < W && sy >= 0 && sy < H) {
        var sidx = sy * W + sx;
        sr = srcR[sidx]; sg = srcG[sidx]; sb = srcB[sidx];
      }

      var o = (row + px) * 4;
      pix[o]     = toneU8(sr * shadow + fr);
      pix[o + 1] = toneU8(sg * shadow + fg);
      pix[o + 2] = toneU8(sb * shadow + fb);
      pix[o + 3] = 255;
    }
  }
  ctx.putImageData(imgData, 0, 0);
  var ms = (performance.now() - t0).toFixed(1);
  document.getElementById('readout').innerHTML =
    'Lens center: (' + lx.toFixed(2) + ', ' + ly.toFixed(2) + ')<br>' +
    'Mode: ' + mode.toUpperCase() + ' | &theta;<sub>E</sub>=' + re.toFixed(2) + '<br>' +
    'Frame render: ' + ms + ' ms';
}

function setMode(m) {
  state.mode = m;
  ['point', 'sie', 'bh'].forEach(function(k) {
    document.getElementById('m-' + k).className = (k === m) ? 'active' : '';
  });
  renderFrame();
}

function syncSliders() {
  document.getElementById('s-re').value = state.re;
  document.getElementById('v-re').textContent = state.re.toFixed(2);
  document.getElementById('s-q').value = state.q;
  document.getElementById('v-q').textContent = state.q.toFixed(2);
  document.getElementById('s-sh').value = state.sh;
  document.getElementById('v-sh').textContent = state.sh.toFixed(2);
  document.getElementById('s-ang').value = state.ang;
  document.getElementById('v-ang').textContent = state.ang.toFixed(2);
}

function applyPreset(p) {
  if (p === 'ring') { buildBackground(true); state.lx = 0; state.ly = 0; state.re = 0.45; state.q = 1.0; state.sh = 0.0; setMode('point'); }
  else if (p === 'cross') { buildBackground(true); state.lx = 0.02; state.ly = -0.01; state.re = 0.48; state.q = 0.65; state.sh = 0.05; setMode('sie'); }
  else if (p === 'bh') { buildBackground(false); state.lx = 0.18; state.ly = 0.08; state.re = 0.36; state.q = 1.0; state.sh = 0.0; setMode('bh'); }
  else { buildBackground(false); state.lx = 0; state.ly = 0; state.re = 0.0; state.q = 1.0; state.sh = 0.0; setMode('point'); }
  syncSliders();
  renderFrame();
}

['re', 'q', 'sh', 'ang'].forEach(function(k) {
  document.getElementById('s-' + k).addEventListener('input', function(e) {
    state[k] = parseFloat(e.target.value);
    document.getElementById('v-' + k).textContent = state[k].toFixed(2);
    renderFrame();
  });
});

function updateLensFromEvent(e) {
  var rect = cv.getBoundingClientRect();
  var u = (e.clientX - rect.left) / rect.width;
  var v = (e.clientY - rect.top) / rect.height;
  state.lx = (u * 2 - 1) * ASPECT;
  state.ly = 1 - v * 2;
  renderFrame();
}
cv.addEventListener('pointerdown', function(e) { state.dragging = true; cv.setPointerCapture(e.pointerId); updateLensFromEvent(e); });
cv.addEventListener('pointermove', function(e) { if (state.dragging) updateLensFromEvent(e); });
cv.addEventListener('pointerup', function() { state.dragging = false; });

applyPreset('ring');
</script>
</body>
</html>
'''


def write_web_sandbox(path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_html(), encoding="utf-8")
    return out
