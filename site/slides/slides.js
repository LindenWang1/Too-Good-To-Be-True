// Slide viewer for the final talk. No build step, no dependencies.
// Keys: arrows / space / PageUp-Down to move, O overview, N notes, F fullscreen, L talk length, B appendix, ? help.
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

  const SVG = "http://www.w3.org/2000/svg";
  // The SAAS mark: a curve over a filled peak, in the club's cyan-to-violet gradient (defined once in index.html).
  const LOGO = '<svg viewBox="0 0 46 28" aria-hidden="true"><path d="M0 28 C7 27 11 3 19 3 C26 3 29 19 35 23 C39 26 42 27 46 28 Z" fill="url(#saasGrad)"/>' +
    '<path d="M5 25.5 C11 24 13 12.5 19.5 13 C25 13.5 27 22 33 24.5" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>';
  document.querySelectorAll(".logo-here").forEach(el => { el.outerHTML = LOGO; });
  const split = v => (v || "").split("|").filter(x => x !== "");

  // Bar charts: each bar (an <i> with data-v) is drawn at data-v / data-max of its track; the value is written beside it.
  document.querySelectorAll(".hbars").forEach(ch => {
    const max = +ch.dataset.max;
    ch.querySelectorAll("i[data-v]").forEach(b => b.style.setProperty("--w", `${Math.max(0, (100 * +b.dataset.v) / max)}%`));
  });

  // Line charts: data-x (x values), data-series (JSON: name, colour variable, values), optional data-mark (an x to flag).
  document.querySelectorAll(".linechart").forEach(ch => {
    const W = 1580, H = 440, L = 100, R = 120, T = 20, B = 56;
    const xs = split(ch.dataset.x).map(Number), series = JSON.parse(ch.dataset.series);
    const ymax = +ch.dataset.ymax, yt = split(ch.dataset.yticks).map(Number);
    const X = v => L + ((W - L - R) * (v - xs[0])) / (xs[xs.length - 1] - xs[0]);
    const Y = v => T + (H - T - B) * (1 - v / ymax);
    const col = c => getComputedStyle(document.documentElement).getPropertyValue(`--${c}`).trim() || c;
    let g = "";
    yt.forEach(v => { g += `<line class="gl" x1="${L}" x2="${W - R + 10}" y1="${Y(v)}" y2="${Y(v)}"/><text class="tk" x="${L - 22}" y="${Y(v) + 8}" text-anchor="end">${v.toLocaleString("en-US")}</text>`; });
    xs.forEach(v => { g += `<text class="tk" x="${X(v)}" y="${H - 8}" text-anchor="middle">${v} bps</text>`; });
    if (ch.dataset.mark) {
      const m = X(+ch.dataset.mark);
      g += `<line class="mark" x1="${m}" x2="${m}" y1="${T - 10}" y2="${H - B}"/><text class="ann" x="${m + 16}" y="${T + 20}">${ch.dataset.markLabel || ""}</text>`;
    }
    series.forEach(s => {
      const c = col(s.c);
      g += `<polyline class="ln${s.d ? " dash" : ""}" stroke="${c}" points="${s.v.map((v, k) => `${X(xs[k])},${Y(v)}`).join(" ")}"/>`;
      s.v.forEach((v, k) => { g += `<circle r="9" fill="${c}" cx="${X(xs[k])}" cy="${Y(v)}"/>`; });
    });
    // End values in each line's colour, pushed apart so close lines stay readable.
    const ends = series.map(s => ({ s, y: Y(s.v[s.v.length - 1]) })).sort((a, b) => a.y - b.y);
    ends.forEach((e, k) => { if (k && e.y - ends[k - 1].y < 36) e.y = ends[k - 1].y + 36; });
    ends.forEach(e => { g += `<text class="lab" x="${W - R + 30}" y="${e.y + 9}" fill="${col(e.s.c)}">${e.s.v[e.s.v.length - 1].toLocaleString("en-US")}</text>`; });
    (ch.dataset.callouts ? JSON.parse(ch.dataset.callouts) : []).forEach(c => {
      const s = series[c.s], x = X(xs[c.k]), y = Y(s.v[c.k]);
      g += `<text class="ann" x="${x + (c.dx || 22)}" y="${y + (c.dy || 48)}">${c.t}</text>`;
    });
    ch.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${ch.getAttribute("aria-label") || ""}">${g}</svg>`;
  });

  // Cover art: the opening backtest's $1 growing to about $8, as rising bars; the last bar is the headline result.
  document.querySelectorAll(".bars").forEach(el => {
    const v = [1, 1.3, 1.15, 1.7, 2.4, 2.1, 3.2, 4.5, 3.9, 5.6, 6.8, 8];
    const W = 700, H = 760, gap = 14, bw = (W - gap * (v.length - 1)) / v.length, top = 70;
    // Bars run through the SAAS gradient, cyan to violet; the last one, the $8, is amber like every headline result.
    const stops = [[0, 182, 214], [74, 139, 251], [108, 90, 252], [153, 98, 253]];
    const tint = t => { const f = t * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(f)), u = f - i;
      return `rgb(${stops[i].map((c, j) => Math.round(c + (stops[i + 1][j] - c) * u)).join(",")})`; };
    let g = "";
    v.forEach((x, k) => {
      const h = ((H - top) * x) / 8, last = k === v.length - 1;
      g += `<rect x="${(k * (bw + gap)).toFixed(1)}" y="${(H - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="6" fill="${last ? "#E0A43A" : tint(k / (v.length - 2))}"/>`;
    });
    g += `<text class="lab" x="${W}" y="${top - 26}" text-anchor="end" fill="#8F6210">$8</text>`;
    g += `<text class="lab" x="0" y="${H - (H - top) / 8 - 22}" fill="#6E778B">$1</text>`;
    g += `<line x1="0" x2="${W}" y1="${H + 1}" y2="${H + 1}" stroke="#A3ABBD" stroke-width="2"/>`;
    g += `<text class="lab" x="0" y="${H + 52}" fill="#6E778B" style="font-size:20px;font-weight:500">ON PAPER · CARDANO · 2019–2022</text>`;
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H + 60}" aria-hidden="true">${g}</svg>`;
  });

  // Every slide with a title gathers what follows it into one block, centred in the space under the title.
  all.forEach(sec => {
    const h = sec.querySelector(":scope > h2");
    if (!h) return;
    const wrap = document.createElement("div");
    wrap.className = "body";
    [...sec.children].filter(c => c.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_PRECEDING && c.tagName !== "ASIDE")
      .forEach(c => wrap.append(c));
    h.after(wrap);
  });

  // Dot grids: one dot per strategy. data-on dots light up; data-was dots (from the step before) stay dim.
  document.querySelectorAll(".waffle").forEach(w => {
    const n = +w.dataset.n, on = +(w.dataset.on || 0), was = +(w.dataset.was || 0);
    w.innerHTML = Array.from({ length: n }, (_, k) => `<i${k < on ? ' class="on"' : k < was ? ' class="was"' : ""}></i>`).join("");
  });

  function build() {
    // data-min is the shortest talk a slide belongs to; data-max, where set, the longest.
    deck = all.filter(s => s.dataset.backup ? backups : +(s.dataset.min || 12) <= length && length <= +(s.dataset.max || 99));
    document.getElementById("length").value = String(length);
    document.getElementById("backups").textContent = backups ? "Backups on" : "Backups off";
    // Footer: the slide's source (data-src) on the left, its page number on the right. Appendix slides are A1, A2, ...
    const main = deck.filter(x => !x.dataset.backup), extra = deck.filter(x => x.dataset.backup);
    all.forEach(x => {
      x.querySelectorAll(":scope > .foot, :scope > .head, :scope > .prog").forEach(e => e.remove());
      x.classList.toggle("in-deck", deck.includes(x));
    });
    // Header: the talk's name, and its sections in order with the current one marked.
    const parts = [...new Set(main.map(x => x.dataset.section).filter(Boolean))];
    deck.forEach(x => {
      const h = document.createElement("div");
      h.className = "head";
      h.innerHTML = `<span class="deck"><span class="logo">${LOGO}SAAS</span><i></i>Too Good to Be True</span><ol>` +
        parts.map(p => `<li${p === x.dataset.section ? ' class="on"' : ""}>${p}</li>`).join("") +
        (x.dataset.backup ? `<li class="on">Appendix</li>` : "") + `</ol>`;
      x.prepend(h);
      const f = document.createElement("div");
      f.className = "foot";
      f.innerHTML = `<span class="src">${x.dataset.src || ""}</span>` +
        `<span class="pg">${x.dataset.backup ? `A${extra.indexOf(x) + 1}` : `${main.indexOf(x) + 1} / ${main.length}`}</span>`;
      // Progress through the talk, in the SAAS gradient along the bottom edge.
      const p = document.createElement("div");
      p.className = "prog";
      p.innerHTML = `<i style="--p: ${x.dataset.backup ? 100 : (100 * (main.indexOf(x) + 1)) / main.length}%"></i>`;
      x.append(f, p);
    });
  }

  function fit() {
    const vp = document.getElementById("viewport").getBoundingClientRect();
    const k = Math.min(vp.width / 1920, vp.height / 1080);
    stage.style.transform = `translate(-50%, -50%) scale(${k})`;
    // Overview tiles: four across, filling the window's width.
    stage.style.setProperty("--z", Math.max(0.08, (vp.width - 5 * 22 - 20) / 4 / 1920).toFixed(4));
  }

  function overview(on = !body.classList.contains("overview")) {
    body.classList.toggle("overview", on);
    fit();
    if (on) deck[idx].scrollIntoView({ block: "center" });
  }

  function minutes(s) {
    const m = (s.querySelector("aside")?.textContent || "").match(/About (\d+) (seconds|minutes?)/i);
    return m ? (m[2].startsWith("second") ? +m[1] / 60 : +m[1]) : 0;
  }

  function show(i, push = true) {
    idx = Math.max(0, Math.min(deck.length - 1, i));
    const s = deck[idx];
    all.forEach(x => x.classList.toggle("active", x === s));
    if (body.classList.contains("overview")) s.scrollIntoView({ block: "nearest" });
    document.getElementById("count").textContent = `${idx + 1} / ${deck.length}`;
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
    if (body.classList.contains("overview") && k === "Enter") { e.preventDefault(); overview(false); }
    else if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(k)) { e.preventDefault(); show(idx + 1); }
    else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(k)) { e.preventDefault(); show(idx - 1); }
    else if (k === "Home") show(0);
    else if (k === "End") show(deck.length - 1);
    else if (k === "n" || k === "N") { body.classList.toggle("notes-open"); fit(); }
    else if (k === "f" || k === "F") toggleFull();
    else if (k === "l" || k === "L") setLength(LENGTHS[(LENGTHS.indexOf(length) + 1) % LENGTHS.length]);
    else if (k === "b" || k === "B") { backups = !backups; const cur = deck[idx]; build(); show(Math.max(0, deck.indexOf(cur))); }
    else if (k === "o" || k === "O") overview();
    else if (k === "?") document.getElementById("help").classList.toggle("open");
    else if (k === "Escape") { document.getElementById("help").classList.remove("open"); overview(false); }
  });

  function toggleFull() {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen?.();
  }

  // Click the right or left third of the slide to move; swipe on touch screens.
  document.getElementById("viewport").addEventListener("click", e => {
    if (body.classList.contains("overview")) {
      const s = e.target.closest("#stage > section");
      if (s && deck.includes(s)) { overview(false); show(deck.indexOf(s)); }
      return;
    }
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
  document.getElementById("gridBtn").onclick = () => overview();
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
