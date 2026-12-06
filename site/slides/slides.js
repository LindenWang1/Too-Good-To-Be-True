// Slide viewer for the final talk. No build step, no dependencies.
// Keys: arrows / space / PageUp-Down to move, O overview, N notes, F fullscreen, L talk length, B appendix, ? help.
// slides.js draws every chart and diagram from the numbers written in index.html, adds each slide's header and
// footer, and on a phone held upright switches the deck to a one-column reading layout (body.reflow).
(function () {
  const stage = document.getElementById("stage");
  const viewport = document.getElementById("viewport");
  const all = [...stage.querySelectorAll(":scope > section")];
  const body = document.body;
  const params = new URLSearchParams(location.search);
  // Talk lengths: each slide lists the shortest talk it belongs to (data-min = 5, 8 or 12).
  const LENGTHS = [5, 8, 12];
  let length = LENGTHS.includes(+params.get("length")) ? +params.get("length") : 12;
  let backups = params.get("backups") !== "0";
  let deck = [], idx = 0;

  // Icons: Phosphor (regular weight, MIT licence), inlined so the deck works offline.
  const ICONS = {
    "arrow-left": "<path d=\"M224,128a8,8,0,0,1-8,8H59.31l58.35,58.34a8,8,0,0,1-11.32,11.32l-72-72a8,8,0,0,1,0-11.32l72-72a8,8,0,0,1,11.32,11.32L59.31,120H216A8,8,0,0,1,224,128Z\"/>",
    "arrow-right": "<path d=\"M221.66,133.66l-72,72a8,8,0,0,1-11.32-11.32L196.69,136H40a8,8,0,0,1,0-16H196.69L138.34,61.66a8,8,0,0,1,11.32-11.32l72,72A8,8,0,0,1,221.66,133.66Z\"/>",
    "timer": "<path d=\"M128,40a96,96,0,1,0,96,96A96.11,96.11,0,0,0,128,40Zm0,176a80,80,0,1,1,80-80A80.09,80.09,0,0,1,128,216ZM173.66,90.34a8,8,0,0,1,0,11.32l-40,40a8,8,0,0,1-11.32-11.32l40-40A8,8,0,0,1,173.66,90.34ZM96,16a8,8,0,0,1,8-8h48a8,8,0,0,1,0,16H104A8,8,0,0,1,96,16Z\"/>",
    "keyboard": "<path d=\"M224,48H32A16,16,0,0,0,16,64V192a16,16,0,0,0,16,16H224a16,16,0,0,0,16-16V64A16,16,0,0,0,224,48Zm0,144H32V64H224V192Zm-16-64a8,8,0,0,1-8,8H56a8,8,0,0,1,0-16H200A8,8,0,0,1,208,128Zm0-32a8,8,0,0,1-8,8H56a8,8,0,0,1,0-16H200A8,8,0,0,1,208,96ZM72,160a8,8,0,0,1-8,8H56a8,8,0,0,1,0-16h8A8,8,0,0,1,72,160Zm96,0a8,8,0,0,1-8,8H96a8,8,0,0,1,0-16h64A8,8,0,0,1,168,160Zm40,0a8,8,0,0,1-8,8h-8a8,8,0,0,1,0-16h8A8,8,0,0,1,208,160Z\"/>",
    "check": "<path d=\"M229.66,77.66l-128,128a8,8,0,0,1-11.32,0l-56-56a8,8,0,0,1,11.32-11.32L96,188.69,218.34,66.34a8,8,0,0,1,11.32,11.32Z\"/>",
    "check-circle": "<path d=\"M173.66,98.34a8,8,0,0,1,0,11.32l-56,56a8,8,0,0,1-11.32,0l-24-24a8,8,0,0,1,11.32-11.32L112,148.69l50.34-50.35A8,8,0,0,1,173.66,98.34ZM232,128A104,104,0,1,1,128,24,104.11,104.11,0,0,1,232,128Zm-16,0a88,88,0,1,0-88,88A88.1,88.1,0,0,0,216,128Z\"/>",
    "warning-circle": "<path d=\"M128,24A104,104,0,1,0,232,128,104.11,104.11,0,0,0,128,24Zm0,192a88,88,0,1,1,88-88A88.1,88.1,0,0,1,128,216Zm-8-80V80a8,8,0,0,1,16,0v56a8,8,0,0,1-16,0Zm20,36a12,12,0,1,1-12-12A12,12,0,0,1,140,172Z\"/>",
    "x-circle": "<path d=\"M165.66,101.66,139.31,128l26.35,26.34a8,8,0,0,1-11.32,11.32L128,139.31l-26.34,26.35a8,8,0,0,1-11.32-11.32L116.69,128,90.34,101.66a8,8,0,0,1,11.32-11.32L128,116.69l26.34-26.35a8,8,0,0,1,11.32,11.32ZM232,128A104,104,0,1,1,128,24,104.11,104.11,0,0,1,232,128Zm-16,0a88,88,0,1,0-88,88A88.1,88.1,0,0,0,216,128Z\"/>",
    "chart-line-up": "<path d=\"M232,208a8,8,0,0,1-8,8H32a8,8,0,0,1-8-8V48a8,8,0,0,1,16,0V156.69l50.34-50.35a8,8,0,0,1,11.32,0L128,132.69,180.69,80H160a8,8,0,0,1,0-16h40a8,8,0,0,1,8,8v40a8,8,0,0,1-16,0V91.31l-58.34,58.35a8,8,0,0,1-11.32,0L96,123.31l-56,56V200H224A8,8,0,0,1,232,208Z\"/>",
    "book-open": "<path d=\"M232,48H160a40,40,0,0,0-32,16A40,40,0,0,0,96,48H24a8,8,0,0,0-8,8V200a8,8,0,0,0,8,8H96a24,24,0,0,1,24,24,8,8,0,0,0,16,0,24,24,0,0,1,24-24h72a8,8,0,0,0,8-8V56A8,8,0,0,0,232,48ZM96,192H32V64H96a24,24,0,0,1,24,24V200A39.81,39.81,0,0,0,96,192Zm128,0H160a39.81,39.81,0,0,0-24,8V88a24,24,0,0,1,24-24h64Z\"/>",
    "bank": "<path d=\"M24,104H48v64H32a8,8,0,0,0,0,16H224a8,8,0,0,0,0-16H208V104h24a8,8,0,0,0,4.19-14.81l-104-64a8,8,0,0,0-8.38,0l-104,64A8,8,0,0,0,24,104Zm40,0H96v64H64Zm80,0v64H112V104Zm48,64H160V104h32ZM128,41.39,203.74,88H52.26ZM248,208a8,8,0,0,1-8,8H16a8,8,0,0,1,0-16H240A8,8,0,0,1,248,208Z\"/>",
  };
  const icon = name => `<svg viewBox="0 0 256 256" fill="currentColor" aria-hidden="true">${ICONS[name] || ""}</svg>`;

  // The SAAS mark: a curve over a filled peak, in the club's cyan-to-violet gradient (defined once in index.html).
  const LOGO = '<svg viewBox="0 0 46 28" aria-hidden="true"><path d="M0 28 C7 27 11 3 19 3 C26 3 29 19 35 23 C39 26 42 27 46 28 Z" fill="url(#saasGrad)"/>' +
    '<path d="M5 25.5 C11 24 13 12.5 19.5 13 C25 13.5 27 22 33 24.5" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>';
  document.querySelectorAll(".logo-here").forEach(el => { el.outerHTML = LOGO; });
  const split = v => (v || "").split("|").filter(x => x !== "");

  // Controls: an icon before each label (after it for Next); toggles get a box that shows a check when on.
  document.querySelectorAll("[data-icon]").forEach(el => {
    if (el.id === "next") el.insertAdjacentHTML("beforeend", icon(el.dataset.icon));
    else el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon));
  });
  document.querySelectorAll("#bar .toggle").forEach(b => b.insertAdjacentHTML("afterbegin", `<span class="chk">${icon("check")}</span>`));

  // Bar charts: each bar (an <i> with data-v) is drawn at data-v / data-max of its track; the value is written beside it.
  document.querySelectorAll(".hbars").forEach(ch => {
    const max = +ch.dataset.max;
    ch.querySelectorAll("i[data-v]").forEach(b => b.style.setProperty("--w", `${Math.max(0, (100 * +b.dataset.v) / max)}%`));
  });

  // Line charts: data-x (x values), data-series (JSON: name, colour variable, values), optional data-mark (an x to flag).
  // Each line draws itself from left to right; its points appear as the line reaches them.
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
      const c = col(s.c), pts = s.v.map((v, k) => [X(xs[k]), Y(v)]);
      const len = Math.ceil(pts.slice(1).reduce((a, p, k) => a + Math.hypot(p[0] - pts[k][0], p[1] - pts[k][1]), 0));
      g += `<polyline class="ln${s.d ? " dash" : ""}" style="--len: ${len}" stroke="${c}" points="${pts.map(p => p.join(",")).join(" ")}"/>`;
      pts.forEach((p, k) => { g += `<circle class="pt" style="--k: ${k}" r="9" fill="${c}" cx="${p[0]}" cy="${p[1]}"/>`; });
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

  // Number lines: each row maps data-lo..data-hi onto its track. A .dot sits at data-at, a .band, .gap or .zone spans
  // data-from..data-to, and data-ticks lists the values to mark (data-fmt="pct" writes 0.55 as 55%).
  document.querySelectorAll(".srow").forEach(row => {
    const lo = +row.dataset.lo, hi = +row.dataset.hi, track = row.querySelector(".strack");
    const at = v => (100 * (v - lo)) / (hi - lo);
    const fmt = t => row.dataset.fmt === "pct" ? `${Math.round(100 * +t)}%` : t.replace("-", "−");
    track.querySelectorAll(":scope > span").forEach(el => {
      if (el.innerHTML.trim()) el.innerHTML = `<span class="lab">${el.innerHTML}</span>`;
      if (el.classList.contains("dot")) {
        const x = at(+el.dataset.at);
        el.style.left = `${x}%`;
        el.style.setProperty("--x", `${x}%`);
        if (el.dataset.start) el.style.setProperty("--x0", `${at(+el.dataset.start)}%`);
        el.classList.toggle("start", x < 30);
        el.classList.toggle("end", x > 70);
      } else {
        const a = at(+el.dataset.from), b = at(+el.dataset.to);
        el.style.left = `${a}%`;
        el.style.width = `${b - a}%`;
      }
    });
    const ticks = split(row.dataset.ticks);
    ticks.forEach((t, k) => {
      const s = document.createElement("span");
      s.className = "tick" + (k === 0 ? " start" : k === ticks.length - 1 ? " end" : "");
      s.style.left = `${at(+t)}%`;
      s.innerHTML = `<span>${fmt(t)}</span>`;
      track.prepend(s);
    });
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

  // Dot grids: one dot per strategy, swept in counting order (--k sets each dot's delay).
  // data-on dots light up; data-was dots, removed by the latest test, start lit and fade to amber.
  // On the cover (.field), every strategy tried fades in and the one at data-glow lights up.
  document.querySelectorAll(".waffle").forEach(w => {
    const n = +w.dataset.n, on = +(w.dataset.on || 0), was = +(w.dataset.was || 0), glow = +(w.dataset.glow ?? -1);
    w.innerHTML = Array.from({ length: n }, (_, k) => {
      if (w.classList.contains("field")) return `<i${k === glow ? ' class="glow"' : ""} style="--k: ${k}"></i>`;
      if (k < on) return `<i class="on" style="--k: ${k}"></i>`;
      if (k < was) return `<i class="was" style="--k: ${k - on}"></i>`;
      return "<i></i>";
    }).join("");
  });

  // Dollars as squares, and coins as rings (filled when the coin's best backtest beat holding).
  document.querySelectorAll(".tiles").forEach(t => { t.innerHTML = Array.from({ length: +t.dataset.n }, (_, k) => `<i style="--k: ${k}"></i>`).join(""); });
  document.querySelectorAll(".coins").forEach(c => {
    const on = +(c.dataset.on || 0);
    c.innerHTML = Array.from({ length: +c.dataset.n }, (_, k) => `<i${k < on ? ' class="on"' : ""} style="--k: ${k}"></i>`).join("");
  });

  // Closing slide: an icon beside each audience.
  document.querySelectorAll(".ic[data-icon]").forEach(el => { el.innerHTML = icon(el.dataset.icon); });

  function build() {
    // data-min is the shortest talk a slide belongs to; data-max, where set, the longest.
    deck = all.filter(s => s.dataset.backup ? backups : +(s.dataset.min || 12) <= length && length <= +(s.dataset.max || 99));
    document.querySelectorAll("#bar [data-len]").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.len === length)));
    document.getElementById("backups").setAttribute("aria-pressed", String(backups));
    const main = deck.filter(x => !x.dataset.backup), extra = deck.filter(x => x.dataset.backup);
    all.forEach(x => {
      x.querySelectorAll(":scope > .foot, :scope > .head").forEach(e => e.remove());
      x.classList.toggle("in-deck", deck.includes(x));
    });
    // Header: the SAAS mark, and the talk's sections as a track. Each section's segment is as long as its number of
    // slides, past sections are full, and the current one fills up to this slide.
    const parts = [...new Set(main.map(x => x.dataset.section).filter(Boolean))];
    const inPart = p => main.filter(x => x.dataset.section === p);
    deck.forEach(x => {
      const cur = parts.indexOf(x.dataset.section);
      const li = parts.map((p, k) => {
        const n = inPart(p).length;
        const f = x.dataset.backup || k < cur ? 1 : k > cur ? 0 : (inPart(p).indexOf(x) + 1) / n;
        return `<li style="--n: ${n}; --f: ${f.toFixed(3)}"${k === cur ? ' class="on"' : ""}>${p}</li>`;
      }).join("") + (x.dataset.backup ? `<li class="on" style="--n: 2; --f: 1">Appendix</li>` : "");
      const h = document.createElement("div");
      h.className = "head";
      h.innerHTML = `<span class="logo">${LOGO}SAAS</span><ol>${li}</ol>`;
      x.prepend(h);
      // Footer: the slide's source (data-src) and its page. Appendix slides are A1, A2, ...
      const f = document.createElement("div");
      f.className = "foot";
      f.innerHTML = `<span class="src">${x.dataset.src || ""}</span>` +
        `<span class="pg">${x.dataset.backup ? `A${extra.indexOf(x) + 1}` : `${main.indexOf(x) + 1} / ${main.length}`}</span>`;
      x.append(f);
    });
  }

  // A phone held upright reads the deck as one column; anything wider sees the 1920 x 1080 stage, scaled to fit.
  function fit() {
    const reflow = !body.classList.contains("overview") && innerWidth < 700 && innerWidth < innerHeight;
    body.classList.toggle("reflow", reflow);
    if (reflow) body.style.setProperty("--bar-h", `${document.getElementById("bar").offsetHeight}px`);
    const vp = viewport.getBoundingClientRect();
    const k = Math.min(vp.width / 1920, vp.height / 1080);
    stage.style.transform = reflow ? "" : `translate(-50%, -50%) scale(${k})`;
    // Overview tiles: four across, filling the window's width (two on a narrow screen).
    const cols = vp.width < 700 ? 2 : 4;
    stage.style.setProperty("--cols", cols);
    stage.style.setProperty("--z", Math.max(0.08, (vp.width - (cols + 1) * 22 - 20) / cols / 1920).toFixed(4));
  }

  function overview(on = !body.classList.contains("overview")) {
    body.classList.toggle("overview", on);
    document.getElementById("gridBtn").setAttribute("aria-pressed", String(on));
    fit();
    if (on) deck[idx].scrollIntoView({ block: "center" });
  }

  function notes(on = !body.classList.contains("notes-open")) {
    body.classList.toggle("notes-open", on);
    document.getElementById("notesBtn").setAttribute("aria-pressed", String(on));
    fit();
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
    if (body.classList.contains("reflow")) viewport.scrollTop = 0;
    document.getElementById("count").textContent = `${idx + 1} / ${deck.length}`;
    document.getElementById("prev").disabled = idx === 0;
    document.getElementById("next").disabled = idx === deck.length - 1;
    const main = deck.filter(x => !x.dataset.backup);
    const total = main.reduce((a, x) => a + minutes(x), 0);
    const before = main.slice(0, main.indexOf(s)).reduce((a, x) => a + minutes(x), 0);
    const nxt = deck[idx + 1];
    document.getElementById("notes").innerHTML =
      `<p class="meta">${s.dataset.backup ? "Appendix slide, for questions."
        : `<span>Slide <b>${idx + 1}</b> of ${main.length}.</span><span>About <b>${before.toFixed(1)}</b> of ${total.toFixed(1)} minutes in.</span>`}</p>` +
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

  function toggleBackups() {
    backups = !backups;
    const cur = deck[idx];
    build();
    show(Math.max(0, deck.indexOf(cur)));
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
    else if (k === "n" || k === "N") notes();
    else if (k === "f" || k === "F") toggleFull();
    else if (k === "l" || k === "L") setLength(LENGTHS[(LENGTHS.indexOf(length) + 1) % LENGTHS.length]);
    else if (k === "b" || k === "B") toggleBackups();
    else if (k === "o" || k === "O") overview();
    else if (k === "?") document.getElementById("help").classList.toggle("open");
    else if (k === "Escape") { document.getElementById("help").classList.remove("open"); overview(false); }
  });

  function toggleFull() {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen?.();
  }

  // Click the right or left third of the slide to move; swipe sideways on touch screens. In the phone layout a tap
  // only scrolls, so reading never skips a slide; the buttons and swipes move.
  viewport.addEventListener("click", e => {
    if (body.classList.contains("overview")) {
      const s = e.target.closest("#stage > section");
      if (s && deck.includes(s)) { overview(false); show(deck.indexOf(s)); }
      return;
    }
    if (body.classList.contains("reflow") || e.target.closest("a, .demo, .guess")) return;
    show(e.clientX > window.innerWidth / 3 ? idx + 1 : idx - 1);
  });
  let t0 = null;
  addEventListener("touchstart", e => { t0 = [e.touches[0].clientX, e.touches[0].clientY]; }, { passive: true });
  addEventListener("touchend", e => {
    if (!t0 || body.classList.contains("overview")) return;
    const dx = e.changedTouches[0].clientX - t0[0], dy = e.changedTouches[0].clientY - t0[1]; t0 = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > 1.5 * Math.abs(dy)) show(dx < 0 ? idx + 1 : idx - 1);
  });

  document.getElementById("prev").onclick = e => { e.stopPropagation(); show(idx - 1); };
  document.getElementById("next").onclick = e => { e.stopPropagation(); show(idx + 1); };
  document.getElementById("notesBtn").onclick = () => notes();
  document.getElementById("full").onclick = toggleFull;
  document.getElementById("gridBtn").onclick = () => overview();
  document.getElementById("backups").onclick = toggleBackups;
  document.querySelectorAll("#bar [data-len]").forEach(b => { b.onclick = () => setLength(+b.dataset.len); });
  document.getElementById("helpBtn").onclick = () => document.getElementById("help").classList.add("open");
  document.getElementById("help").onclick = () => document.getElementById("help").classList.remove("open");
  // Buttons give focus back so Space and Enter keep moving slides.
  document.querySelectorAll("#bar button").forEach(b => b.addEventListener("click", () => b.blur()));
  addEventListener("mousemove", poke);
  addEventListener("resize", fit);
  document.addEventListener("fullscreenchange", () => {
    document.getElementById("full").setAttribute("aria-pressed", String(!!document.fullscreenElement));
    fit();
  });
  // Printing always uses the full slides, whatever the screen.
  addEventListener("beforeprint", () => body.classList.remove("reflow"));
  addEventListener("afterprint", fit);

  // Live demo: the website calculator's formulas (../reality_check.js) on slide-sized inputs. The verdict shows its
  // state three ways: an icon, a coloured ring and the sentence.
  const demo = document.getElementById("demoForm");
  if (demo && typeof realityCheck === "function") {
    const out = id => document.getElementById(id);
    const pct = x => isNaN(x) ? "–" : (100 * x).toFixed(x > 0.995 || x < 0.005 ? 1 : 0) + "%";
    const set = (id, text) => { const el = out(id); if (el.textContent !== text) { el.textContent = text; el.classList.remove("changed"); void el.offsetWidth; el.classList.add("changed"); } };
    const update = () => {
      const v = Object.fromEntries([...new FormData(demo)].map(([k, x]) => [k, parseFloat(x)]));
      if (!(v.years > 0 && v.nTrials >= 1 && isFinite(v.sharpeAnn))) return;
      const r = realityCheck(v);
      set("dPsr", pct(r.psr));
      set("dDsr", pct(r.dsr));
      set("dLuck", r.luckSharpeAnn.toFixed(2));
      set("dFee", r.breakEvenFeeBps == null ? "–" : r.breakEvenFeeBps.toFixed(r.breakEvenFeeBps >= 100 ? 0 : 1));
      const [state, ic, text] =
        r.dsr >= 0.95 ? ["pass", "check-circle", "Survives the luck test: even counting every variant, this Sharpe is unlikely to be chance."]
        : r.psr >= 0.95 ? ["unproven", "warning-circle", `Looks significant alone, but ${v.nTrials} variants could produce a Sharpe of about ${r.luckSharpeAnn.toFixed(2)} by luck. Unproven.`]
        : ["noise", "x-circle", "Not distinguishable from noise, even before counting the variants tried."];
      const verdict = out("dVerdict");
      verdict.dataset.state = state;
      verdict.innerHTML = `${icon(ic)}<span>${text}</span>`;
    };
    demo.addEventListener("input", update);
    update();
  }

  // The room's guess: typed on the method slide and repeated back on the luck test slide. It lives in this tab only.
  const guess = document.getElementById("guess"), echo = document.getElementById("guessEcho");
  if (guess && echo) {
    const store = v => { try { v === "" ? sessionStorage.removeItem("guess") : sessionStorage.setItem("guess", v); } catch (_) {} };
    const sync = () => {
      const n = parseInt(guess.value, 10);
      const ok = Number.isFinite(n) && n >= 0 && n <= 986;
      guess.classList.toggle("filled", ok);
      echo.textContent = ok ? `You guessed ${n.toLocaleString("en-US")}. The answer is 0.` : "What did you guess?";
      store(ok ? String(n) : "");
    };
    try { guess.value = sessionStorage.getItem("guess") ?? ""; } catch (_) {}
    guess.addEventListener("input", sync);
    // Enter or Escape hands the keys back to the slides.
    guess.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === "Escape") { e.preventDefault(); guess.blur(); } });
    sync();
  }

  if (params.get("notes") === "1") notes(true);
  build();
  const start = deck.findIndex(s => "#" + s.id === location.hash);
  fit();
  show(start >= 0 ? start : 0, false);
  poke();
})();
