/* Plays one of the nine animated sector scenes from scenes.js on a turntable.
   Sectors3D(host, {lang()}) returns {show(index), label()}. three.js is fetched the first time the host comes into view. */
function Sectors3D(host, opt) {
  const X = {
    en: { pause: "❚❚ Pause", play: "▶ Play", reset: "Reset view", load: "Loading the animation…", net: "The animation needs an internet connection the first time. The figures still work.", gl: "This browser has 3D graphics turned off. The figures still work.", aria: "Animated 3D scene. Arrow keys turn it.", hint: "Drag to turn" },
    kn: { pause: "❚❚ ನಿಲ್ಲಿಸು", play: "▶ ಪ್ಲೇ", reset: "ಮೊದಲ ನೋಟ", load: "ಅನಿಮೇಶನ್ ಲೋಡ್ ಆಗುತ್ತಿದೆ…", net: "ಅನಿಮೇಶನ್‌ಗೆ ಮೊದಲ ಬಾರಿ ಇಂಟರ್ನೆಟ್ ಬೇಕು. ಅಂಕಿಅಂಶಗಳು ಕೆಲಸ ಮಾಡುತ್ತವೆ.", gl: "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ 3D ಗ್ರಾಫಿಕ್ಸ್ ಆಫ್ ಆಗಿದೆ. ಅಂಕಿಅಂಶಗಳು ಕೆಲಸ ಮಾಡುತ್ತವೆ.", aria: "ಅನಿಮೇಟೆಡ್ 3D ದೃಶ್ಯ. ಬಾಣದ ಕೀಲಿಗಳಿಂದ ತಿರುಗಿಸಿ.", hint: "ತಿರುಗಿಸಲು ಎಳೆಯಿರಿ" }
  };
  host.classList.add("s3");
  host.innerHTML = '<div class="m3stage"><canvas tabindex="0" role="img"></canvas><span class="m3hint"></span><p class="s3msg" role="status"></p></div><div class="m3ctl"><button data-k="run"></button><button data-k="reset"></button></div>';
  const $ = s => host.querySelector(s), cv = $("canvas"), HOME = -.35,
    VIEW = [[72, 2], [76, 5], [78, 6], [98, 12], [76, 4], [102, 14], [94, 11], [102, 13], [86, 8]]; // camera distance and aim height, by how tall each scene is
  let cur = 0, on = -1, rot = HOME, run = !matchMedia("(prefers-reduced-motion:reduce)").matches, vis = false, state = "load", t = 0, last = 0, raf = 0, fit = -1, R, cam, scene, scenes;

  function label() {
    const x = X[opt.lang()] || X.en;
    $("[data-k=run]").textContent = run ? x.pause : x.play; $("[data-k=reset]").textContent = x.reset;
    cv.setAttribute("aria-label", x.aria); $(".m3hint").textContent = x.hint; $(".s3msg").textContent = state === "ok" ? "" : x[state];
  }
  const ask = () => { if (!raf && vis && state === "ok") raf = requestAnimationFrame(draw); };
  function draw(now) {
    raf = 0; if (run) t += Math.min(.1, (now - last) / 1000 || 0); last = now;
    if (on !== cur) { if (on >= 0) scene.remove(scenes[on].g); scene.add(scenes[cur].g); on = cur; }
    const w = cv.clientWidth, h = cv.clientHeight, pr = Math.min(devicePixelRatio || 1, 2);
    if (w && (cv.width !== Math.round(w * pr) || cv.height !== Math.round(h * pr) || fit !== cur)) {
      R.setPixelRatio(pr); R.setSize(w, h, false); cam.aspect = w / h;
      fit = cur; const [far, up] = VIEW[cur], d = far * Math.max(1, 1.3 / cam.aspect); cam.position.set(0, d * .52, d * .86); cam.lookAt(0, up, 0); cam.updateProjectionMatrix();
    }
    scenes[cur].g.rotation.y = rot; scenes[cur].up(t + 4 + cur * 3.1); R.render(scene, cam); host.dataset.frames = +(host.dataset.frames || 0) + 1;
    if (run) ask();
  }
  const load = src => new Promise((ok, no) => { const s = document.createElement("script"); Object.assign(s, src); s.onload = ok; s.onerror = no; document.head.append(s); });
  async function start() {
    try {
      await Promise.all([window.THREE || load({ src: "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js", crossOrigin: "anonymous", integrity: "sha512-dLxUelApnYxpLt6K2iomGngnHO83iUvZytA3YjDUCjT0HDOHKXnVYdf3hU4JjM8uEhxf9nD1/ey98U3t2vZ0qQ==" }), window.makeScenes || load({ src: "scenes.js?v=2" })]);
    } catch (e) { state = "net"; return label(); }
    const T = THREE;
    try { R = new T.WebGLRenderer({ canvas: cv, antialias: true, alpha: true }); } catch (e) { state = "gl"; return label(); }
    R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap;
    scene = new T.Scene(); cam = new T.PerspectiveCamera(34, 1, 4, 600); scene.add(new T.HemisphereLight(0xffffff, 0xb8c8c8, .74));
    const sun = new T.DirectionalLight(0xffffff, .42); sun.position.set(-34, 60, 38); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0006; sun.shadow.normalBias = .3;
    Object.assign(sun.shadow.camera, { left: -38, right: 38, top: 38, bottom: -38, near: 5, far: 150 }); scene.add(sun);
    scenes = makeScenes(T); state = "ok"; label(); ask();
  }
  let begun = false;
  new IntersectionObserver(es => { vis = es.at(-1).isIntersecting; if (vis && !begun) { begun = true; start(); } ask(); }, { rootMargin: "200px" }).observe(cv);
  new ResizeObserver(ask).observe(cv);

  let x0 = null, r0 = 0;
  cv.addEventListener("pointerdown", e => { x0 = e.clientX; r0 = rot; });
  addEventListener("pointermove", e => { if (x0 !== null) { rot = r0 + (e.clientX - x0) * .009; ask(); } });
  for (const k of ["pointerup", "pointercancel"]) addEventListener(k, () => { x0 = null; });
  cv.addEventListener("keydown", e => { const d = { ArrowLeft: -.15, ArrowRight: .15 }[e.key]; if (d) { e.preventDefault(); rot += d; ask(); } });
  $("[data-k=run]").onclick = () => { run = !run; last = performance.now(); label(); ask(); };
  $("[data-k=reset]").onclick = () => { rot = HOME; ask(); };
  label();
  return { show(i) { cur = i; ask(); }, label };
}
