// Slide viewer for the final talk. No build step, no dependencies.
// Keys: arrows / space / PageUp-Down to move, N notes, F fullscreen, L talk length, B backups, ? help.
(function () {
  const stage = document.getElementById("stage");
  const all = [...stage.querySelectorAll(":scope > section")];
  const body = document.body;
  const params = new URLSearchParams(location.search);
  // Talk lengths: each slide lists the shortest talk it belongs to (data-min = 5, 8 or 12).
  const LENGTHS = [5, 8, 12];
  let length = LENGTHS.includes(+params.get("length")) ? +params.get("length") : 12;
  let backups = params.get("backups") !== "0";
  let deck = [], idx = 0;

  function build() {
    deck = all.filter(s => s.dataset.backup ? backups : +(s.dataset.min || 12) <= length);
    document.getElementById("length").value = String(length);
    document.getElementById("backups").textContent = backups ? "Backups on" : "Backups off";
    // Footer with the page number of this talk length; backups are marked instead of numbered.
    const main = deck.filter(x => !x.dataset.backup);
    all.forEach(x => { x.querySelector(":scope > .foot")?.remove(); x.classList.toggle("in-deck", deck.includes(x)); });
    deck.forEach(x => {
      if (x.id === "cover") return;
      const f = document.createElement("p");
      f.className = "foot";
      f.innerHTML = `<span>Too Good to Be True · Linden Wang</span><span>${x.dataset.backup ? "BACKUP" : `${main.indexOf(x) + 1} / ${main.length}`}</span>`;
      x.append(f);
    });
  }

  // Section tracker in the top right of each content slide: where this slide sits in the story.
  const SECTIONS = ["Costs", "Luck", "Prediction", "What survives"];
  all.filter(s => s.dataset.section).forEach(s => {
    const t = document.createElement("p");
    t.className = "track";
    t.innerHTML = SECTIONS.map(n => `<span${n === s.dataset.section ? ' class="on"' : ""}>${n}</span>`).join("");
    s.append(t);
  });

  function fit() {
    const vp = document.getElementById("viewport").getBoundingClientRect();
    const k = Math.min(vp.width / 1920, vp.height / 1080);
    stage.style.transform = `translate(-50%, -50%) scale(${k})`;
  }

  function minutes(s) {
    const m = (s.querySelector("aside")?.textContent || "").match(/About (\d+) (seconds|minutes?)/i);
    return m ? (m[2].startsWith("second") ? +m[1] / 60 : +m[1]) : 0;
  }

  function show(i, push = true) {
    idx = Math.max(0, Math.min(deck.length - 1, i));
    const s = deck[idx];
    all.forEach(x => x.classList.toggle("active", x === s));
    document.getElementById("count").textContent = `${idx + 1} / ${deck.length}`;
    document.getElementById("progress").style.width = `${(100 * (idx + 1)) / deck.length}%`;
    const main = deck.filter(x => !x.dataset.backup);
    const total = main.reduce((a, x) => a + minutes(x), 0);
    const before = main.slice(0, main.indexOf(s)).reduce((a, x) => a + minutes(x), 0);
    const nxt = deck[idx + 1];
    document.getElementById("notes").innerHTML =
      `<p class="meta">${s.dataset.backup ? "BACKUP" : `SLIDE ${idx + 1} · ~${before.toFixed(1)} OF ~${total.toFixed(1)} MIN ELAPSED`}</p>` +
      `<p>${s.querySelector("aside")?.innerHTML || ""}</p>` +
      (nxt ? `<p class="next">Next: ${nxt.querySelector("h1,h2")?.textContent || nxt.id}</p>` : "");
    if (push) try { history.replaceState(null, "", `${location.pathname}${location.search}#${s.id}`); } catch (e) { /* sandboxed preview */ }
  }

  function setLength(n) {
    const cur = deck[idx];
    length = n; build();
    const at = deck.indexOf(cur);
    show(at >= 0 ? at : 0);
    const q = new URLSearchParams(location.search); q.set("length", n);
    try { history.replaceState(null, "", `?${q}#${deck[idx].id}`); } catch (e) { /* sandboxed preview */ }
  }

  let uiTimer;
  function poke() {
    body.classList.add("show-ui");
    clearTimeout(uiTimer);
    uiTimer = setTimeout(() => body.classList.remove("show-ui"), 2500);
  }

  document.addEventListener("keydown", e => {
    if (["SELECT", "INPUT"].includes(e.target.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key;
    if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(k)) { e.preventDefault(); show(idx + 1); }
    else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(k)) { e.preventDefault(); show(idx - 1); }
    else if (k === "Home") show(0);
    else if (k === "End") show(deck.length - 1);
    else if (k === "n" || k === "N") { body.classList.toggle("notes-open"); fit(); }
    else if (k === "f" || k === "F") toggleFull();
    else if (k === "l" || k === "L") setLength(LENGTHS[(LENGTHS.indexOf(length) + 1) % LENGTHS.length]);
    else if (k === "b" || k === "B") { backups = !backups; const cur = deck[idx]; build(); show(Math.max(0, deck.indexOf(cur))); }
    else if (k === "?") document.getElementById("help").classList.toggle("open");
    else if (k === "Escape") document.getElementById("help").classList.remove("open");
  });

  function toggleFull() {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen?.();
  }

  // Click the right or left third of the slide to move; swipe on touch screens.
  document.getElementById("viewport").addEventListener("click", e => {
    if (e.target.closest("a, .demo")) return;
    show(e.clientX > window.innerWidth / 3 ? idx + 1 : idx - 1);
  });
  let x0 = null;
  addEventListener("touchstart", e => { x0 = e.touches[0].clientX; }, { passive: true });
  addEventListener("touchend", e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 40) show(dx < 0 ? idx + 1 : idx - 1);
  });

  document.getElementById("prev").onclick = e => { e.stopPropagation(); show(idx - 1); };
  document.getElementById("next").onclick = e => { e.stopPropagation(); show(idx + 1); };
  document.getElementById("notesBtn").onclick = () => { body.classList.toggle("notes-open"); fit(); };
  document.getElementById("full").onclick = toggleFull;
  document.getElementById("backups").onclick = () => { backups = !backups; const cur = deck[idx]; build(); show(Math.max(0, deck.indexOf(cur))); };
  document.getElementById("length").onchange = e => setLength(+e.target.value);
  document.getElementById("helpBtn").onclick = () => document.getElementById("help").classList.add("open");
  document.getElementById("help").onclick = () => document.getElementById("help").classList.remove("open");
  // Buttons give focus back so Space and Enter keep moving slides.
  document.querySelectorAll("#bar button").forEach(b => b.addEventListener("click", () => b.blur()));
  addEventListener("mousemove", poke);
  addEventListener("resize", fit);
  document.addEventListener("fullscreenchange", fit);

  // Live demo: the website calculator's formulas (../reality_check.js) on slide-sized inputs.
  const demo = document.getElementById("demoForm");
  if (demo && typeof realityCheck === "function") {
    const out = id => document.getElementById(id);
    const pct = x => isNaN(x) ? "–" : (100 * x).toFixed(x > 0.995 || x < 0.005 ? 1 : 0) + "%";
    const update = () => {
      const v = Object.fromEntries([...new FormData(demo)].map(([k, x]) => [k, parseFloat(x)]));
      if (!(v.years > 0 && v.nTrials >= 1 && isFinite(v.sharpeAnn))) return;
      const r = realityCheck(v);
      out("dPsr").textContent = pct(r.psr);
      out("dDsr").textContent = pct(r.dsr);
      out("dLuck").textContent = r.luckSharpeAnn.toFixed(2);
      out("dFee").textContent = r.breakEvenFeeBps == null ? "–" : r.breakEvenFeeBps.toFixed(r.breakEvenFeeBps >= 100 ? 0 : 1);
      out("dVerdict").textContent =
        r.dsr >= 0.95 ? "Survives the luck test: even counting every variant, this Sharpe is unlikely to be chance."
        : r.psr >= 0.95 ? `Looks significant alone, but ${v.nTrials} variants could produce a Sharpe of about ${r.luckSharpeAnn.toFixed(2)} by luck. Unproven.`
        : "Not distinguishable from noise, even before counting the variants tried.";
    };
    demo.addEventListener("input", update);
    update();
  }

  if (params.get("notes") === "1") body.classList.add("notes-open");
  build();
  const start = deck.findIndex(s => "#" + s.id === location.hash);
  fit();
  show(start >= 0 ? start : 0, false);
  poke();
})();
