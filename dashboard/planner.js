/* SDG 9 budget planner: the same method as src/sdg9.py (tests/test_sdg9.py checks that both give the same plan),
   plus confidence(): the plan is made again many times with the costs, the data and the target weights shaken. */
(function (root) {
  const BINS = 10, LEVERS = ["roads", "internet", "estates"], worth = b => 1.5 - (b + 0.5) / BINS;

  function segments(D, o) {
    const c = o.costs, w = o.weights || Object.fromEntries(D.targets.map(t => [t.id, 1 / D.targets.length]));
    const per = {}, rng = {}, tot = D.districts.reduce((a, d) => a + d.population, 0), segs = [];
    for (const k of D.indicators) {
      per[k.id] = 100 * w[k.target] / D.indicators.filter(q => q.target === k.target).length;
      rng[k.id] = k.hi - k.lo;
    }
    const lo = Object.fromEntries(D.indicators.map(k => [k.id, k.lo]));
    D.districts.forEach((r, i) => {
      if (o.skip.includes(i)) return;
      const x = (o.x && o.x[i]) || r.x, pos = k => (x[k] - lo[k]) / rng[k];
      const works = {
        roads: [r.rural_population, r.unpaved_km * c.roads, [
          ["habitations", pos("habitations"), 100 / r.habitations_total / c.km_per_habitation / rng.habitations / c.roads],
          ["pucca", pos("pucca"), 100 / r.rural_km / rng.pucca / c.roads]]],
        internet: [r.population, Infinity, [["internet", pos("internet"), 1000 / r.population / rng.internet / c.internet]]],
        estates: [r.population, Infinity, [["estates", pos("estates"), 1e6 / r.population / rng.estates / c.estates]]],
      };
      for (const lever of LEVERS) {
        const [people, limit, effects] = works[lever], cuts = [0];
        if (isFinite(limit)) cuts.push(limit);
        for (const [, p0, rate] of effects) for (let b = 1; b <= BINS; b++) cuts.push((b / BINS - p0) / rate);
        const q = cuts.filter(v => v >= 0 && v <= limit).sort((a, b) => a - b);
        for (let n = 0; n + 1 < q.length; n++) {
          const a = q[n], b = q[n + 1];
          if (b - a < 1e-9) continue;
          let value = 0, points = 0;
          for (const [k, p0, rate] of effects) {
            const here = p0 + rate * (a + b) / 2;
            if (here < 1) { const g = per[k] * rate * people / tot; points += g; value += g * worth(here > 0 ? Math.floor(here * BINS) : 0); }
          }
          if (points > 0) segs.push({ value, points, size: b - a, i, lever });
        }
      }
    });
    return segs;
  }

  function greedy(segs, order, budget, caps, bonus, lag) {
    let left = budget; const room = { ...caps }, x = new Array(segs.length).fill(0);
    const key = segs.map(s => Math.round((s.value + (lag.has(s.i) ? bonus : 0)) * 1e9));
    const idx = segs.map((_, j) => j).sort((a, b) => key[b] - key[a] || order[segs[a].i] - order[segs[b].i] || a - b);
    for (const j of idx) {
      const a = Math.min(segs[j].size, left, room[segs[j].lever]);
      if (a > 0) { x[j] = a; left -= a; room[segs[j].lever] -= a; }
    }
    return x;
  }

  function solve(segs, order, budget, caps, floor, lag) {
    const spent = x => x.reduce((a, v, j) => a + (lag.has(segs[j].i) ? v : 0), 0);
    let a = greedy(segs, order, budget, caps, 0, lag);
    if (!segs.length || spent(a) >= floor - 1e-9) return a;
    let lo = 0, hi = 2 * Math.max(...segs.map(s => s.value)), b = greedy(segs, order, budget, caps, hi, lag);
    if (spent(b) <= floor) return b;
    for (let n = 0; n < 50; n++) {
      const mid = (lo + hi) / 2, y = greedy(segs, order, budget, caps, mid, lag);
      if (spent(y) >= floor) { hi = mid; b = y; } else { lo = mid; a = y; }
    }
    const th = (floor - spent(a)) / (spent(b) - spent(a));
    return a.map((v, j) => v + th * (b[j] - v));
  }

  const ranks = D => { const r = []; D.districts.map((d, i) => [d.sdg9, i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).forEach(([, i], n) => r[i] = n + 1); return r; };
  const lagging = D => { const r = ranks(D); return new Set(r.map((v, i) => v <= D.n_lagging ? i : -1).filter(i => i >= 0)); };

  /* o: {budget, floor, cap, costs, weights?, skip, x?} -> crore per district [roads, internet, estates] */
  function plan(D, o) {
    const lag = lagging(D), order = ranks(D), segs = segments(D, o), B = o.budget, unit = o.costs.estates;
    const caps = Object.fromEntries(LEVERS.map(k => [k, o.cap * B])), n = D.districts.length;
    const x = solve(segs, order, B, caps, o.floor * B, lag), want = new Array(n).fill(0);
    segs.forEach((s, j) => { if (s.lever === "estates") want[s.i] += x[j] / unit; });
    const whole = want.map(v => Math.floor(v + 1e-6)), sum = a => a.reduce((p, q) => p + q, 0);
    const idle = Math.max(B - sum(x), 0); // money the exact plan could not use may round more estates up
    const room = Math.min(sum(want) + idle / unit, o.cap * B / unit), frac = want.map((v, i) => Math.round((v - whole[i]) * 1e6));
    want.map((_, i) => i).sort((a, b) => frac[b] - frac[a] || order[a] - order[b])
      .forEach(i => { if (want[i] - whole[i] > 1e-6 && sum(whole) + 1 <= room + 1e-6) whole[i]++; });
    const rest = segs.filter(s => s.lever !== "estates");
    const others = () => { // roads and broadband with the money left beside the estates; second value: shortfall on the guarantee
      const need = o.floor * B - sum([...lag].map(i => whole[i])) * unit, y = solve(rest, order, B - sum(whole) * unit, caps, need, lag);
      return [y, need - sum(y.map((v, j) => lag.has(rest[j].i) ? v : 0))];
    };
    let [y, short] = others();
    const before = sum(whole);
    for (const i of [...lag].filter(i => want[i] - whole[i] > 1e-6).sort((a, b) => order[a] - order[b]))
      if (short > 1e-6 && (sum(whole) + 1) * unit <= Math.min(o.cap, 1) * B + 1e-6) { whole[i]++; [y, short] = others(); } // rounding must not eat the guarantee
    const last = i => { // value of a district's last estate
      let skip = (whole[i] - 1) * unit, one = unit, v = 0;
      for (const s of segs) if (s.i === i && s.lever === "estates") {
        const a = Math.min(s.size, skip), b = Math.min(s.size - a, one); skip -= a; one -= b; v += b * s.value;
      }
      return v;
    };
    const worthOf = y => sum(y.map((v, j) => v * rest[j].value));
    while (sum(whole) > before) { // estates added above took money from roads and broadband: give back any worth less than that
      const built = whole.map((v, i) => v > 0 && !lag.has(i) ? [Math.round(last(i) * 1e9), -order[i], i] : null).filter(Boolean);
      if (!built.length) break;
      const i = built.sort((a, b) => a[0] - b[0] || a[1] - b[1])[0][2], loss = last(i);
      whole[i]--;
      const [z] = others();
      if (worthOf(z) - worthOf(y) <= loss + 1e-9) { whole[i]++; break; }
      y = z;
    }
    const spend = whole.map(v => [0, 0, v * unit]);
    rest.forEach((s, j) => { spend[s.i][LEVERS.indexOf(s.lever)] += y[j]; });
    return spend;
  }

  function points(D, o, spend) {
    const left = spend.map(r => r.slice()); let p = 0;
    for (const s of segments(D, o)) { const k = LEVERS.indexOf(s.lever), a = Math.min(s.size, left[s.i][k]); left[s.i][k] -= a; p += s.points * a; }
    return p;
  }

  function equalSplit(D, o) {
    const v = o.budget / (D.districts.length - o.skip.length) / 3;
    return D.districts.map((_, i) => o.skip.includes(i) ? [0, 0, 0] : [v, v, v]);
  }

  function after(D, o, spend) {
    return D.districts.map((r, i) => {
      const km = spend[i][0] / o.costs.roads, x = { ...r.x };
      x.habitations = Math.min(100, x.habitations + km / o.costs.km_per_habitation / r.habitations_total * 100);
      x.pucca += km / r.rural_km * 100;
      x.internet += spend[i][1] / o.costs.internet / r.population * 1000;
      x.estates += spend[i][2] / o.costs.estates / r.population * 1e6;
      return x;
    });
  }

  function score(D, x) {
    const t = Object.fromEntries(D.targets.map(q => [q.id, []]));
    for (const k of D.indicators) t[k.target].push(100 * Math.max(0, Math.min(1, (x[k.id] - k.lo) / (k.hi - k.lo))));
    const tg = D.targets.map(q => t[q.id].reduce((a, b) => a + b, 0) / t[q.id].length);
    return { targets: tg, sdg9: tg.reduce((a, b) => a + b, 0) / tg.length };
  }

  function rng(seed) { return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  /* One shaken plan. Costs and km per habitation, the data (by its usual year-to-year movement), and the target weights
     all change; a value that was replaced because it looks misprinted goes back to the printed one in half the runs. */
  function shaken(D, o, u) {
    const g = () => Math.sqrt(-2 * Math.log(1 - u())) * Math.cos(2 * Math.PI * u()), N = D.noise;
    const costs = { roads: o.costs.roads * Math.exp(N.cost * g()), internet: o.costs.internet * Math.exp(N.cost * g()),
      estates: o.costs.estates * Math.exp(N.cost * g()), km_per_habitation: o.costs.km_per_habitation * Math.exp(N.km_per_habitation * g()) };
    const raw = D.targets.map(() => -Math.log((1 - u()) * (1 - u()) * (1 - u()) * (1 - u()) * (1 - u()))), s = raw.reduce((a, b) => a + b, 0);
    const weights = Object.fromEntries(D.targets.map((t, i) => [t.id, raw[i] / s]));
    const x = D.districts.map(r => {
      const p = r.printed || {}, pick = k => k in p && u() < 0.5 ? p[k] : r.x[k];
      return { ...r.x, internet: pick("internet") * Math.exp(N.internet * g()), estates: pick("estates") * Math.exp(N.estates * g()),
        habitations: Math.min(100, r.x.habitations + N.habitations * g()), pucca: r.x.pucca + N.pucca * g() };
    });
    return plan(D, { ...o, costs, weights, x });
  }

  /* runs -> per district and work: share of runs that still give at least half the planned amount, and the middle 80% */
  function summarise(base, runs) {
    return base.map((r, i) => r.map((v, k) => {
      const a = runs.map(q => q[i][k]).sort((p, q) => p - q), at = f => a[Math.round(f * (a.length - 1))];
      return v > 0 ? { kept: a.filter(q => q >= v / 2 - 1e-9).length / a.length, lo: at(0.1), hi: at(0.9) } : null;
    }));
  }

  const api = { LEVERS, segments, plan, points, equalSplit, after, score, shaken, summarise, rng, lagging, ranks };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.SDG9 = api;
})(typeof window !== "undefined" ? window : globalThis);
