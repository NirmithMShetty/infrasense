/* 3D block map of the districts, shared by index.html and planner.html. Plain canvas, no library.
   Each district is a block. Seen from above, whatever is higher is nearer the eye, so drawing thin slices from the
   ground up hides everything correctly at any angle. Drag to turn and tilt; arrow keys do the same. */
function Map3D(host, opt) {
  const T = { en: { d: "District", h: "Height", labels: "Labels", spin: "Spin", reset: "Reset view", aria: "3D map of Karnataka's districts. Arrow keys turn and tilt it; choose a district from the list below.", hint: "Drag to turn" },
    kn: { d: "ಜಿಲ್ಲೆ", h: "ಎತ್ತರ", labels: "ಹೆಸರುಗಳು", spin: "ತಿರುಗಿಸಿ", reset: "ಮೊದಲ ನೋಟ", aria: "ಕರ್ನಾಟಕ ಜಿಲ್ಲೆಗಳ 3D ನಕ್ಷೆ. ಬಾಣದ ಕೀಲಿಗಳಿಂದ ತಿರುಗಿಸಿ; ಕೆಳಗಿನ ಪಟ್ಟಿಯಿಂದ ಜಿಲ್ಲೆ ಆಯ್ಕೆಮಾಡಿ.", hint: "ತಿರುಗಿಸಲು ಎಳೆಯಿರಿ" } };
  const HOME = { rot: -.2, tilt: .66 }, RED = [214, 38, 27], NONE = [198, 208, 213], still = matchMedia("(prefers-reduced-motion:reduce)");
  host.classList.add("m3");
  host.innerHTML = `<div class="m3stage"><canvas tabindex="0" role="img"></canvas><span class="m3hint"></span><span class="m3tip" hidden></span></div>
    <div class="m3ctl noprint"><label><span data-k="d"></span><select></select></label><label><span data-k="h"></span><input type="range" min="0" max="100" value="50"></label>
    <button type="button" data-k="labels" aria-pressed="true"></button><button type="button" data-k="spin" aria-pressed="false"></button><button type="button" data-k="reset"></button></div>`;
  const $ = q => host.querySelector(q), cv = $("canvas"), g = cv.getContext("2d"), select = $("select"), range = $("input");
  const bLabels = $("[data-k=labels]"), bSpin = $("[data-k=spin]");
  let rot = HOME.rot, tilt = HOME.tilt, labels = true, spin = false, hover = null, sel = null, frame = 0, last = 0, view = null, moved = false, down = null, ready = false;

  // keep a corner only when it moves the outline by more than about half a pixel
  const thin = p => { const keep = new Set([0, p.length - 1]), go = (a, b) => { let far = 0, at = -1; const [x, y] = p[a], dx = p[b][0] - x, dy = p[b][1] - y, n = Math.hypot(dx, dy);
    for (let i = a + 1; i < b; i++) { const ex = p[i][0] - x, ey = p[i][1] - y, d = n ? Math.abs(ex * dy - ey * dx) / n : Math.hypot(ex, ey); if (d > far) { far = d; at = i; } }
    if (far > .5) { keep.add(at); go(a, at); go(at, b); } }; go(0, p.length - 1); return p.filter((_, i) => keep.has(i)); };
  const area = r => r.reduce((s, [x, y], i) => { const q = r[(i + 1) % r.length]; return s + x * q[1] - q[0] * y; }, 0) / 2;
  const inside = (r, x, y) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; };
  const ground = new Path2D(), all = [];
  const B = Object.entries(opt.paths).map(([name, d]) => {
    const rings = d.split("M").slice(1).map(s => thin(s.replace(/Z\s*/, "").split("L").map(q => q.split(",").map(Number)))).filter(r => r.length > 2);
    const path = new Path2D(); rings.forEach(r => { r.forEach(([x, y], i) => path[i ? "lineTo" : "moveTo"](x, y)); path.closePath(); });
    ground.addPath(path); rings.forEach(r => all.push(...r));
    const big = rings.slice().sort((a, b) => Math.abs(area(b)) - Math.abs(area(a)))[0], xs = big.map(p => p[0]), ys = big.map(p => p[1]);
    const box = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    let best = -1, at = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]; // label goes at the roomiest point inside the district
    for (let i = 1; i < 14; i++) for (let j = 1; j < 14; j++) { const x = box[0] + (box[2] - box[0]) * i / 14, y = box[1] + (box[3] - box[1]) * j / 14; if (!inside(big, x, y)) continue;
      const r = Math.min(...big.map(p => (p[0] - x) ** 2 + (p[1] - y) ** 2)); if (r > best) { best = r; at = [x, y]; } }
    return { name, path, box, at, area: Math.abs(area(big)), h: 0, rgb: [200, 206, 210], from: null, to: { h: 0, rgb: [200, 206, 210] }, label: name };
  });
  const X0 = Math.min(...all.map(p => p[0])), X1 = Math.max(...all.map(p => p[0])), Y0 = Math.min(...all.map(p => p[1])), Y1 = Math.max(...all.map(p => p[1])), CX = (X0 + X1) / 2, CY = (Y0 + Y1) / 2;
  const css = (c, k = 1) => `rgb(${c.map(v => Math.round(Math.max(0, Math.min(255, v * k)))).join(",")})`;
  const tall = b => 10 + b.h * range.value * 2.4; // map units; even the lowest block has some thickness

  function layout() {
    const dpr = Math.min(devicePixelRatio || 1, 2), w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return null;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const c = Math.cos(rot), s = Math.sin(rot), up = Math.sqrt(1 - tilt * tilt), top = (10 + range.value * 2.4) * up;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const [px, py] of all) { const x = (px - CX) * c - (py - CY) * s, y = ((px - CX) * s + (py - CY) * c) * tilt; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    y0 -= top * .55; const pad = 22, k = Math.min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0)) * dpr;
    return view = { dpr, c, s, up, k, ox: cv.width / 2 - (x0 + x1) / 2 * k, oy: cv.height / 2 - (y0 + y1) / 2 * k };
  }
  const place = (v, z, dx = 0, dy = 0) => { const { c, s, k } = v, a = k * c, b = k * s * tilt, e = -k * s, f = k * c * tilt; g.setTransform(a, b, e, f, v.ox - CX * a - CY * e + dx, v.oy - CX * b - CY * f - z * v.up * k + dy); };
  const point = (v, x, y, z) => [v.ox + ((x - CX) * v.c - (y - CY) * v.s) * v.k, v.oy + (((x - CX) * v.s + (y - CY) * v.c) * tilt - z * v.up) * v.k];

  function draw() {
    const v = layout(); if (!v) return;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height);
    place(v, 0, 9 * v.dpr, 7 * v.dpr); g.fillStyle = "rgba(10,35,45,.28)"; g.fill(ground);
    const step = 1.5 * v.dpr / (v.up * v.k), order = B.slice().sort((a, b) => tall(a) - tall(b)), done = new Set(), n = Math.ceil(tall(order.at(-1)) / step);
    g.lineJoin = "round";
    // side colour: lit from the left, darker towards the ground
    const sides = new Map(B.map(b => { const base = b.name === sel ? RED : b.rgb, r = Math.hypot(b.box[2] - b.box[0], b.box[3] - b.box[1]) / 2, mx = (b.box[0] + b.box[2]) / 2, my = (b.box[1] + b.box[3]) / 2;
      return [b, [.62, .7, .78].map(q => { const l = g.createLinearGradient(mx - r * v.c, my + r * v.s, mx + r * v.c, my - r * v.s); l.addColorStop(0, css(base, q * 1.12)); l.addColorStop(1, css(base, q * .72)); return l; })]; }));
    for (let i = 0; i <= n; i++) {
      const z = i * step; place(v, z);
      for (const b of order) if (tall(b) > z) { g.fillStyle = sides.get(b)[Math.min(2, Math.floor(z / tall(b) * 3))]; g.fill(b.path); }
      for (const b of order) if (!done.has(b) && tall(b) <= z + step) { done.add(b); place(v, tall(b)); // the top, once no more of this block lies above
        g.fillStyle = css(b.rgb, b.name === hover ? 1.1 : 1); g.fill(b.path);
        const s = b.name === sel, o = b.name === hover; g.lineWidth = (s ? 3 : o ? 2.2 : 1.1) * v.dpr / v.k; g.strokeStyle = s ? css(RED) : o ? "#fff" : "rgba(255,255,255,.8)"; g.stroke(b.path); place(v, z); }
    }
    if (labels) names(v);
  }
  function names(v) {
    g.setTransform(1, 0, 0, 1, 0, 0); const px = (cv.clientWidth < 460 ? 12 : 13.5) * v.dpr, put = [];
    g.font = `600 ${px}px Inter,"Noto Sans Kannada",system-ui,sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
    for (const b of B.slice().sort((p, q) => (q.name === sel) - (p.name === sel) || (q.name === hover) - (p.name === hover) || q.area - p.area)) {
      const [x, y] = point(v, ...b.at, tall(b)), w = g.measureText(b.label).width + 14 * v.dpr, h = px * 1.65, cx = Math.max(w / 2 + 3, Math.min(cv.width - w / 2 - 3, x)), r = [cx - w / 2, y - h / 2, cx + w / 2, y + h / 2];
      if (put.some(q => r[0] < q[2] + 2 && r[2] > q[0] - 2 && r[1] < q[3] + 2 && r[3] > q[1] - 2)) continue; // no room: the name still shows on hover
      put.push(r); g.fillStyle = b.name === sel ? css(RED) : "rgba(255,255,255,.9)"; g.beginPath(); g.roundRect(r[0], r[1], w, h, 5 * v.dpr); g.fill();
      g.fillStyle = b.name === sel ? "#fff" : "#12262c"; g.fillText(b.label, cx, y + v.dpr * .5);
    }
  }
  function tick(now) {
    frame = 0; const dt = Math.min(60, now - (last || now)); last = now; let more = spin;
    if (spin) rot += dt * .00035;
    for (const b of B) if (b.from) { const q = Math.min(1, (now - b.start) / 450), e = 1 - (1 - q) ** 3; b.h = b.from.h + (b.to.h - b.from.h) * e; b.rgb = b.from.rgb.map((c, i) => c + (b.to.rgb[i] - c) * e); if (q < 1) more = true; else b.from = null; }
    draw(); if (more) ask(); else last = 0;
  }
  const ask = () => { if (!frame) frame = requestAnimationFrame(tick); };

  function hit(e) { // the first block met when coming down from above
    const v = view; if (!v) return null; const r = cv.getBoundingClientRect(), x = (e.clientX - r.left) * cv.width / r.width, y = (e.clientY - r.top) * cv.height / r.height, high = Math.max(...B.map(tall)), step = 2 * v.dpr / (v.up * v.k);
    const sx = (x - v.ox) / v.k, levels = [...B.map(tall)]; for (let z = high; z > 0; z -= step) levels.push(z);
    g.setTransform(1, 0, 0, 1, 0, 0);
    for (const z of levels.sort((a, b) => b - a)) { const sy = ((y - v.oy) / v.k + z * v.up) / tilt, mx = sx * v.c + sy * v.s + CX, my = -sx * v.s + sy * v.c + CY;
      for (const b of B) if (tall(b) >= z - 1e-9 && mx >= X0 && mx <= X1 && g.isPointInPath(b.path, mx, my)) return b.name; }
    return null;
  }
  const point_at = (name, e) => { if (name !== hover) { hover = name; cv.style.cursor = name ? "pointer" : "grab"; ask(); } tell(name, e); };
  cv.addEventListener("pointerdown", e => { if (e.button) return; down = { x: e.clientX, y: e.clientY, rot, tilt }; moved = false; });
  addEventListener("pointermove", e => { if (!down) return; const dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (!moved && Math.hypot(dx, dy) < 5) return; if (!moved) { moved = true; cv.setPointerCapture?.(e.pointerId); point_at(null, e); $(".m3hint").hidden = true; }
    rot = down.rot - dx * .008; if (e.pointerType !== "touch") tilt = Math.max(.35, Math.min(.95, down.tilt + dy * .003)); ask(); });
  addEventListener("pointerup", () => { down = null; }); addEventListener("pointercancel", () => { down = null; });
  cv.addEventListener("pointermove", e => { if (!down && e.pointerType !== "touch") point_at(hit(e), e); });
  cv.addEventListener("pointerleave", e => point_at(null, e));
  cv.addEventListener("click", e => { if (moved) { moved = false; return; } const n = hit(e); if (n) opt.pick(n); });
  cv.addEventListener("keydown", e => { const k = { ArrowLeft: [.12, 0], ArrowRight: [-.12, 0], ArrowUp: [0, -.05], ArrowDown: [0, .05] }[e.key]; if (!k) return; e.preventDefault(); rot += k[0]; tilt = Math.max(.35, Math.min(.95, tilt + k[1])); ask(); });
  select.onchange = () => opt.pick(select.value); range.oninput = ask;
  bLabels.onclick = () => { labels = !labels; bLabels.setAttribute("aria-pressed", labels); ask(); };
  const setSpin = v => { spin = v; bSpin.setAttribute("aria-pressed", v); ask(); }; bSpin.onclick = () => setSpin(!spin);
  $("[data-k=reset]").onclick = () => { setSpin(false); rot = HOME.rot; tilt = HOME.tilt; range.value = 50; ask(); };
  new ResizeObserver(ask).observe(cv); document.fonts?.ready.then(ask); document.fonts?.addEventListener?.("loadingdone", ask);

  const tip = $(".m3tip"), tell = (name, e) => { tip.hidden = !name; if (!name) return; tip.textContent = `${opt.name(name)} · ${opt.info(name)}`;
    const r = cv.getBoundingClientRect(); tip.style.left = Math.max(4, Math.min(e.clientX - r.left + 14, r.width - tip.offsetWidth - 6)) + "px"; tip.style.top = Math.max(4, Math.min(e.clientY - r.top + 16, r.height - tip.offsetHeight - 6)) + "px"; };

  /* items: {district: {t: height 0-1, color: "rgb(r,g,b)" or null for none}}, value: district chosen, shape: the block that shows it */
  return { set(items, value, shape) {
    const t = T[opt.lang()] || T.en, first = !ready; ready = true; sel = shape;
    host.querySelectorAll("[data-k]").forEach(e => { e.textContent = t[e.dataset.k]; }); cv.setAttribute("aria-label", t.aria); $(".m3hint").textContent = t.hint;
    select.innerHTML = ""; opt.districts.map(d => [opt.name(d), d]).sort((a, b) => a[0].localeCompare(b[0], opt.lang())).forEach(([x, d]) => select.add(new Option(x, d))); select.value = value;
    for (const b of B) { const i = items[b.name] || { t: 0, color: null }, to = { h: Math.max(0, Math.min(1, i.t || 0)), rgb: i.color ? i.color.match(/[\d.]+/g).slice(0, 3).map(Number) : NONE }; b.label = opt.name(b.name);
      if (first || still.matches) { b.from = null; b.h = to.h; b.rgb = to.rgb; } else if (to.h !== b.to.h || to.rgb.some((c, k) => c !== b.to.rgb[k])) { b.from = { h: b.h, rgb: b.rgb }; b.start = performance.now(); }
      b.to = to; }
    ask(); } };
}
