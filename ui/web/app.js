/* Jeveration Studio — Frontend Application (Vanilla ES2022, IT/EN, Dark/Light) */
(function () {
  "use strict";

  const PRESETS = [
    "A red fox standing in fresh snow at golden hour, dramatic rim light, photograph",
    "Minimalist architectural living room in natural morning daylight, travertine and warm oak, 35mm photograph",
    "Isometric miniature alpine cabin on a floating mossy rock, studio clay render, soft lighting",
    "Rainy Tokyo alley at dusk with glowing lanterns reflecting on wet asphalt, cinematic photography",
    "Studio portrait of an artisan ceramic vase with wild eucalyptus, soft window light"
  ];

  const PATH_KEYS = [
    { key: "weights_dir", i18n: "set.weights_dir" },
    { key: "models_dir", i18n: "set.models_dir" },
    { key: "gguf_dir", i18n: "set.gguf_dir" },
    { key: "gallery_dir", i18n: "set.gallery_dir" },
    { key: "logs_dir", i18n: "set.logs_dir" }
  ];

  const state = {
    lang: document.documentElement.lang === "en" ? "en" : "it",
    theme: document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark",
    dict: {},
    tab: "studio",
    mode: "t2i",
    engine: { loaded: false, engine: null, device: null, ready: false, vram: {} },
    catalog: {},
    config: null,
    pathStatus: {},
    telemetryHistory: [],
    denseFile: null,
    i2iFile: null,
    ws: null,
    setupPoll: null,
    updPoll: null,
    updLatest: null,
    browseTargetKey: null,
    browseCurr: ""
  };

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));

  function t(key, vars) {
    const table = state.dict[state.lang] || state.dict.it || {};
    let str = table[key] ?? (state.dict.en && state.dict.en[key]) ?? key;
    if (vars) {
      for (const [k, v] of Object.entries(vars)) {
        str = str.replace(new RegExp("\\{" + k + "\\}", "g"), String(v));
      }
    }
    return str;
  }

  function applyI18n() {
    document.documentElement.lang = state.lang;
    try { localStorage.setItem("jev.lang", state.lang); } catch (_) {}
    $("#btnLangToggle").textContent = state.lang.toUpperCase();
    $$("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    $$("[data-i18n-ph]").forEach((el) => {
      el.placeholder = t(el.dataset.i18nPh);
    });
    $$("[data-i18n-aria]").forEach((el) => {
      el.setAttribute("aria-label", t(el.dataset.i18nAria));
    });
    updateThemeBtn();
    updateStatusBadge();
  }

  function applyTheme(theme) {
    state.theme = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", state.theme);
    try { localStorage.setItem("jev.theme", state.theme); } catch (_) {}
    updateThemeBtn();
    drawSparkline();
  }

  function updateThemeBtn() {
    const btn = $("#btnThemeToggle");
    if (!btn) return;
    btn.textContent = state.theme === "dark" ? "🌙" : "☀️";
    btn.title = state.theme === "dark" ? t("top.theme_dark") : t("top.theme_light");
  }

  function applyScale(val) {
    document.documentElement.style.setProperty("--fs-scale", val);
    try { localStorage.setItem("jev.scale", val); } catch (_) {}
    $$(".font-scale-btn").forEach((b) => {
      b.setAttribute("aria-pressed", b.dataset.scale === String(val) ? "true" : "false");
    });
  }

  function toast(msg, isErr = false) {
    const c = $("#toastContainer");
    const div = document.createElement("div");
    div.className = "toast" + (isErr ? " error" : "");
    div.textContent = msg;
    c.appendChild(div);
    setTimeout(() => {
      div.remove();
    }, isErr ? 6000 : 3500);
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, opts);
    const ct = res.headers.get("content-type") || "";
    const data = ct.includes("application/json") ? await res.json() : await res.text();
    if (!res.ok) {
      const msg = (data && data.detail) || (typeof data === "string" ? data : res.statusText);
      throw new Error(msg);
    }
    return data;
  }

  function openModal(id) {
    const el = $("#" + id);
    if (el) el.hidden = false;
  }
  function closeModal(id) {
    const el = $("#" + id);
    if (el) el.hidden = true;
  }

  function confirmDialog(title, body) {
    return new Promise((resolve) => {
      $("#confirmTitle").textContent = title;
      $("#confirmBody").textContent = body;
      const okBtn = $("#btnConfirmOk");
      const cleanup = (ans) => {
        closeModal("confirmModal");
        okBtn.onclick = null;
        resolve(ans);
      };
      okBtn.onclick = () => cleanup(true);
      $$('[data-close="confirmModal"]').forEach((b) => {
        b.onclick = () => cleanup(false);
      });
      openModal("confirmModal");
    });
  }

  function openLightbox(src, title = "Preview") {
    $("#lightboxImg").src = src;
    $("#lightboxTitle").textContent = title;
    const dl = $("#lightboxDownload");
    dl.href = src;
    dl.download = (title || "jeveration").replace(/[^\w.-]+/g, "_") + ".png";
    openModal("lightboxModal");
  }

  // ---- Navigation ----------------------------------------------------------------------------------------------------
  function switchTab(tab) {
    state.tab = tab;
    $$(".tab-btn").forEach((b) => {
      b.setAttribute("aria-current", b.dataset.tab === tab ? "page" : "false");
    });
    $$(".tab-view").forEach((v) => {
      v.hidden = v.id !== "view-" + tab;
    });
    try {
      const u = new URL(location.href);
      u.searchParams.set("tab", tab);
      history.replaceState(null, "", u);
    } catch (_) {}
    if (tab === "gallery") loadGallery();
    if (tab === "setup") {
      loadCatalog();
      loadSetupChecks();
    }
    if (tab === "api") loadRequestLog();
    if (tab === "settings") loadSettings();
  }

  function switchSubtab(sub) {
    $$(".subtab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.subtab === sub);
    });
    $$(".subtab-panel").forEach((p) => {
      p.hidden = p.id !== "subtab-" + sub;
    });
    if (sub === "docs") loadDoc($("#docSelect").value);
    if (sub === "updates") checkUpdates(false);
  }

  function switchMode(mode) {
    state.mode = mode;
    $$(".seg-option[data-mode]").forEach((b) => {
      b.setAttribute("aria-checked", b.dataset.mode === mode ? "true" : "false");
    });
    $$(".mode-panel").forEach((p) => {
      p.hidden = p.id !== "mode-" + mode;
    });
  }

  // ---- Status & Telemetry --------------------------------------------------------------------------------------------
  function updateStatusBadge() {
    const e = state.engine || {};
    const dot = $("#hdrStatusDot");
    const txt = $("#hdrStatusText");
    const dev = $("#hdrDeviceText");
    const pill = $("#sideEngPill");
    const setupPill = $("#setupEngStatus");

    if (e.loaded) {
      dot.className = "status-dot status-ready";
      txt.textContent = `${t("top.engine_ready")} (${(e.engine || "").toUpperCase()})`;
      dev.textContent = `· ${e.device || "cuda"}`;
      if (pill) {
        pill.className = "status-pill ok";
        pill.textContent = `${(e.engine || "").toUpperCase()} · ${e.device || ""}`;
      }
      if (setupPill) {
        setupPill.className = "status-pill ok";
        setupPill.textContent = `${e.engine} · ${e.load_seconds ? e.load_seconds.toFixed(1) + "s" : "ready"}`;
      }
    } else {
      dot.className = "status-dot status-stopped";
      txt.textContent = t("top.engine_stopped");
      dev.textContent = "· —";
      if (pill) {
        pill.className = "status-pill idle";
        pill.textContent = t("top.engine_stopped");
      }
      if (setupPill) {
        setupPill.className = "status-pill idle";
        setupPill.textContent = t("top.engine_stopped");
      }
    }
    const i2iWarn = $("#i2iCapBanner");
    if (i2iWarn) i2iWarn.hidden = Boolean(e.loaded && e.can_i2i);
  }

  function ingestSystemSnapshot(snap) {
    if (!snap) return;
    if (snap.app && snap.app.version) {
      $("#hdrVersion").textContent = "v" + snap.app.version;
      $("#updCurrVer").textContent = snap.app.version;
      $("#footerLeft").textContent = `Jeveration Studio v${snap.app.version} · ${snap.app.os || ""} · API`;
    }
    if (snap.engine) {
      state.engine = snap.engine;
      updateStatusBadge();
    }
    const gpu = snap.gpu || {};
    const ram = snap.ram || {};
    const disk = snap.disk || {};
    const gal = snap.gallery || {};

    let vramPct = 0;
    if (gpu.available && gpu.total_gb) {
      vramPct = Math.round(((gpu.used_gb || 0) / gpu.total_gb) * 100);
      $("#kpiVram").textContent = `${gpu.used_gb} / ${gpu.total_gb} GB`;
      $("#hdrVramText").textContent = `· VRAM ${gpu.used_gb}/${gpu.total_gb}G`;
    } else {
      $("#kpiVram").textContent = "CPU / N/A";
      $("#hdrVramText").textContent = "· VRAM —";
    }
    if (ram.total_gb) $("#kpiRam").textContent = `${ram.used_gb} / ${ram.total_gb} GB`;
    if (disk.free_gb != null) $("#kpiDisk").textContent = `${disk.free_gb} GB`;
    if (gal.count != null) {
      const mb = ((gal.total_bytes || 0) / (1024 * 1024)).toFixed(1);
      $("#kpiGallery").textContent = `${gal.count} (${mb} MB)`;
    }

    state.telemetryHistory.push({
      vram: vramPct,
      ram: ram.percent || 0,
      cpu: snap.cpu_pct || 0
    });
    if (state.telemetryHistory.length > 48) state.telemetryHistory.shift();
    drawSparkline();
  }

  function drawSparkline() {
    const cv = $("#telemetrySpark");
    if (!cv) return;
    const dpr = window.devicePixelRatio || 1;
    const w = cv.clientWidth || 320;
    const h = cv.clientHeight || 92;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
    }
    const ctx = cv.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const cs = getComputedStyle(document.documentElement);
    const grid = cs.getPropertyValue("--chart-grid").trim() || "rgba(148,163,184,.14)";
    const c1 = cs.getPropertyValue("--chart-series-1").trim() || "#ffa940";
    const c2 = cs.getPropertyValue("--chart-series-2").trim() || "#37d4a0";
    const c3 = cs.getPropertyValue("--chart-series-3").trim() || "#38bdf8";

    ctx.strokeStyle = grid;
    ctx.lineWidth = 1;
    for (let i = 1; i <= 3; i++) {
      const y = (h / 4) * i;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    const pts = state.telemetryHistory;
    if (pts.length < 2) return;
    const plot = (key, color, fillAlpha) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      pts.forEach((p, idx) => {
        const x = (idx / (pts.length - 1)) * (w - 4) + 2;
        const y = h - 4 - (Math.max(0, Math.min(100, p[key])) / 100) * (h - 8);
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
      if (fillAlpha) {
        ctx.lineTo(w - 2, h - 2);
        ctx.lineTo(2, h - 2);
        ctx.closePath();
        ctx.fillStyle = fillAlpha;
        ctx.fill();
      }
    };
    plot("cpu", c3, null);
    plot("ram", c2, null);
    plot("vram", c1, cs.getPropertyValue("--chart-area-1").trim() || "rgba(255,169,64,.14)");
  }

  function connectTelemetryWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    try {
      const ws = new WebSocket(`${proto}//${location.host}/ws/events`);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "telemetry") ingestSystemSnapshot(msg.data);
        } catch (_) {}
      };
      ws.onclose = () => {
        setTimeout(connectTelemetryWs, 4000);
      };
      state.ws = ws;
    } catch (_) {}
  }

  // ---- Engine & Inference Actions ------------------------------------------------------------------------------------
  async function loadEngine(engine, device, threads) {
    $("#hdrStatusDot").className = "status-dot status-loading";
    $("#hdrStatusText").textContent = t("top.engine_loading");
    try {
      const res = await api("/v1/engine/load", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ engine, device, threads })
      });
      state.engine = res;
      updateStatusBadge();
      toast(t("msg.loaded", { e: res.engine, d: res.device, s: (res.load_seconds || 0).toFixed(1) }));
    } catch (err) {
      updateStatusBadge();
      toast(err.message, true);
    }
  }

  async function unloadEngine() {
    try {
      await api("/v1/engine/unload", { method: "POST" });
      state.engine = { loaded: false };
      updateStatusBadge();
      toast(t("msg.unloaded"));
    } catch (err) {
      toast(err.message, true);
    }
  }

  async function ensureEngineFor(needsI2I = false) {
    if (state.engine && state.engine.loaded) {
      if (needsI2I && !state.engine.can_i2i) {
        toast(t("studio.i2i_warn"), true);
        return false;
      }
      return true;
    }
    const eng = needsI2I ? "pytorch" : $("#quickEngineSel").value || "gguf";
    const thr = Number($("#engThreads")?.value || 8);
    await loadEngine(eng, "auto", thr);
    return Boolean(state.engine && state.engine.loaded);
  }

  function renderLatestImages(items, metaText) {
    $("#latestOutputMeta").textContent = metaText || "";
    const box = $("#latestOutputBody");
    box.innerHTML = "";
    const grid = document.createElement("div");
    grid.className = "preview-grid";
    items.forEach((it) => {
      const card = document.createElement("div");
      card.className = "preview-card";
      const img = document.createElement("img");
      img.src = it.url || it.src;
      img.alt = it.label || it.prompt || "Jeveration output";
      img.onclick = () => openLightbox(img.src, it.label || it.id || "Jeveration");
      card.appendChild(img);

      const body = document.createElement("div");
      body.className = "gal-body";
      const meta = document.createElement("div");
      meta.className = "gal-meta";
      meta.textContent = it.label || `${it.kind || ""} · seed ${it.seed ?? "—"} · ${Math.round(it.ms || 0)} ms`;
      body.appendChild(meta);

      const act = document.createElement("div");
      act.className = "gal-actions";
      if (it.prompt) {
        const bUse = document.createElement("button");
        bUse.className = "btn btn-secondary btn-sm";
        bUse.type = "button";
        bUse.textContent = t("studio.reuse");
        bUse.onclick = () => {
          switchMode("t2i");
          $("#t2iPrompt").value = it.prompt;
          if (it.seed != null) $("#t2iSeed").value = it.seed;
        };
        act.appendChild(bUse);
      }
      const aDl = document.createElement("a");
      aDl.className = "btn btn-primary btn-sm";
      aDl.href = img.src;
      aDl.download = (it.id || it.label || "jeveration") + ".png";
      aDl.textContent = t("studio.download");
      act.appendChild(aDl);
      body.appendChild(act);
      card.appendChild(body);
      grid.appendChild(card);
    });
    box.appendChild(grid);
  }

  async function runGenerate() {
    const prompt = $("#t2iPrompt").value.trim();
    if (!prompt) return toast(t("msg.prompt_req"), true);
    const btn = $("#btnGenerate");
    btn.disabled = true;
    try {
      if (!(await ensureEngineFor(false))) return;
      const seed = Number($("#t2iSeed").value || 0);
      const n = Number($("#t2iCount").value || 1);
      const res = await api("/v1/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, seed, n })
      });
      const first = res.results[0];
      renderLatestImages(res.results, `${Math.round(first?.ms || 0)} ms · n=${res.count}`);
      toast(t("msg.gen_ok", { ms: Math.round(first?.ms || 0) }));
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  }

  async function runDense() {
    if (!state.denseFile) return toast(t("msg.file_req"), true);
    const tasks = $$(".dense-task:checked").map((c) => c.value);
    const btn = $("#btnDense");
    btn.disabled = true;
    try {
      if (!(await ensureEngineFor(false))) return;
      const fd = new FormData();
      fd.append("file", state.denseFile);
      fd.append("tasks", (tasks.length ? tasks : ["seg", "depth", "normal"]).join(","));
      const res = await api("/v1/dense", { method: "POST", body: fd });
      const cards = [];
      for (const k of ["seg", "depth", "normal"]) {
        if (res[k]) {
          cards.push({
            url: res[k].url,
            id: res[k].id,
            label: `${k.toUpperCase()} (${Math.round(res.ms || 0)} ms)`,
            ms: res.ms
          });
        }
      }
      const range = res.depth_range_m ? `depth ${res.depth_range_m[0]}–${res.depth_range_m[1]} m` : "";
      renderLatestImages(cards, `${Math.round(res.ms || 0)} ms ${range ? "· " + range : ""}`);
      if (res.classes && res.classes.length) {
        const pills = document.createElement("div");
        pills.className = "chip-row";
        res.classes.forEach((c) => {
          const s = document.createElement("span");
          s.className = "status-pill info";
          s.textContent = c;
          pills.appendChild(s);
        });
        $("#latestOutputBody").appendChild(pills);
      }
      toast(t("msg.gen_ok", { ms: Math.round(res.ms || 0) }));
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  }

  async function runI2I() {
    if (!state.i2iFile) return toast(t("msg.file_req"), true);
    const btn = $("#btnI2I");
    btn.disabled = true;
    try {
      if (!(await ensureEngineFor(true))) return;
      const fd = new FormData();
      fd.append("file", state.i2iFile);
      fd.append("task", $("#i2iTask").value);
      fd.append("caption", $("#i2iCaption").value);
      fd.append("from_photo", $("#i2iFromPhoto").checked ? "true" : "false");
      fd.append("seed", $("#i2iSeed").value || "0");
      const res = await api("/v1/i2i", { method: "POST", body: fd });
      renderLatestImages([res], `${Math.round(res.ms || 0)} ms`);
      toast(t("msg.gen_ok", { ms: Math.round(res.ms || 0) }));
    } catch (err) {
      toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  }

  // ---- Gallery -------------------------------------------------------------------------------------------------------
  async function loadGallery() {
    const kind = $("#galFilterKind").value;
    const search = ($("#galSearch").value || "").trim().toLowerCase();
    const res = await api("/v1/gallery?limit=150" + (kind ? "&kind=" + encodeURIComponent(kind) : ""));
    let items = res.items || [];
    if (search) {
      items = items.filter((it) => ((it.prompt || "") + " " + (it.task || "") + " " + (it.id || "")).toLowerCase().includes(search));
    }
    const grid = $("#galleryGrid");
    grid.innerHTML = "";
    if (!items.length) {
      grid.innerHTML = `<p class="hint">${t("gal.empty")}</p>`;
      return;
    }
    items.forEach((it) => {
      const card = document.createElement("div");
      card.className = "gal-card";
      const img = document.createElement("img");
      img.src = it.url;
      img.loading = "lazy";
      img.alt = it.prompt || it.id;
      img.onclick = () => openLightbox(it.url, it.id);
      card.appendChild(img);

      const body = document.createElement("div");
      body.className = "gal-body";
      const meta = document.createElement("div");
      meta.className = "gal-meta";
      meta.innerHTML = `<span class="status-pill info">${(it.kind || "").toUpperCase()}</span><span>${Math.round(it.ms || 0)} ms · ${it.engine || ""}</span>`;
      body.appendChild(meta);

      const p = document.createElement("div");
      p.className = "gal-prompt";
      p.textContent = it.prompt || it.task || it.id;
      p.title = p.textContent;
      body.appendChild(p);

      const act = document.createElement("div");
      act.className = "gal-actions";
      if (it.prompt && it.kind === "t2i") {
        const bReuse = document.createElement("button");
        bReuse.className = "btn btn-secondary btn-sm";
        bReuse.type = "button";
        bReuse.textContent = t("studio.reuse");
        bReuse.onclick = () => {
          switchTab("studio");
          switchMode("t2i");
          $("#t2iPrompt").value = it.prompt;
          if (it.seed != null) $("#t2iSeed").value = it.seed;
        };
        act.appendChild(bReuse);
      }
      const aDl = document.createElement("a");
      aDl.className = "btn btn-secondary btn-sm";
      aDl.href = it.url;
      aDl.download = it.id + ".png";
      aDl.textContent = "PNG";
      act.appendChild(aDl);

      const bDel = document.createElement("button");
      bDel.className = "btn btn-danger btn-sm";
      bDel.type = "button";
      bDel.textContent = t("gal.delete");
      bDel.onclick = async () => {
        await api("/v1/gallery/" + encodeURIComponent(it.id), { method: "DELETE" });
        toast(t("msg.deleted"));
        loadGallery();
      };
      act.appendChild(bDel);

      body.appendChild(act);
      card.appendChild(body);
      grid.appendChild(card);
    });
  }

  // ---- Setup & Engine Catalog ----------------------------------------------------------------------------------------
  async function loadCatalog() {
    const res = await api("/v1/engines");
    state.catalog = res.catalog || {};
    const grid = $("#engineCatalogGrid");
    grid.innerHTML = "";
    Object.entries(state.catalog).forEach(([name, info]) => {
      const card = document.createElement("div");
      card.className = "summary-box";
      const ok = info.usable;
      card.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
          <strong>${name.toUpperCase()}</strong>
          <span class="status-pill ${ok ? "ok" : "warn"}">${ok ? t("eng.usable") : t("eng.missing")}</span>
        </div>
        <div class="hint" style="margin-bottom:8px;">${info.label || ""}</div>
        <div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:6px;">
          <span class="status-pill ${info.t2i ? "info" : "idle"}">${t("eng.cap_t2i")}</span>
          <span class="status-pill ${info.dense ? "info" : "idle"}">${t("eng.cap_dense")}</span>
          <span class="status-pill ${info.i2i ? "info" : "idle"}">${t("eng.cap_i2i")}</span>
        </div>
        ${info.missing && info.missing.length ? `<div class="hint">Missing: ${info.missing.join(", ")}</div>` : ""}
        ${info.note ? `<div class="hint">${info.note}</div>` : ""}
      `;
      grid.appendChild(card);
    });
  }

  async function loadSetupChecks() {
    const res = await api("/v1/setup/checks");
    $("#setupReadyBadge").textContent = `${res.ready}/${res.total} ready`;
    $("#setupReadyBadge").className = "status-pill " + (res.ready === res.total ? "ok" : "warn");
    const tb = $("#setupChecksTbody");
    tb.innerHTML = "";
    (res.checks || []).forEach((c) => {
      const tr = document.createElement("tr");
      const cls = c.ok ? "ok" : (c.optional ? "idle" : "err");
      const lbl = c.ok ? t("setup.ok") : (c.optional ? t("setup.opt") : t("setup.miss"));
      tr.innerHTML = `
        <td><strong>${c.name}</strong></td>
        <td><span class="status-pill ${cls}">${lbl}</span></td>
        <td class="fld-mono" style="word-break:break-word;">${c.detail || ""}</td>
      `;
      tb.appendChild(tr);
    });
    if (res.runner) updateSetupConsole(res.runner);
  }

  function updateSetupConsole(runner) {
    $("#setupRunnerStatus").textContent = runner.running ? `running: ${runner.action}` : `${runner.action || "idle"} (rc=${runner.code ?? "—"})`;
    const con = $("#setupConsole");
    if (runner.log && runner.log.length) {
      con.textContent = runner.log.join("");
      con.scrollTop = con.scrollHeight;
    }
    if (runner.running && !state.setupPoll) {
      state.setupPoll = setInterval(async () => {
        const st = await api("/v1/setup/state");
        updateSetupConsole(st);
        if (!st.running) {
          clearInterval(state.setupPoll);
          state.setupPoll = null;
          loadSetupChecks();
          loadCatalog();
        }
      }, 1000);
    }
  }

  async function runSetupAction(act) {
    try {
      await api("/v1/setup/run/" + encodeURIComponent(act), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ with_backbone: $("#chkWithBackbone").checked })
      });
      toast(t("msg.setup_started", { a: act }));
      const st = await api("/v1/setup/state");
      updateSetupConsole(st);
    } catch (err) {
      toast(err.message, true);
    }
  }

  // ---- Request Log ---------------------------------------------------------------------------------------------------
  async function loadRequestLog() {
    const res = await api("/v1/requests?last=200");
    const tb = $("#reqLogTbody");
    tb.innerHTML = "";
    (res.rows || []).forEach((r) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="fld-mono">${r.time || r.t || ""}</td>
        <td><span class="status-pill info">${r.kind || ""}</span></td>
        <td><span class="status-pill ${r.status === "ok" ? "ok" : "err"}">${r.status || ""}</span></td>
        <td class="num">${r.ms != null ? r.ms.toFixed(0) + " ms" : "—"}</td>
        <td style="word-break:break-word;">${r.detail || ""}</td>
      `;
      tb.appendChild(tr);
    });
  }

  // ---- Simplified Settings & Folder Browser --------------------------------------------------------------------------
  function populateSettingsForm(data) {
    const cfg = data.config || {};
    state.config = cfg;
    state.pathStatus = data.path_status || {};
    $("#setDefEng").value = cfg.engine?.default_engine || "gguf";
    $("#setDefDev").value = cfg.engine?.device || "auto";
    $("#setDefThr").value = cfg.engine?.threads ?? 8;
    $("#setAutoLoad").checked = Boolean(cfg.engine?.auto_load);
    $("#setApiPort").value = cfg.server?.api_port ?? 8077;
    $("#setUiLang").value = cfg.ui?.language || "it";
    $("#setUiTheme").value = cfg.ui?.theme || "dark";
    $("#setCheckUpd").checked = cfg.ui?.check_updates_on_start !== false;
    $("#rawTomlEditor").value = data.raw_toml || "";

    const grid = $("#pathsFormGrid");
    grid.innerHTML = "";
    PATH_KEYS.forEach(({ key, i18n }) => {
      const ps = state.pathStatus[key];
      const psOk = Boolean(ps && typeof ps === "object" ? ps.exists : ps);
      const div = document.createElement("div");
      div.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <label class="field-lbl" for="path_${key}">${t(i18n)}</label>
          <span class="status-pill ${psOk ? "ok" : "idle"}">${psOk ? "OK" : "new"}</span>
        </div>
        <div style="display:flex;gap:6px;">
          <input id="path_${key}" class="fld fld-mono" type="text" value="${cfg.paths?.[key] || ""}" />
          <button class="btn btn-secondary btn-sm" type="button" data-browse="${key}">${t("set.browse")}</button>
        </div>
      `;
      div.querySelector("[data-browse]").onclick = () => openFolderBrowser(key, div.querySelector("input").value);
      grid.appendChild(div);
    });
  }

  async function loadSettings() {
    const data = await api("/v1/settings");
    populateSettingsForm(data);
  }

  async function saveSettings() {
    const paths = {};
    PATH_KEYS.forEach(({ key }) => {
      paths[key] = $("#path_" + key).value.trim();
    });
    const payload = {
      engine: {
        default_engine: $("#setDefEng").value,
        device: $("#setDefDev").value,
        threads: Number($("#setDefThr").value || 8),
        auto_load: $("#setAutoLoad").checked
      },
      paths,
      server: { api_port: Number($("#setApiPort").value || 8077) },
      ui: {
        language: $("#setUiLang").value,
        theme: $("#setUiTheme").value,
        check_updates_on_start: $("#setCheckUpd").checked
      }
    };
    const res = await api("/v1/settings", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    state.lang = payload.ui.language;
    applyTheme(payload.ui.theme);
    applyI18n();
    loadSettings();
    toast(t("msg.saved"));
    return res;
  }

  async function openFolderBrowser(key, initial) {
    state.browseTargetKey = key;
    openModal("browseModal");
    await navigateBrowse(initial || "");
  }

  async function navigateBrowse(path) {
    const res = await api("/v1/fs/browse?path=" + encodeURIComponent(path || ""));
    state.browseCurr = res.path || "";
    $("#browseCurrPath").value = state.browseCurr;
    $("#btnBrowseUp").disabled = !res.parent && !res.path;
    $("#btnBrowseUp").onclick = () => navigateBrowse(res.parent || "");
    const list = $("#browseList");
    list.innerHTML = "";
    (res.entries || []).forEach((ent) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-ghost";
      btn.style.justifyContent = "flex-start";
      btn.textContent = "📁 " + ent.name;
      btn.onclick = () => navigateBrowse(ent.path);
      list.appendChild(btn);
    });
  }

  // ---- Updates -------------------------------------------------------------------------------------------------------
  async function checkUpdates(notifyIfCurrent = true) {
    try {
      const res = await api("/v1/updates/check");
      state.updLatest = res;
      if (res.current_version) $("#updCurrVer").textContent = res.current_version;
      $("#updLatestVer").textContent = res.latest_version ? `v${res.latest_version}` : (res.error || "—");
      const dot = $("#navUpdDot");
      const btnApply = $("#btnApplyUpdate");
      const notes = $("#updNotes");
      if (res.update_available) {
        dot.hidden = false;
        dot.textContent = t("top.upd_badge", { v: res.latest_version });
        $("#updMsg").textContent = t("upd.available", { v: res.latest_version });
        btnApply.hidden = false;
        if (res.release_notes) {
          notes.hidden = false;
          notes.textContent = res.release_notes;
        }
      } else {
        dot.hidden = true;
        btnApply.hidden = true;
        notes.hidden = true;
        $("#updMsg").textContent = res.ok ? t("upd.up_to_date") : (res.error || "");
        if (notifyIfCurrent && res.ok) toast(t("upd.up_to_date"));
      }
    } catch (err) {
      if (notifyIfCurrent) toast(err.message, true);
    }
  }

  async function applyUpdate() {
    const info = state.updLatest || {};
    const res = await api("/v1/updates/apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ asset_url: info.asset_url, target_version: info.latest_version })
    });
    if (res.manual_url) {
      window.open(res.manual_url, "_blank", "noopener");
      $("#updMsg").textContent = res.message || "";
      return;
    }
    if (!state.updPoll) {
      state.updPoll = setInterval(async () => {
        const st = await api("/v1/updates/status");
        $("#updProgFill").style.width = (st.progress || 0) + "%";
        $("#updMsg").textContent = st.message || st.status || "";
        if (st.status === "done" || st.status === "ready" || st.status === "error") {
          clearInterval(state.updPoll);
          state.updPoll = null;
          if (st.error) toast(st.error, true);
          else toast(st.message || "Update ready");
        }
      }, 700);
    }
  }

  async function loadDoc(id) {
    const pre = $("#docViewerPre");
    pre.textContent = "Loading...";
    try {
      const res = await api("/v1/docs/" + encodeURIComponent(id));
      pre.textContent = res.content || "";
    } catch (err) {
      pre.textContent = err.message;
    }
  }

  // ---- Init ----------------------------------------------------------------------------------------------------------
  async function init() {
    try {
      state.dict = await api("/static/i18n.json");
    } catch (_) {
      state.dict = { it: {}, en: {} };
    }

    // Presets
    const presetRow = $("#presetChips");
    PRESETS.forEach((p, idx) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip";
      b.textContent = `Preset ${idx + 1}`;
      b.title = p;
      b.onclick = () => { $("#t2iPrompt").value = p; };
      presetRow.appendChild(b);
    });
    $("#t2iPrompt").value = PRESETS[0];

    // Example images for Dense Prediction (4:3 room photos first)
    try {
      const ex = await api("/v1/examples");
      const exRow = $("#denseExampleRow");
      const allEx = ex.items || [];
      const rooms = allEx.filter((it) => it.name.toLowerCase().startsWith("room_"));
      const shown = rooms.length ? rooms : allEx.slice(0, 6);
      shown.forEach((item) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "chip";
        b.textContent = item.name;
        b.onclick = async () => {
          const resp = await fetch(item.url);
          const blob = await resp.blob();
          state.denseFile = new File([blob], item.name, { type: blob.type || "image/png" });
          $("#densePreview").src = URL.createObjectURL(blob);
          $("#densePreview").hidden = false;
        };
        exRow.appendChild(b);
      });
    } catch (_) {}

    // Events
    $$(".tab-btn").forEach((b) => { b.onclick = () => switchTab(b.dataset.tab); });
    $$(".subtab-btn").forEach((b) => { b.onclick = () => switchSubtab(b.dataset.subtab); });
    $$(".seg-option[data-mode]").forEach((b) => { b.onclick = () => switchMode(b.dataset.mode); });
    $$(".font-scale-btn").forEach((b) => { b.onclick = () => applyScale(b.dataset.scale); });
    $$("[data-close]").forEach((b) => { b.onclick = () => closeModal(b.dataset.close); });

    $("#btnThemeToggle").onclick = () => applyTheme(state.theme === "dark" ? "light" : "dark");
    $("#btnLangToggle").onclick = () => {
      state.lang = state.lang === "it" ? "en" : "it";
      applyI18n();
    };
    $("#btnRandSeed").onclick = () => { $("#t2iSeed").value = Math.floor(Math.random() * 1000000); };

    $("#denseFileInput").onchange = (ev) => {
      const f = ev.target.files?.[0];
      if (!f) return;
      state.denseFile = f;
      $("#densePreview").src = URL.createObjectURL(f);
      $("#densePreview").hidden = false;
    };
    $("#i2iFileInput").onchange = (ev) => {
      const f = ev.target.files?.[0];
      if (!f) return;
      state.i2iFile = f;
      $("#i2iPreview").src = URL.createObjectURL(f);
      $("#i2iPreview").hidden = false;
    };

    $("#btnGenerate").onclick = runGenerate;
    $("#btnDense").onclick = runDense;
    $("#btnI2I").onclick = runI2I;
    $("#btnQuickLoad").onclick = () => loadEngine($("#quickEngineSel").value, "auto", Number($("#engThreads").value || 8));
    $("#btnQuickUnload").onclick = unloadEngine;
    $("#btnEngLoad").onclick = () => loadEngine($("#engType").value, $("#engDevice").value, Number($("#engThreads").value || 8));
    $("#btnEngUnload").onclick = unloadEngine;

    $("#btnGalRefresh").onclick = loadGallery;
    $("#galFilterKind").onchange = loadGallery;
    $("#galSearch").oninput = loadGallery;
    $("#btnGalClear").onclick = async () => {
      const ok = await confirmDialog(t("gal.clear"), t("gal.clear_confirm"));
      if (!ok) return;
      await api("/v1/gallery?confirm=true", { method: "DELETE" });
      loadGallery();
    };

    $("#btnSetupRecheck").onclick = loadSetupChecks;
    $$("[data-setup-act]").forEach((b) => { b.onclick = () => runSetupAction(b.dataset.setupAct); });
    $("#btnClearLog").onclick = async () => {
      await api("/v1/requests", { method: "DELETE" });
      loadRequestLog();
    };

    $("#btnSaveSettings").onclick = saveSettings;
    $("#btnSaveRawToml").onclick = async () => {
      try {
        await api("/v1/settings/raw", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ content: $("#rawTomlEditor").value })
        });
        toast(t("msg.saved"));
        loadSettings();
      } catch (err) { toast(err.message, true); }
    };
    $("#btnBrowseSelect").onclick = () => {
      if (state.browseTargetKey && state.browseCurr) {
        $("#path_" + state.browseTargetKey).value = state.browseCurr;
      }
      closeModal("browseModal");
    };

    $("#btnCheckUpdates").onclick = () => checkUpdates(true);
    $("#btnApplyUpdate").onclick = applyUpdate;
    $("#docSelect").onchange = (ev) => loadDoc(ev.target.value);
    $("#btnCopyBibtex").onclick = () => {
      navigator.clipboard?.writeText($("#bibtexPre").textContent || "");
      toast(t("msg.copied"));
    };

    // Load initial config + telemetry
    try {
      const [sys, setData] = await Promise.all([api("/v1/system"), api("/v1/settings")]);
      ingestSystemSnapshot(sys);
      populateSettingsForm(setData);
      if (!localStorage.getItem("jev.lang") && setData.config?.ui?.language) {
        state.lang = setData.config.ui.language;
      }
      if (!localStorage.getItem("jev.theme") && setData.config?.ui?.theme) {
        applyTheme(setData.config.ui.theme);
      }
      $("#quickEngineSel").value = setData.config?.engine?.default_engine || "gguf";
    } catch (_) {}

    applyScale(localStorage.getItem("jev.scale") || "1");
    applyI18n();

    const params = new URLSearchParams(location.search);
    const reqTab = params.get("tab");
    if (reqTab && ["studio", "gallery", "setup", "api", "settings"].includes(reqTab)) {
      switchTab(reqTab);
    }

    connectTelemetryWs();
    setTimeout(() => {
      if (state.config?.ui?.check_updates_on_start !== false) checkUpdates(false);
    }, 1500);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
