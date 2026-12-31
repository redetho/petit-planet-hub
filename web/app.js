(() => {
  "use strict";

  // --- CONSTANTS & LABELS ---
  const TAB_ORDER = ["agora", "omnifolio", "vizinhos", "diarias"];
  const SEASON_LABELS = { spring: "Primavera", summer: "Verão", autumn: "Outono", winter: "Inverno" };
  const WEATHER_LABELS = { any: "Qualquer clima", rain: "Chuva", snow: "Neve" };
  const REGION_LABELS = { all: "Todas regiões", hexia: "Hexia", taffeh: "Taffeh", islet: "Ilhotas" };
  const TIME_LABELS = { day: "Dia (06h–18h)", night: "Noite (18h–06h)", all_day: "24 horas" };
  const SHORT_TIME = { day: "Dia", night: "Noite", all_day: "24h" };
  const CAT_LABELS = { all: "Tudo", fish: "Peixes", insect: "Insetos", shore: "Praia" };
  const OMNI_SUB_LABELS = { fish: "Peixes", insect: "Insetos", shore: "Costeiras", plants: "Plantas" };
  const RARITY_LABELS = { common: "Comum", rare: "Raro", legendary: "Dourado" };
  const BIOME_LABELS = {
    ocean: "Oceano",
    river: "Rio",
    shore: "Costa",
    forest: "Floresta",
    snow: "Neve",
    sky: "Céu",
    neighbor: "Vizinho"
  };

  // --- CRISP INLINE SVGS (Zero Unicode / Zero U+2610) ---
  const SVG_CHECK = `<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>`;
  const SVG_CHECK_SM = `<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>`;
  const SVG_CLOSE = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`;
  const SVG_CLOSE_SM = `<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`;
  const SVG_BACK = `<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="15 18 9 12 15 6"/></svg>`;
  const SVG_CHEVRON = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>`;
  const SVG_SEARCH = `<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><line x1="20" y1="20" x2="16.2" y2="16.2"/></svg>`;
  const SVG_COLLAPSE = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3"/></svg>`;
  const SVG_GEAR = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/></svg>`;
  const SVG_STAR = `<svg viewBox="0 0 24 24" width="9" height="9" fill="currentColor" aria-hidden="true"><path d="M12 2.4l2.9 6.03 6.64.94-4.82 4.67 1.15 6.61L12 17.5l-5.87 3.15 1.15-6.61L2.46 9.37l6.64-.94L12 2.4z"/></svg>`;
  const SVG_HEART = `<svg viewBox="0 0 24 24" width="11" height="11" fill="currentColor" aria-hidden="true"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>`;
  const SVG_SUN = `<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>`;
  const SVG_MOON = `<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"/></svg>`;
  const SVG_SCAN = `<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/></svg>`;
  const SVG_BOOK = `<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`;
  const SVG_EXT = `<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`;
  const SVG_SNOWFLAKE = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><line x1="12" y1="2" x2="12" y2="22"/><line x1="2" y1="12" x2="22" y2="12"/><line x1="4.9" y1="4.9" x2="19.1" y2="19.1"/><line x1="19.1" y1="4.9" x2="4.9" y2="19.1"/></svg>`;
  const SVG_CLOUD = `<svg viewBox="0 0 64 32" width="64" height="32" fill="currentColor" aria-hidden="true"><path d="M18 28h30a10 10 0 0 0 1.4-19.9A13 13 0 0 0 24.6 9.5 9 9 0 0 0 18 28z"/></svg>`;
  const SVG_SPARK = `<svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor" aria-hidden="true"><path d="M12 2l2.1 7.9L22 12l-7.9 2.1L12 22l-2.1-7.9L2 12l7.9-2.1L12 2z"/></svg>`;
  const SVG_WAVE = (fill) => `<svg viewBox="0 0 600 60" preserveAspectRatio="none" aria-hidden="true"><path d="M0 30 Q75 6 150 30 T300 30 T450 30 T600 30 L600 60 L0 60 Z" fill="${fill}"/></svg>`;

  // --- STATE ---
  const state = {
    data: {
      caught_ids: [],
      caught_crop_ids: [],
      caught_flower_ids: [],
      season: "winter",
      weather: "any",
      region: "all",
      dough_current: 6265,
      dough_goal: 100000,
      show_dough_goal: false,
      dailies: {},
      hidden_dailies: [],
      custom_dailies: [],
      gifted_neighbors: [],
      timers: [],
      always_on_top: true,
      pill_mode: false,
      opacity: 0.96,
      auto_neighbor_watch: true,
      auto_hide_on_alt_tab: true,
      pinned_ids: [],
      sound_enabled: true,
      theme: "light",
      language: "auto",
      onboarding_done: true,
      seasonal_fx: true,
      remote_manifest_url: "",
      data_version: "2026.12.31.1"
    },
    appVersion: "1.0.0",
    systemLanguage: "pt-BR",
    resetUtcHour: 11,
    tourStep: 0,
    dailyMeta: [],
    creatures: [],
    neighbors: [],
    recipes: { cooking_recipes: [], economy_tips: [] },
    crops: { single_harvest: [], multi_harvest: [], flowers: [], price_tiers: [], flower_colors: [], dreamcrown_steps: [] },
    imgCache: { cached_files: 0, cached_mb: 0, index_count: 0 },
    activeTab: "agora",
    // Agora filters
    catFilter: "all",
    rarityFilter: "all",
    agoraOnlyMissing: false,
    agoraOnlyWindow: false,
    agoraArea: "all",
    agoraSort: "price",
    search: "",
    timerLabelDraft: "",
    alertedTimers: new Set(),
    // Omnifólio filters
    omniSub: "fish",
    omniSearch: "",
    omniOnlyMissing: false,
    omniRarity: "all",
    openAlbums: new Set(),
    initializedAlbums: new Set(),
    // Neighbors & Recipes
    neighborSearch: "",
    neighborScanBusy: false,
    showServiceNpcs: false,
    recipeSearch: "",
    // Overlays & popups
    detail: null,
    navList: [],
    activeNeighbor: null,
    activeNeighborSource: "Auto",
    updateInfo: null,
    lastEventSeq: 0,
    lastPeriodKey: null
  };

  // --- v5.5 COZY WEB AUDIO CHIMES (zero external files) ---
  let _audioCtx = null;
  function playChime(kind) {
    if (state.data.sound_enabled === false) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!_audioCtx) _audioCtx = new AC();
      if (_audioCtx.state === "suspended") _audioCtx.resume().catch(() => {});
      const now = _audioCtx.currentTime;
      const seqs = {
        catch_common: [[523.25, 0, 0.14], [659.25, 0.08, 0.18]],
        catch_rare: [[587.33, 0, 0.14], [739.99, 0.07, 0.16], [880.0, 0.14, 0.24]],
        catch_legendary: [[523.25, 0, 0.14], [659.25, 0.06, 0.14], [783.99, 0.12, 0.16], [1046.5, 0.19, 0.34]],
        gift: [[783.99, 0, 0.13], [987.77, 0.08, 0.22]],
        celebrate: [[523.25, 0, 0.22], [659.25, 0.06, 0.24], [783.99, 0.12, 0.26], [987.77, 0.18, 0.36]],
        timer: [[659.25, 0, 0.2], [783.99, 0.14, 0.28]],
        click: [[480, 0, 0.05]]
      };
      const notes = seqs[kind] || seqs.click;
      for (const [freq, delay, dur] of notes) {
        const osc = _audioCtx.createOscillator();
        const gain = _audioCtx.createGain();
        osc.type = kind === "click" ? "sine" : "triangle";
        osc.frequency.setValueAtTime(freq, now + delay);
        gain.gain.setValueAtTime(0.0001, now + delay);
        gain.gain.exponentialRampToValueAtTime(kind === "click" ? 0.04 : 0.09, now + delay + 0.014);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + delay + dur);
        osc.connect(gain);
        gain.connect(_audioCtx.destination);
        osc.start(now + delay);
        osc.stop(now + delay + dur + 0.02);
      }
    } catch {}
  }

  // --- v5.5 LIGHTWEIGHT CANVAS PARTICLE FX (0% idle CPU) ---
  const _particles = [];
  let _fxRaf = null;
  function _prefersReducedMotion() {
    try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch { return false; }
  }
  function _resizeFxCanvas(cv) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = window.innerWidth;
    const h = window.innerHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
    }
    return dpr;
  }
  // --- i18n & Seasonal Helpers (v1.0.0) ---
  const I18N = window.PPH_I18N || {
    resolveLang: () => "pt-BR",
    t: (_l, k) => k,
    albumName: (a) => a,
    habitatName: (h) => h,
    shadowName: (s) => s,
    translateTip: (x) => x,
    giftLabel: (x) => x,
  };
  function currentLang() {
    return I18N.resolveLang(state.data.language || "auto", state.systemLanguage);
  }
  function tr(key, vars) {
    return I18N.t(currentLang(), key, vars);
  }
  function creatureName(c) {
    if (!c) return "";
    return currentLang() === "en" ? (c.name_en || c.name_pt || "") : (c.name_pt || c.name_en || "");
  }
  function plantName(p) {
    if (!p) return "";
    return currentLang() === "en" ? (p.en || p.pt || "") : (p.pt || p.en || "");
  }
  function nbRole(n) {
    if (!n) return "";
    return currentLang() === "en" ? (n.role_en || n.role_pt || "") : (n.role_pt || n.role_en || "");
  }
  function nbLikedTags(n) {
    if (!n) return [];
    if (currentLang() === "en" && Array.isArray(n.liked_tags_en) && n.liked_tags_en.length) return n.liked_tags_en;
    return Array.isArray(n.liked_tags) ? n.liked_tags : [];
  }
  function nbDisliked(n) {
    if (!n) return "";
    if (currentLang() === "en" && n.disliked_en) return n.disliked_en;
    return n.disliked || "";
  }
  function nbLikedGifts(n) {
    if (!n) return [];
    if (currentLang() === "en" && Array.isArray(n.liked_gifts_en) && n.liked_gifts_en.length) return n.liked_gifts_en;
    return Array.isArray(n.liked_gifts) ? n.liked_gifts : [];
  }
  function nbTip(n) {
    if (!n) return "";
    return currentLang() === "en" ? (n.tip_en || n.tip_pt || "") : (n.tip_pt || n.tip_en || "");
  }
  function seasonLabelOf(s) {
    return tr(`season_${s || "winter"}`);
  }
  function weatherLabelOf(w) {
    return tr(`weather_${w || "any"}`);
  }
  function timeLabelOf(tm) {
    if (tm === "day") return tr("time_day");
    if (tm === "night") return tr("time_night");
    return tr("time_all_long");
  }
  function shortTimeOf(tm) {
    if (tm === "day") return tr("time_day");
    if (tm === "night") return tr("time_night");
    return tr("time_all");
  }
  function applyStaticI18n() {
    const lang = currentLang();
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = tr(key);
    });
    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      const key = el.getAttribute("data-i18n-title");
      if (key) el.setAttribute("title", tr(key));
    });
    const nav = document.querySelector("nav.tabs");
    if (nav) nav.setAttribute("aria-label", tr("nav_aria"));
    const rl = $("#reset-label");
    if (rl) rl.textContent = `${tr("reset_prefix")} ${localResetTimeStr()}`;
  }

  let _seasonalPopulated = false;
  function syncSeasonalAmbient() {
    const box = $("#season-ambient");
    if (!box) return;
    const enabled = state.data.seasonal_fx !== false;
    document.body.classList.toggle("no-seasonal-fx", !enabled);
    if (!enabled) return;
    if (!_seasonalPopulated) {
      _seasonalPopulated = true;
      const configs = [
        { x: "9%", y: "24%", sz: "4px", dur: "11s", del: "0s", drift: "18px" },
        { x: "22%", y: "52%", sz: "5px", dur: "14s", del: "-3s", drift: "-20px" },
        { x: "35%", y: "18%", sz: "4px", dur: "12s", del: "-6s", drift: "22px" },
        { x: "48%", y: "66%", sz: "6px", dur: "15s", del: "-2s", drift: "-16px" },
        { x: "61%", y: "34%", sz: "4px", dur: "10s", del: "-5s", drift: "26px" },
        { x: "74%", y: "58%", sz: "5px", dur: "13s", del: "-8s", drift: "-24px" },
        { x: "86%", y: "28%", sz: "4px", dur: "12.5s", del: "-4s", drift: "14px" },
        { x: "93%", y: "72%", sz: "5px", dur: "11.5s", del: "-7s", drift: "-18px" },
        { x: "14%", y: "78%", sz: "4px", dur: "10.5s", del: "-1s", drift: "20px" },
      ];
      box.innerHTML = configs.map((cfg) =>
        `<span class="s-particle" style="--x:${cfg.x};--y:${cfg.y};--sz:${cfg.sz};--dur:${cfg.dur};--del:${cfg.del};--drift:${cfg.drift}"></span>`
      ).join("");
    }
    const isNight = currentPeriod() === "night" || state.data.theme === "dark";
    const s = state.data.season || "winter";
    const cls = (isNight && s !== "winter") ? "is-fireflies" : (s === "spring" ? "is-spring" : s === "summer" ? "is-summer" : s === "autumn" ? "is-autumn" : "is-winter");
    box.className = `season-ambient ${cls}`;
  }

  function _drawStar4(ctx, r) {
    ctx.beginPath();
    ctx.moveTo(0, -r);
    ctx.quadraticCurveTo(r * 0.22, -r * 0.22, r, 0);
    ctx.quadraticCurveTo(r * 0.22, r * 0.22, 0, r);
    ctx.quadraticCurveTo(-r * 0.22, r * 0.22, -r, 0);
    ctx.quadraticCurveTo(-r * 0.22, -r * 0.22, 0, -r);
    ctx.closePath();
    ctx.fill();
  }
  function _fxLoop() {
    const cv = $("#fx-canvas");
    if (!cv || !_particles.length) {
      if (cv && (cv.width !== 0 || cv.height !== 0)) {
        const ctx = cv.getContext("2d");
        if (ctx) ctx.clearRect(0, 0, cv.width, cv.height);
        cv.width = 0;
        cv.height = 0;
      }
      _fxRaf = null;
      return;
    }
    const dpr = _resizeFxCanvas(cv);
    const ctx = cv.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);

    for (let i = _particles.length - 1; i >= 0; i--) {
      const p = _particles[i];
      p.life -= p.decay;
      if (p.life <= 0) { _particles.splice(i, 1); continue; }
      p.vy += p.g;
      p.x += p.vx;
      p.y += p.vy;
      p.rot += p.vrot;
      ctx.save();
      ctx.globalAlpha = Math.max(0, Math.min(1, p.life));
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      ctx.fillStyle = p.color;
      if (p.shape === "star") _drawStar4(ctx, p.size);
      else {
        ctx.beginPath();
        ctx.arc(0, 0, p.size * 0.65, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
    _fxRaf = requestAnimationFrame(_fxLoop);
  }
  function spawnBurst(kind, anchorEl = null) {
    if (_prefersReducedMotion() || state.data.pill_mode) return;
    let x = window.innerWidth * 0.5;
    let y = window.innerHeight * 0.35;
    if (anchorEl && anchorEl.getBoundingClientRect) {
      const r = anchorEl.getBoundingClientRect();
      x = r.left + r.width / 2;
      y = r.top + r.height / 2;
    }
    const palettes = {
      common: ["#52A46D", "#8AD1A2", "#E6DFD3"],
      rare: ["#8E63DE", "#C3A5FA", "#F4D06F"],
      legendary: ["#E7A91E", "#F8D568", "#FFF1B8", "#69C489"],
      gift: ["#E87D90", "#F7B7C4", "#F4C653"],
      celebrate: ["#F4C653", "#69C489", "#A880F5", "#76B8E5"],
      festive: ["#F4C653", "#69C489", "#A880F5", "#76B8E5", "#F08DA4"]
    };
    const colors = palettes[kind] || palettes.common;
    const isWide = kind === "celebrate" || kind === "festive";
    const count = kind === "festive" ? 38 : (kind === "celebrate" ? 26 : (kind === "legendary" ? 15 : 10));
    const emit = () => {
      for (let i = 0; i < count; i++) {
        const angle = isWide
          ? (Math.PI * 0.12) + Math.random() * Math.PI * 0.76
          : Math.random() * Math.PI * 2;
        const speed = isWide ? 2.1 + Math.random() * 4.4 : 1.4 + Math.random() * 2.8;
        _particles.push({
          x: isWide ? window.innerWidth * (0.1 + Math.random() * 0.8) : x,
          y: isWide ? 70 + Math.random() * 46 : y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - (kind === "gift" ? 1.8 : 1.0),
          g: kind === "gift" ? -0.02 : 0.08,
          size: 3.5 + Math.random() * (kind === "festive" ? 5.2 : 4.2),
          rot: Math.random() * Math.PI,
          vrot: (Math.random() - 0.5) * 0.2,
          life: 1.0,
          decay: isWide ? 0.012 + Math.random() * 0.01 : 0.028 + Math.random() * 0.018,
          color: colors[i % colors.length],
          shape: i % 3 === 0 ? "dot" : "star"
        });
      }
      if (!_fxRaf) _fxRaf = requestAnimationFrame(_fxLoop);
    };
    emit();
    if (kind === "festive") setTimeout(emit, 260);
  }

  function periodShiftCountdown() {
    const now = new Date();
    const h = now.getHours();
    const target = new Date(now);
    const nextIsDay = !(h >= 6 && h < 18);
    if (h < 6) target.setHours(6, 0, 0, 0);
    else if (h < 18) target.setHours(18, 0, 0, 0);
    else { target.setDate(target.getDate() + 1); target.setHours(6, 0, 0, 0); }
    const diff = Math.max(0, Math.floor((target - now) / 1000));
    const hh = String(Math.floor(diff / 3600)).padStart(2, "0");
    const mm = String(Math.floor((diff % 3600) / 60)).padStart(2, "0");
    return currentLang() === "en"
      ? `${nextIsDay ? "Day" : "Night"} in ${hh}h${mm}`
      : `${nextIsDay ? "Dia" : "Noite"} em ${hh}h${mm}`;
  }

  async function togglePinned(id) {
    const cur = new Set(state.data.pinned_ids || []);
    const adding = !cur.has(id);
    if (adding) {
      if (cur.size >= 6) {
        toast(tr("toast_hunting_limit"));
        return;
      }
      cur.add(id);
    } else {
      cur.delete(id);
    }
    playChime("click");
    await patchState({ pinned_ids: Array.from(cur) }, true);
    toast(tr(adding ? "toast_pinned" : "toast_unpinned"));
  }

  // --- HELPERS ---
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n) => Number(n || 0).toLocaleString(currentLang() === "en" ? "en-US" : "pt-BR");

  function imgSrc(kind, name, directUrl, altList) {
    const q = new URLSearchParams({ kind, name: name || "?" });
    if (directUrl) q.set("url", directUrl);
    if (altList && altList.length) q.set("alt", altList.filter(Boolean).join("|"));
    return `/api/img?${q.toString()}`;
  }

  function cleanGift(raw) {
    return String(raw || "").split("(")[0].trim();
  }

  function isNonGiftableNpc(n) {
    if (!n) return false;
    if (["mobai", "elsasani", "trixie", "glenn"].includes(String(n.id || "").toLowerCase())) return true;
    const text = `${n.role_pt || ""} ${n.tip_pt || ""}`.toLowerCase();
    return (
      text.includes("não usa trilha") ||
      text.includes("sem trilha diária") ||
      text.includes("npc fixo") ||
      !(n.loved_gifts || []).length
    );
  }

  function giftableNeighbors() {
    return state.neighbors.filter((n) => !isNonGiftableNpc(n));
  }

  function isIsletCreature(c) {
    if (typeof c?.is_islet === "boolean") return c.is_islet;
    if (String(c?.region || "").toLowerCase() === "islet") return true;
    const alb = String(c?.album_pt || "").toLowerCase();
    return alb.includes("ilhota") || alb.includes("banho de neve") || alb.includes("floresta nevada");
  }

  function albumSortRank(albumName, season) {
    const low = String(albumName || "").toLowerCase();
    const isSpec = low.includes(": especiais") ? 0.5 : 0;
    if (season === "winter") {
      if (low.includes("banho de neve") || low.includes("floresta nevada")) {
        return low.includes("abismo") ? 0 : low.includes("rio") ? 0.2 : 0.4;
      }
      if (low.includes("quatro estações")) return 1 + isSpec;
      if (low.includes("inverno")) return 2;
      if (low.includes("mar aberto") || low.includes("ilhota")) return 3;
      if (low.includes("primavera") || low.includes("verão")) return 4;
      return 5;
    }
    if (season === "spring" || season === "summer") {
      if (low.includes("primavera") || low.includes("verão")) return 0;
      if (low.includes("quatro estações")) return 1 + isSpec;
      if (low.includes("mar aberto") || low.includes("ilhota")) return 2;
      if (low.includes("inverno") || low.includes("neve") || low.includes("nevada")) return 3;
      return 4;
    }
    if (low.includes("quatro estações")) return 0 + isSpec;
    if (low.includes("mar aberto") || low.includes("ilhota")) return 1;
    if (low.includes("inverno") || low.includes("neve") || low.includes("nevada")) return 2;
    return 3;
  }

  // Graceful v5.0 rarity / stars / biome / album resolution
  function getRarity(item) {
    const r = String(item?.rarity || "").toLowerCase();
    if (r === "common" || r === "rare" || r === "legendary") return r;
    const st = Number(item?.stars || 0);
    if (st >= 4) return "legendary";
    if (st === 3) return "rare";
    if (st >= 1) return "common";
    const price = Number(item?.price || 0);
    if (price >= 350) return "legendary";
    if (price >= 140) return "rare";
    return "common";
  }

  function getStars(item) {
    const st = Number(item?.stars || 0);
    if (st >= 1 && st <= 5) return st;
    const r = getRarity(item);
    if (r === "legendary") return Number(item?.price || 0) >= 600 ? 5 : 4;
    if (r === "rare") return 3;
    return Number(item?.price || 0) >= 80 ? 2 : 1;
  }

  function getBiome(item) {
    const b = String(item?.biome || "").toLowerCase();
    if (["ocean", "river", "shore", "forest", "snow", "sky", "neighbor"].includes(b)) return b;
    const hab = `${item?.habitat || ""} ${item?.album_pt || ""}`.toLowerCase();
    if (hab.includes("neve") || hab.includes("snow") || hab.includes("geleira") || hab.includes("inverno")) return "snow";
    if (item?.category === "shore" || hab.includes("praia") || hab.includes("costa") || hab.includes("maré") || hab.includes("recife")) return "shore";
    if (item?.category === "fish") {
      if (hab.includes("rio") || hab.includes("lago") || hab.includes("river") || hab.includes("cachoeira")) return "river";
      return "ocean";
    }
    if (hab.includes("céu") || hab.includes("aéreo") || hab.includes("sky") || hab.includes("montanha") || hab.includes("nuvem")) return "sky";
    return "forest";
  }

  function getAlbumPt(item) {
    if (item?.album_pt && String(item.album_pt).trim()) return String(item.album_pt).trim();
    const cat = item?.category;
    const hab = String(item?.habitat || "").toLowerCase();
    if (cat === "fish") {
      if (hab.includes("rio") || hab.includes("lago")) return "Peixes de Rio & Lago";
      if (hab.includes("oceano") || hab.includes("mar") || hab.includes("abismo")) return "Peixes Oceânicos";
      return "Peixes das Quatro Estações";
    }
    if (cat === "shore") return "Costeiras & Maré";
    if (cat === "insect") {
      if (hab.includes("neve") || hab.includes("inverno")) return "Canção da Floresta Nevada";
      if (hab.includes("aéreo") || hab.includes("montanha")) return "Asas do Vento & Montanha";
      return "Insetos da Floresta & Campo";
    }
    return "Coleção Geral";
  }

  function starsHtml(count, rarity) {
    const n = Math.max(1, Math.min(5, Number(count || 1)));
    return `<span class="star-row is-${rarity}" aria-label="${n} estrelas">${SVG_STAR.repeat(n)}</span>`;
  }

  function ambientBackdropHtml(biome) {
    if (biome === "ocean") {
      return `
        <div class="detail-ambient" aria-hidden="true">
          <div class="amb-wave is-back">${SVG_WAVE("rgba(255,255,255,0.42)")}</div>
          <div class="amb-wave">${SVG_WAVE("rgba(255,255,255,0.58)")}</div>
          <span class="amb-bubble" style="left:14%;width:9px;height:9px;animation-delay:0s"></span>
          <span class="amb-bubble" style="left:28%;width:6px;height:6px;animation-delay:1.8s"></span>
          <span class="amb-bubble" style="left:72%;width:10px;height:10px;animation-delay:0.9s"></span>
          <span class="amb-bubble" style="left:85%;width:7px;height:7px;animation-delay:3.1s"></span>
          <span class="amb-bubble" style="left:50%;width:5px;height:5px;animation-delay:4.2s"></span>
        </div>`;
    }
    if (biome === "river") {
      return `
        <div class="detail-ambient" aria-hidden="true">
          <div class="amb-wave is-back">${SVG_WAVE("rgba(255,255,255,0.36)")}</div>
          <div class="amb-wave">${SVG_WAVE("rgba(255,255,255,0.52)")}</div>
          <span class="amb-ripple" style="top:28%;left:12%;width:44px;animation-delay:0s"></span>
          <span class="amb-ripple" style="top:54%;left:68%;width:52px;animation-delay:1.4s"></span>
          <span class="amb-ripple" style="top:42%;left:76%;width:32px;animation-delay:2.9s"></span>
          <span class="amb-ripple" style="top:70%;left:18%;width:48px;animation-delay:3.6s"></span>
        </div>`;
    }
    if (biome === "shore") {
      return `
        <div class="detail-ambient" aria-hidden="true">
          <div class="amb-foam"></div>
          <span class="amb-bubble" style="left:18%;width:6px;height:6px;animation-delay:0.6s"></span>
          <span class="amb-bubble" style="left:80%;width:7px;height:7px;animation-delay:2.4s"></span>
        </div>`;
    }
    if (biome === "forest") {
      return `
        <div class="detail-ambient" aria-hidden="true">
          <span class="amb-mote" style="top:30%;left:16%;width:6px;height:6px;animation-delay:0s"></span>
          <span class="amb-mote" style="top:56%;left:82%;width:7px;height:7px;animation-delay:1.2s"></span>
          <span class="amb-mote" style="top:24%;left:74%;width:5px;height:5px;animation-delay:2.6s"></span>
          <span class="amb-mote" style="top:68%;left:22%;width:6px;height:6px;animation-delay:3.9s"></span>
          <span class="amb-mote" style="top:44%;left:10%;width:4px;height:4px;animation-delay:4.8s"></span>
        </div>`;
    }
    if (biome === "snow") {
      return `
        <div class="detail-ambient" aria-hidden="true">
          <span class="amb-flake" style="left:14%;animation-delay:0s;animation-duration:6.8s">${SVG_SNOWFLAKE}</span>
          <span class="amb-flake" style="left:32%;transform:scale(0.75);animation-delay:2.1s;animation-duration:8s">${SVG_SNOWFLAKE}</span>
          <span class="amb-flake" style="left:68%;transform:scale(0.85);animation-delay:1.1s;animation-duration:7.2s">${SVG_SNOWFLAKE}</span>
          <span class="amb-flake" style="left:86%;transform:scale(0.7);animation-delay:3.5s;animation-duration:8.4s">${SVG_SNOWFLAKE}</span>
          <span class="amb-flake" style="left:50%;transform:scale(0.6);animation-delay:4.8s;animation-duration:7.6s">${SVG_SNOWFLAKE}</span>
        </div>`;
    }
    if (biome === "sky") {
      return `
        <div class="detail-ambient" aria-hidden="true">
          <span class="amb-cloud" style="top:14px;left:10px;opacity:0.75">${SVG_CLOUD}</span>
          <span class="amb-cloud" style="top:38px;right:8px;transform:scale(0.8);opacity:0.6;animation-delay:-4s">${SVG_CLOUD}</span>
          <span class="amb-twinkle" style="top:24%;right:22%;animation-delay:0.4s">${SVG_SPARK}</span>
          <span class="amb-twinkle" style="top:60%;left:18%;transform:scale(0.75);animation-delay:1.9s">${SVG_SPARK}</span>
        </div>`;
    }
    return `<div class="detail-ambient" aria-hidden="true"><div class="amb-halo"></div></div>`;
  }

  function triggerPop(el) {
    if (!el) return;
    el.classList.remove("is-pop");
    void el.offsetWidth;
    el.classList.add("is-pop");
  }

  let toastTimer = null;
  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
  }

  async function api(path, opts = {}) {
    const init = { method: opts.method || "GET", headers: { "Content-Type": "application/json" } };
    if (opts.body !== undefined) init.body = JSON.stringify(opts.body);
    const res = await fetch(path, init);
    const data = await res.json().catch(() => ({}));
    if (!res.ok && data.error) throw new Error(data.error);
    return data;
  }

  async function patchState(patch, rerender = true) {
    try {
      const updated = await api("/api/state", { method: "POST", body: patch });
      state.data = { ...state.data, ...updated };
      syncChrome();
      if (rerender) renderTab();
      if (state.detail) renderDetail(false);
    } catch (e) {
      toast(e.message || tr("toast_save_err"));
    }
  }

  // --- TIME & GLOBAL RESET (Anchored at 11:00 UTC = 08:00 BRT) ---
  function currentPeriod() {
    const h = new Date().getHours();
    return h >= 6 && h < 18 ? "day" : "night";
  }

  function _nextGlobalResetDate(now = new Date()) {
    const utcH = Number.isFinite(Number(state.resetUtcHour)) ? Number(state.resetUtcHour) : 11;
    const target = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), utcH, 0, 0, 0));
    if (now >= target) target.setUTCDate(target.getUTCDate() + 1);
    return target;
  }

  function localResetTimeStr() {
    const target = _nextGlobalResetDate(new Date());
    return `${String(target.getHours()).padStart(2, "0")}:${String(target.getMinutes()).padStart(2, "0")}`;
  }

  function resetCountdown() {
    const now = new Date();
    const target = _nextGlobalResetDate(now);
    const diff = Math.max(0, Math.floor((target - now) / 1000));
    const hh = String(Math.floor(diff / 3600)).padStart(2, "0");
    const mm = String(Math.floor((diff % 3600) / 60)).padStart(2, "0");
    return `${hh}h${mm}`;
  }

  function hasReadyTimer() {
    const now = Date.now() / 1000;
    return (state.data.timers || []).some((t) => Number(t.end_ts) <= now);
  }

  function updateTabIndicator() {
    const idx = Math.max(0, TAB_ORDER.indexOf(state.activeTab));
    const ind = $("#tab-indicator");
    if (ind) ind.style.transform = `translateX(${idx * 100}%)`;
    document.querySelectorAll(".tab").forEach((b) => {
      const active = b.dataset.tab === state.activeTab;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-selected", active ? "true" : "false");
    });
  }

  const _clockCache = {
    clk: "",
    reset: "",
    pillExtraKey: "",
    dotAlert: null
  };

  function _updateClockAndPeriod(now = new Date()) {
    const clk = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    const p = currentPeriod();
    const reset = resetCountdown();

    if (state.lastPeriodKey && state.lastPeriodKey !== p) {
      const a = $("#header-alert");
      if (a) {
        a.textContent = p === "day" ? `${tr("time_day")} 06h` : `${tr("time_night")} 18h`;
        a.hidden = false;
        setTimeout(() => { a.hidden = true; }, 12000);
      }
      syncSeasonalAmbient();
    }
    state.lastPeriodKey = p;

    if (clk !== _clockCache.clk) {
      _clockCache.clk = clk;
      const hc = $("#header-clock");
      if (hc) hc.textContent = clk;
      const pc = $("#pill-clock");
      if (pc) pc.textContent = clk;
    }

    if (reset !== _clockCache.reset) {
      _clockCache.reset = reset;
      const rc = $("#reset-countdown");
      if (rc) rc.textContent = reset;
    }

    const alert = (state.data.timers || []).length > 0 && hasReadyTimer();
    if (alert !== _clockCache.dotAlert) {
      _clockCache.dotAlert = alert;
      const dot = $("#pill-status-dot");
      if (dot) dot.classList.toggle("is-alert", alert);
    }

    updatePillExtra();
  }

  function syncClockTick(force = false) {
    if (!force && (document.hidden || document.body.classList.contains("is-hidden"))) return;
    _updateClockAndPeriod();

    const timers = state.data.timers || [];
    if (timers.length === 0) return;

    const nowSec = Date.now() / 1000;
    document.querySelectorAll("[data-timer-end]").forEach((el) => {
      const rem = Math.max(0, Math.floor(Number(el.dataset.timerEnd) - nowSec));
      const label = rem === 0 ? tr("timer_ready") : `${String(Math.floor(rem / 60)).padStart(2, "0")}:${String(rem % 60).padStart(2, "0")}`;
      if (el.textContent !== label) el.textContent = label;
      el.classList.toggle("is-terra", rem === 0);
      const row = el.closest(".item-row");
      const dot = row?.querySelector(".status-dot");
      if (dot) dot.classList.toggle("is-alert", rem === 0);
      const tid = row?.querySelector("[data-timer-del]")?.dataset.timerDel;
      if (rem === 0 && tid && !state.alertedTimers.has(tid)) {
        state.alertedTimers.add(tid);
        playChime("timer");
        const tObj = timers.find((x) => x.id === tid);
        toast(tr("toast_timer_done", { label: tObj?.label || "Timer" }));
      }
    });
  }

  function syncChrome() {
    applyStaticI18n();
    const seasonLabel = seasonLabelOf(state.data.season);
    _updateClockAndPeriod();

    $("#header-season").textContent = seasonLabel;
    $("#pill-season").textContent = seasonLabel;

    const isPill = Boolean(state.data.pill_mode);
    const isDark = state.data.theme === "dark";
    document.body.classList.toggle("is-pill", isPill);
    document.body.classList.toggle("is-neighbor-card", isPill && Boolean(state.activeNeighbor));
    document.body.classList.toggle("theme-dark", isDark);
    $("#btn-auto-watch").classList.toggle("is-on", Boolean(state.data.auto_neighbor_watch));

    const btnTheme = $("#btn-theme-quick");
    if (btnTheme) {
      btnTheme.innerHTML = isDark ? SVG_SUN : SVG_MOON;
      const lbl = currentLang() === "en"
        ? (isDark ? "Switch to light mode" : "Enable Starry Night")
        : (isDark ? "Mudar para modo claro" : "Ativar Noite Estrelada");
      btnTheme.title = lbl;
      btnTheme.setAttribute("aria-label", lbl);
    }

    const sl = $("#opacity-slider");
    if (document.activeElement !== sl) sl.value = String(state.data.opacity ?? 0.96);

    const optLang = $("#opt-language");
    if (optLang) optLang.value = state.data.language || "auto";
    const optDark = $("#opt-dark-theme");
    if (optDark) optDark.checked = isDark;
    const optSound = $("#opt-sound");
    if (optSound) optSound.checked = state.data.sound_enabled !== false;
    const optSeasonal = $("#opt-seasonal-fx");
    if (optSeasonal) optSeasonal.checked = state.data.seasonal_fx !== false;
    $("#opt-alt-tab").checked = state.data.auto_hide_on_alt_tab !== false;
    $("#opt-pin").checked = Boolean(state.data.always_on_top);
    $("#opt-auto-watch").checked = Boolean(state.data.auto_neighbor_watch);
    $("#opt-show-dough").checked = Boolean(state.data.show_dough_goal);
    $("#opt-season").value = state.data.season || "winter";
    if (document.activeElement !== $("#opt-manifest-url")) {
      $("#opt-manifest-url").value = state.data.remote_manifest_url || "";
    }
    syncSeasonalAmbient();
    renderNeighborPopups();
  }

  function updatePillExtra() {
    const extraEl = $("#pill-extra");
    const seasonEl = $("#pill-season");
    const sepEl = $("#pill-sep");
    if (!extraEl) return;
    const timers = state.data.timers || [];
    const pinnedCount = (state.data.pinned_ids || []).length;
    if (timers.length) {
      const nowSec = Date.now() / 1000;
      const soonest = timers.reduce((a, b) => Number(a.end_ts) <= Number(b.end_ts) ? a : b);
      const rem = Math.max(0, Math.floor(Number(soonest.end_ts) - nowSec));
      const ready = rem === 0;
      const label = ready
        ? tr("timer_ready")
        : rem >= 3600
          ? `${Math.floor(rem / 3600)}h${String(Math.floor((rem % 3600) / 60)).padStart(2, "0")}`
          : `${String(Math.floor(rem / 60)).padStart(2, "0")}:${String(rem % 60).padStart(2, "0")}`;
      const key = `t:${ready ? "1" : "0"}:${label}`;
      if (key === _clockCache.pillExtraKey) return;
      _clockCache.pillExtraKey = key;
      extraEl.textContent = label;
      extraEl.classList.toggle("is-timer", !ready);
      extraEl.classList.toggle("is-alert", ready);
      extraEl.hidden = false;
      if (seasonEl) seasonEl.hidden = true;
      if (sepEl) sepEl.hidden = true;
    } else if (pinnedCount > 0) {
      const key = `p:${pinnedCount}`;
      if (key === _clockCache.pillExtraKey) return;
      _clockCache.pillExtraKey = key;
      extraEl.innerHTML = `${SVG_STAR} ${pinnedCount}`;
      extraEl.classList.remove("is-timer", "is-alert");
      extraEl.hidden = false;
      if (seasonEl) seasonEl.hidden = false;
      if (sepEl) sepEl.hidden = false;
    } else {
      if (_clockCache.pillExtraKey === "none") return;
      _clockCache.pillExtraKey = "none";
      extraEl.hidden = true;
      extraEl.classList.remove("is-timer", "is-alert");
      if (seasonEl) seasonEl.hidden = false;
      if (sepEl) sepEl.hidden = false;
    }
  }

  function findRecipeByGift(rawGift) {
    const clean = cleanGift(rawGift).toLowerCase().trim();
    if (!clean) return null;
    const list = state.recipes?.cooking_recipes || [];
    return list.find((r) => {
      const en = String(r.name_en || "").toLowerCase().trim();
      const pt = String(r.name_pt || "").toLowerCase().trim();
      return (en && (en === clean || clean.includes(en) || en.includes(clean))) ||
             (pt && (pt === clean || clean.includes(pt) || pt.includes(clean)));
    }) || null;
  }

  function giftChip(text, nb = null, tier = "loved") {
    const clean = cleanGift(text);
    const icons = nb?.gift_icons || {};
    const directUrl = icons[text] || icons[clean] || null;
    const recipe = findRecipeByGift(text);
    const tierCls = tier === "liked" ? "is-liked" : "is-loved";
    const img = `<img class="thumb-xs" src="${imgSrc("gift", clean, directUrl)}" alt="" loading="lazy" decoding="async" />`;
    const displayTxt = I18N.giftLabel(text, currentLang());
    if (recipe) {
      const recName = currentLang() === "en" ? (recipe.name_en || recipe.name_pt) : (recipe.name_pt || recipe.name_en);
      return `<button class="tag ${tierCls} is-recipe-link no-drag" type="button" data-open-recipe="${esc(recipe.id)}" title="${esc(tr("det_wiki_recipe", { name: recName }))}">${img}${esc(displayTxt)}<span class="recipe-link-dot" aria-hidden="true">${SVG_SPARK}</span></button>`;
    }
    return `<span class="tag ${tierCls}">${img}${esc(displayTxt)}</span>`;
  }

  function splitAvoidItems(raw) {
    const str = String(raw || "").trim();
    if (!str || str === "—" || str === "-") return [];
    return str.split(/\s*[·,]\s*/).map((s) => s.trim()).filter((s) => s && s !== "—");
  }

  function renderNeighborPopups() {
    const nb = state.activeNeighbor;
    const isPill = Boolean(state.data.pill_mode);
    const pillCardEl = $("#pill-neighbor-card");
    const pillCompactEl = $("#pill-compact");

    if (pillCardEl) pillCardEl.hidden = !isPill || !nb;
    if (pillCompactEl) pillCompactEl.hidden = isPill && Boolean(nb);

    if (!nb) {
      $("#neighbor-banner").hidden = true;
      document.body.classList.remove("is-neighbor-card");
      return;
    }
    const gifted = (state.data.gifted_neighbors || []).includes(nb.id);
    const av = imgSrc("neighbor", nb.name, nb.image_url, nb.aliases);
    const likedTags = nbLikedTags(nb).filter(Boolean);
    const avoidItems = splitAvoidItems(nbDisliked(nb));

    $("#neighbor-banner").hidden = false;
    $("#nb-avatar").src = av;
    $("#nb-name").textContent = nb.name;
    $("#nb-source").textContent = state.activeNeighborSource === "Auto" ? tr("source_auto") : (state.activeNeighborSource === "Manual" ? tr("source_manual") : state.activeNeighborSource);
    $("#nb-gifts").innerHTML = (nb.loved_gifts || []).slice(0, 4).map((g) => giftChip(g, nb, "loved")).join("");
    const nbTagsRow = $("#nb-tags-row");
    if (nbTagsRow) {
      if (likedTags.length) {
        nbTagsRow.innerHTML = `<strong>${esc(tr("sec_tags"))}:</strong> ${esc(likedTags.join(" · "))}`;
        nbTagsRow.hidden = false;
      } else {
        nbTagsRow.textContent = "";
        nbTagsRow.hidden = true;
      }
    }
    const nbAvoidRow = $("#nb-avoid-row");
    if (nbAvoidRow) {
      nbAvoidRow.innerHTML = `<strong>${esc(tr("sec_avoid"))}:</strong> ${esc(avoidItems.length ? avoidItems.join(" · ") : tr("avoid_none"))}`;
      nbAvoidRow.hidden = false;
    }
    $("#btn-nb-gift").textContent = tr(gifted ? "btn_delivered" : "btn_done");
    $("#btn-nb-gift").classList.toggle("is-sage", gifted);

    $("#pn-avatar").src = av;
    $("#pn-name").textContent = nb.name;
    $("#pn-role").textContent = nbRole(nb);
    $("#pn-gifts").innerHTML = (nb.loved_gifts || []).slice(0, 5).map((g) => giftChip(g, nb, "loved")).join("");
    const pnTagsSec = $("#pn-tags-sec");
    const pnTags = $("#pn-tags");
    if (pnTagsSec && pnTags) {
      pnTagsSec.hidden = !likedTags.length;
      pnTags.innerHTML = likedTags.map((t) => `<span class="pn-tag-chip is-liked-tag">${esc(t)}</span>`).join("");
    }
    const pnAvoid = $("#pn-avoid");
    if (pnAvoid) {
      pnAvoid.innerHTML = avoidItems.length
        ? avoidItems.map((a) => `<span class="pn-tag-chip is-avoid-tag">${esc(a)}</span>`).join("")
        : `<span class="pn-tag-chip is-none">${esc(tr("avoid_none"))}</span>`;
    }
    const pnStatus = $("#pn-status");
    if (pnStatus) pnStatus.textContent = tr(gifted ? "gift_done_status" : "gift_pending_status");
    $("#btn-pn-gift").textContent = tr(gifted ? "btn_delivered" : "btn_done");
    $("#btn-pn-gift").classList.toggle("is-sage", gifted);
  }

  function showNeighborPopup(nb, source = "Auto") {
    if ((source === "auto_watcher" || source === "Auto") && (state.data.gifted_neighbors || []).includes(nb.id)) {
      return;
    }
    state.activeNeighbor = nb;
    state.activeNeighborSource = source === "hotkey" ? "Ctrl+Shift+V" : source === "manual" ? "Manual" : "Auto";
    syncChrome();
    if (state.data.pill_mode) {
      api("/api/pill-hover", { method: "POST", body: { hovering: true, neighbor_card: true } }).catch(() => {});
    }
  }

  async function dismissNeighbor() {
    state.activeNeighbor = null;
    syncChrome();
    if (state.data.pill_mode) {
      await api("/api/pill-hover", { method: "POST", body: { hovering: false, neighbor_card: false } }).catch(() => {});
    }
  }

  // --- TOGGLE ACTIONS (with instant tactile spring pop & scroll preservation) ---
  function updateOmniHeaderProgress() {
    const progEl = $(".omni-progress");
    if (!progEl) return;
    const total = state.creatures.length;
    const caughtSet = new Set(state.data.caught_ids || []);
    const caughtCount = state.creatures.filter((c) => caughtSet.has(c.id)).length;
    const pct = total ? Math.round((caughtCount / total) * 100) : 0;
    const countEl = progEl.querySelector(".omni-count");
    if (countEl) countEl.innerHTML = `${caughtCount} / ${total}<span class="omni-pct">(${pct}%)</span>`;
    const fill = progEl.querySelector(".progress-fill");
    if (fill) fill.style.width = `${pct}%`;
    for (const cat of ["fish", "insect", "shore"]) {
      const catEl = progEl.querySelector(`[data-omni-stat="${cat}"]`);
      if (catEl) {
        const cAll = state.creatures.filter((c) => c.category === cat);
        const cGot = cAll.filter((c) => caughtSet.has(c.id)).length;
        catEl.textContent = `${cGot}/${cAll.length}`;
      }
    }
  }

  function updateAlbumRatio(albumCard) {
    if (!albumCard) return;
    const tiles = albumCard.querySelectorAll(".tile");
    const caught = albumCard.querySelectorAll(".tile.is-caught").length;
    const total = tiles.length;
    const ratio = albumCard.querySelector(".album-ratio");
    if (ratio) {
      ratio.textContent = `${caught}/${total}`;
      ratio.classList.toggle("is-complete", total > 0 && caught === total);
    }
    const fill = albumCard.querySelector(".progress-fill");
    if (fill) fill.style.width = `${total ? Math.round((caught / total) * 100) : 0}%`;
  }

  async function toggleCaught(kind, id, triggerEl = null) {
    const key = kind === "crop" ? "caught_crop_ids" : kind === "flower" ? "caught_flower_ids" : "caught_ids";
    const s = new Set(state.data[key] || []);
    const nowCaught = !s.has(id);
    if (nowCaught) s.add(id); else s.delete(id);
    const nextList = Array.from(s);
    state.data[key] = nextList;
    const payload = { [key]: nextList };
    let autoUnpinned = false;
    if (kind === "creature" && nowCaught && (state.data.pinned_ids || []).includes(id)) {
      const nextPins = (state.data.pinned_ids || []).filter((pid) => pid !== id);
      state.data.pinned_ids = nextPins;
      payload.pinned_ids = nextPins;
      autoUnpinned = true;
    }

    // In-place optimistic UI update + spring pop (keeps scroll position & focus!)
    if (nowCaught) {
      const targetItem = kind === "creature" ? state.creatures.find((x) => x.id === id) : null;
      const rKey = targetItem ? getRarity(targetItem) : "common";
      spawnBurst(autoUnpinned && rKey === "common" ? "rare" : rKey, triggerEl);
      playChime(`catch_${rKey}`);
      if (autoUnpinned) toast(tr("toast_auto_unpin"));
    }
    if (triggerEl) {
      triggerEl.classList.toggle("is-checked", nowCaught);
      triggerEl.innerHTML = nowCaught ? (triggerEl.classList.contains("tile-check") ? SVG_CHECK_SM : SVG_CHECK) : "";
      triggerPop(triggerEl);

      const tile = triggerEl.closest(".tile");
      if (tile) {
        tile.classList.toggle("is-caught", nowCaught);
        const albumCard = tile.closest(".album-card");
        updateAlbumRatio(albumCard);
        if (nowCaught && albumCard) {
          const tAll = albumCard.querySelectorAll(".tile").length;
          const tGot = albumCard.querySelectorAll(".tile.is-caught").length;
          if (tAll > 0 && tGot === tAll) {
            setTimeout(() => { spawnBurst("festive"); playChime("celebrate"); toast(tr("album_complete_toast")); }, 220);
          }
        }
      }
      const row = triggerEl.closest(".item-row");
      if (row) row.classList.toggle("is-done", nowCaught);
    }
    if (kind === "creature") updateOmniHeaderProgress();

    try {
      const updated = await api("/api/state", { method: "POST", body: payload });
      state.data = { ...state.data, ...updated };
      syncChrome();
      const needMissingRerender =
        (state.activeTab === "agora" && state.agoraOnlyMissing) ||
        (state.activeTab === "omnifolio" && state.omniOnlyMissing);
      if (!triggerEl || autoUnpinned || needMissingRerender) renderTab();
      if (state.detail) renderDetail(false);
    } catch (e) {
      toast(e.message || tr("toast_save_err"));
    }
  }

  async function toggleGift(id, triggerEl = null) {
    const s = new Set(state.data.gifted_neighbors || []);
    const nowGifted = !s.has(id);
    if (nowGifted) s.add(id); else s.delete(id);
    const nextList = Array.from(s);
    state.data.gifted_neighbors = nextList;

    if (nowGifted) {
      spawnBurst("gift", triggerEl);
      playChime("gift");
    }
    if (triggerEl) {
      triggerEl.classList.toggle("is-checked", nowGifted);
      triggerEl.innerHTML = nowGifted ? SVG_CHECK : "";
      triggerPop(triggerEl);
      const row = triggerEl.closest(".item-row");
      if (row) {
        row.classList.toggle("is-done", nowGifted);
        if (nowGifted) {
          const heart = row.querySelector(".nb-heart");
          if (heart) {
            heart.classList.remove("is-heartbeat");
            void heart.offsetWidth;
            heart.classList.add("is-heartbeat");
          }
        }
      }
    }
    const nbCount = $("#nb-gifted-count");
    if (nbCount) {
      const giftable = giftableNeighbors();
      nbCount.textContent = `${nextList.filter((gid) => giftable.some((n) => n.id === gid)).length} / ${giftable.length}`;
    }

    try {
      const updated = await api("/api/state", { method: "POST", body: { gifted_neighbors: nextList } });
      state.data = { ...state.data, ...updated };
      syncChrome();
      if (!triggerEl) renderTab();
      if (state.detail) renderDetail(false);
      if (nowGifted) {
        const giftable = giftableNeighbors();
        const doneN = nextList.filter((gid) => giftable.some((n) => n.id === gid)).length;
        if (giftable.length > 0 && doneN === giftable.length) {
          setTimeout(() => {
            spawnBurst("festive");
            playChime("celebrate");
            toast(tr("nb_celebrate"));
          }, 180);
          if (state.activeTab === "vizinhos" && triggerEl) renderTab();
        }
      }
      if (nowGifted && state.activeNeighbor?.id === id) {
        setTimeout(() => {
          if (state.activeNeighbor?.id === id && (state.data.gifted_neighbors || []).includes(id)) {
            dismissNeighbor();
          }
        }, 550);
      }
    } catch (e) {
      toast(e.message || tr("toast_save_err"));
    }
  }

  // --- DETAIL VIEW (Ambient Animated Habitat Backdrop + Prev/Next Stepping) ---
  function itemKeyForDetail(kind, item) {
    if (!item) return "";
    return item.id || `${kind}_${item.en}`;
  }

  function openDetail(kind, item, navList = null) {
    if (Array.isArray(navList)) state.navList = navList;
    state.detail = { kind, item };
    renderDetail(true);
  }

  function stepDetail(delta) {
    if (!state.detail || !state.navList.length) return;
    const { kind, item } = state.detail;
    const curId = itemKeyForDetail(kind, item);
    const idx = state.navList.findIndex((entry) => entry.kind === kind && entry.id === curId);
    if (idx < 0) return;
    const nextIdx = (idx + delta + state.navList.length) % state.navList.length;
    const target = state.navList[nextIdx];
    const nextItem = findItem(target.kind, target.id);
    if (!nextItem) return;
    state.detail = { kind: target.kind, item: nextItem };
    playChime("click");
    renderDetail(false);
    const sc = $("#detail-sheet")?.querySelector(".detail-scroll");
    if (sc) sc.scrollTop = 0;
  }

  function closeDetail() {
    const sheet = $("#detail-sheet");
    if (!state.detail || sheet.hidden) return;
    state.detail = null;
    sheet.classList.add("is-closing");
    setTimeout(() => {
      sheet.hidden = true;
      sheet.classList.remove("is-closing");
    }, 135);
  }

  function wikiUrlFor(item) {
    return "https://meowdb.com/db/petit-planet/";
  }

  function renderDetail(animateEntry = true) {
    const sheet = $("#detail-sheet");
    if (!state.detail) { sheet.hidden = true; return; }
    const prevScroll = sheet.querySelector(".detail-scroll")?.scrollTop || 0;
    const { kind, item } = state.detail;
    let bodyHtml = "";

    if (kind === "creature") {
      const got = (state.data.caught_ids || []).includes(item.id);
      const rarity = getRarity(item);
      const stars = getStars(item);
      const biome = getBiome(item);
      const albumPt = getAlbumPt(item);
      const src = imgSrc(item.category || "creature", item.image_name || item.name_en || item.name_pt, item.image_url, [item.name_en]);
      const lang = currentLang();
      const rawSeasons = item.seasons || [];
      const seasons = rawSeasons.length >= 4
        ? tr("all_seasons")
        : rawSeasons.map((s) => seasonLabelOf(s)).join(", ") || tr("all_seasons");
      const habDisp = I18N.habitatName(item.habitat || "—", lang);
      const regLabel = item.region === "islet"
        ? tr("area_islets")
        : item.region === "all"
          ? (lang === "en" ? "All regions" : "Todas regiões")
          : (REGION_LABELS[item.region] || item.region);
      const where = `${habDisp}${item.region && item.region !== "all" ? ` (${regLabel})` : ""}`;
      const shLabel = item.shadow
        ? (lang === "en" ? `${I18N.shadowName(item.shadow, lang)} shadow` : `Sombra ${item.shadow}`)
        : "";
      const sizeShadow = [item.size ? `${item.size}` : "", shLabel].filter(Boolean).join(" · ");
      const dispName = creatureName(item);
      const subName = lang === "en" ? "" : (item.name_en && item.name_en !== item.name_pt ? item.name_en : "");
      const dispAlbum = I18N.albumName(albumPt, lang);
      const dispTip = I18N.translateTip(item.tip, lang);

      bodyHtml = `
        <div class="detail-hero biome-${biome}">
          ${ambientBackdropHtml(biome)}
          <div class="detail-photo-frame is-${rarity}"><img src="${src}" alt="${esc(dispName)}" decoding="async" /></div>
          <div class="detail-badges">
            <span class="rarity-pill is-${rarity}">${tr(`rarity_${rarity}`)} ${starsHtml(stars, rarity)}</span>
            <span class="detail-album">${esc(dispAlbum)}</span>
            ${isIsletCreature(item) ? `<span class="islet-lock-badge">${esc(tr("islet_badge"))}</span>` : ""}
            ${item.price ? `<span class="tag is-gold mono-num">${fmt(item.price)} Dough</span>` : ""}
          </div>
          <div class="detail-name">${esc(dispName)}</div>
          ${subName ? `<div class="detail-en">${esc(subName)}</div>` : ""}
        </div>
        <div class="info-grid">
          <div class="info-card"><div class="info-k">${esc(tr("det_where"))}</div><div class="info-v">${esc(where)}</div></div>
          <div class="info-card"><div class="info-k">${esc(tr("det_time"))}</div><div class="info-v">${esc(timeLabelOf(item.time))}</div></div>
          <div class="info-card"><div class="info-k">${esc(tr("det_weather"))}</div><div class="info-v">${esc(weatherLabelOf(item.weather))}</div></div>
          <div class="info-card"><div class="info-k">${esc(tr("det_season"))}</div><div class="info-v">${esc(seasons)}</div></div>
        </div>
        ${sizeShadow ? `<div class="info-card"><div class="info-k">${esc(tr("det_size"))} / ${esc(tr("det_shadow"))}</div><div class="info-v">${esc(sizeShadow)}</div></div>` : ""}
        ${dispTip ? `<div class="tip-box">${esc(dispTip)}</div>` : ""}
        <div class="detail-actions">
          <button class="btn-solid ${got ? "is-sage" : ""}" id="det-toggle" type="button">${got ? `${SVG_CHECK} ${esc(tr("det_caught"))}` : esc(tr("det_mark_caught"))}</button>
          <button class="btn-outline" id="det-wiki" type="button">${SVG_EXT} Wiki</button>
        </div>`;
    } else if (kind === "crop" || kind === "flower") {
      const id = item.id || `${kind}_${item.en}`;
      const key = kind === "crop" ? "caught_crop_ids" : "caught_flower_ids";
      const got = (state.data[key] || []).includes(id);
      const biome = kind === "flower" ? "sky" : "forest";
      const src = imgSrc(kind, item.en, item.image_url, item.aliases_pt);
      const pName = plantName(item);
      const pCycle = currentLang() === "en" ? (item.cycle_en || item.cycle || (item.season === "all" ? tr("all_seasons") : seasonLabelOf(item.season))) : (item.cycle || (item.season === "all" ? tr("all_seasons") : seasonLabelOf(item.season)));
      const pTip = currentLang() === "en" ? (item.tip_en || item.tip || "") : (item.tip || "");
      bodyHtml = `
        <div class="detail-hero biome-${biome}">
          ${ambientBackdropHtml(biome)}
          <div class="detail-photo-frame is-plant"><img src="${src}" alt="${esc(pName)}" decoding="async" /></div>
          <div class="detail-badges">
            <span class="tag is-sage">${esc(tr(kind === "crop" ? "det_crop_label" : "det_flower_label"))}</span>
          </div>
          <div class="detail-name">${esc(pName)}</div>
          ${currentLang() === "en" ? "" : `<div class="detail-en">${esc(item.en || "")}</div>`}
        </div>
        <div class="info-grid">
          <div class="info-card"><div class="info-k">${esc(tr("det_cycle"))}</div><div class="info-v">${esc(pCycle)}</div></div>
          <div class="info-card"><div class="info-k">${esc(tr("det_category"))}</div><div class="info-v">${esc(tr(kind === "crop" ? "det_crop_cat" : "det_flower_cat"))}</div></div>
        </div>
        ${pTip ? `<div class="tip-box">${esc(pTip)}</div>` : ""}
        <div class="detail-actions">
          <button class="btn-solid ${got ? "is-sage" : ""}" id="det-toggle" type="button">${got ? `${SVG_CHECK} ${esc(tr("det_in_col"))}` : esc(tr("det_mark_have"))}</button>
          <button class="btn-outline" id="det-wiki" type="button">${SVG_EXT} Wiki</button>
        </div>`;
    } else if (kind === "neighbor") {
      const isNpc = isNonGiftableNpc(item);
      const gifted = (state.data.gifted_neighbors || []).includes(item.id);
      const src = imgSrc("neighbor", item.name, item.image_url, item.aliases);
      const likedTags = nbLikedTags(item).filter(Boolean);
      const avoidItems = splitAvoidItems(nbDisliked(item));
      const likedGifts = nbLikedGifts(item);
      const tipText = nbTip(item);
      bodyHtml = `
        <div class="detail-hero biome-neighbor">
          ${ambientBackdropHtml("neighbor")}
          <div class="detail-photo-frame is-round"><img src="${src}" alt="${esc(item.name)}" decoding="async" /></div>
          <div class="detail-name">${esc(item.name)}</div>
          <div class="detail-en">${esc(nbRole(item))}</div>
        </div>
        <div>
          <div class="section-label is-loved-label" style="padding:2px 2px 6px">${SVG_HEART} ${esc(tr("det_favorites_long"))}</div>
          <div class="gift-list">${(item.loved_gifts || []).map((g) => giftChip(g, item, "loved")).join("")}</div>
        </div>
        ${likedTags.length ? `
          <div>
            <div class="section-label" style="padding:2px 2px 6px">${esc(tr("sec_tags"))}</div>
            <div class="gift-list">${likedTags.map((t) => `<span class="pn-tag-chip is-liked-tag">${esc(t)}</span>`).join("")}</div>
          </div>` : ""}
        <div class="tip-box is-avoid">
          <div class="pn-sec-label is-avoid" style="margin-bottom:5px">${esc(tr("sec_avoid"))}</div>
          <div class="pn-chips">${avoidItems.length ? avoidItems.map((a) => `<span class="pn-tag-chip is-avoid-tag">${esc(a)}</span>`).join("") : `<span class="pn-tag-chip is-none">${esc(tr("avoid_none"))}</span>`}</div>
        </div>
        ${likedGifts.length ? `
          <div>
            <div class="section-label" style="padding:2px 2px 6px">${esc(tr("det_liked_long"))}</div>
            <div class="gift-list">${likedGifts.map((g) => giftChip(g, item, "liked")).join("")}</div>
          </div>` : ""}
        ${tipText ? `<div class="tip-box">${esc(tipText)}</div>` : ""}
        <div class="detail-actions">
          ${isNpc
            ? `<span class="npc-badge" style="padding:8px 12px;display:inline-flex;align-items:center">${esc(tr("det_fixed_npc"))}</span>`
            : `<button class="btn-solid ${gifted ? "is-sage" : ""}" id="det-toggle" type="button">${gifted ? `${SVG_CHECK} ${esc(tr("det_gift_given"))}` : esc(tr("det_mark_gift"))}</button>`}
          <button class="btn-outline" id="det-pill-preview" type="button" title="${esc(tr("det_pill_title"))}">${esc(tr("det_pill_btn"))}</button>
          <button class="btn-outline" id="det-wiki" type="button">${SVG_EXT} Wiki</button>
        </div>`;
    }

    sheet.classList.remove("is-closing");
    if (!animateEntry) sheet.style.animation = "none";
    else sheet.style.animation = "";

    const isPinned = kind === "creature" && (state.data.pinned_ids || []).includes(item.id);
    const canStep = state.navList.length > 1 && state.navList.some((x) => x.kind === kind && x.id === itemKeyForDetail(kind, item));
    sheet.innerHTML = `
      <div class="detail-nav">
        <div class="det-nav-group">
          <button class="btn-outline btn-xs" id="det-back" type="button">${SVG_BACK} ${esc(tr("back_btn"))}</button>
          ${canStep ? `
            <button class="det-step-btn" id="det-prev" type="button" title="${esc(tr("prev_title"))}" aria-label="Previous">${SVG_BACK}</button>
            <button class="det-step-btn" id="det-next" type="button" title="${esc(tr("next_title"))}" aria-label="Next">${SVG_CHEVRON}</button>` : ""}
        </div>
        ${kind === "creature"
          ? `<button class="detail-pin-btn ${isPinned ? "is-pinned" : ""}" id="det-pin" type="button">${SVG_STAR} ${esc(tr(isPinned ? "hunting_btn" : "hunt_btn"))}</button>`
          : `<span class="meta-muted">${esc(tr("esc_close"))}</span>`}
      </div>
      <div class="detail-scroll">${bodyHtml}</div>`;
    sheet.hidden = false;
    if (!animateEntry) sheet.querySelector(".detail-scroll").scrollTop = prevScroll;

    $("#det-back").addEventListener("click", closeDetail);
    const detPrev = $("#det-prev");
    if (detPrev) detPrev.addEventListener("click", () => stepDetail(-1));
    const detNext = $("#det-next");
    if (detNext) detNext.addEventListener("click", () => stepDetail(1));
    const detPin = $("#det-pin");
    if (detPin && kind === "creature") detPin.addEventListener("click", () => togglePinned(item.id));

    // Subtle 3D tilt + legendary specular sheen on hero photo frame
    const pFrame = sheet.querySelector(".detail-photo-frame");
    if (pFrame && !_prefersReducedMotion()) {
      pFrame.addEventListener("mousemove", (e) => {
        const r = pFrame.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        pFrame.style.setProperty("--tilt-y", `${(px * 9).toFixed(2)}deg`);
        pFrame.style.setProperty("--tilt-x", `${(-py * 9).toFixed(2)}deg`);
        pFrame.style.setProperty("--sheen-x", `${((px + 0.5) * 100).toFixed(1)}%`);
        pFrame.style.setProperty("--sheen-y", `${((py + 0.5) * 100).toFixed(1)}%`);
        pFrame.style.setProperty("--sheen-o", "1");
      });
      pFrame.addEventListener("mouseleave", () => {
        pFrame.style.setProperty("--tilt-y", "0deg");
        pFrame.style.setProperty("--tilt-x", "0deg");
        pFrame.style.setProperty("--sheen-o", "0");
      });
    }
    const detToggle = $("#det-toggle");
    if (detToggle) detToggle.addEventListener("click", (e) => {
      triggerPop(e.currentTarget);
      if (kind === "neighbor") toggleGift(item.id);
      else toggleCaught(kind, item.id || `${kind}_${item.en}`);
    });
    const detPillPreview = $("#det-pill-preview");
    if (detPillPreview && kind === "neighbor") detPillPreview.addEventListener("click", async () => {
      state.activeNeighbor = item;
      state.activeNeighborSource = "Manual";
      state.data.pill_mode = true;
      syncChrome();
      await api("/api/toggle-pill", { method: "POST", body: { pill_mode: true, neighbor_card: true } }).catch(() => {});
    });
    $("#det-wiki").addEventListener("click", () => {
      api("/api/open-wiki", { method: "POST", body: { url: wikiUrlFor(item), title: "MeowDB Wiki" } }).catch((err) => toast(err.message));
    });
  }

  // --- REUSABLE ROW & TILE RENDERERS ---
  function searchBarHtml(id, placeholder, value, clearId) {
    return `
      <div class="search-wrap">
        <span class="search-icon">${SVG_SEARCH}</span>
        <input class="input" id="${id}" placeholder="${esc(placeholder)}" value="${esc(value)}" />
        ${value ? `<button class="search-clear" id="${clearId}" type="button" title="Limpar">${SVG_CLOSE_SM}</button>` : ""}
      </div>`;
  }

  function creatureRowHtml(c) {
    const got = (state.data.caught_ids || []).includes(c.id);
    const rarity = getRarity(c);
    const stars = getStars(c);
    const dispName = creatureName(c);
    const habDisp = I18N.habitatName(c.habitat || "", currentLang());
    const src = imgSrc(c.category || "creature", c.image_name || c.name_en || c.name_pt, c.image_url, [c.name_en]);
    const urgBadge = c.time === "night"
      ? `<span class="urgency-chip is-night">${esc(tr("only_night"))}</span>`
      : c.time === "day"
        ? `<span class="urgency-chip is-day">${esc(tr("only_day"))}</span>`
        : "";
    return `
      <div class="item-row ${got ? "is-done" : ""}" data-open-kind="creature" data-open-id="${esc(c.id)}">
        <div class="photo-frame is-${rarity}">
          <img src="${src}" alt="" loading="lazy" decoding="async" />
        </div>
        <div class="item-body">
          <div class="item-title-line">
            <span class="item-title">${esc(dispName)}</span>
          </div>
          <div class="item-sub">${starsHtml(stars, rarity)}${urgBadge}<span class="item-sub-text">${esc(habDisp)} · ${esc(shortTimeOf(c.time))}</span></div>
        </div>
        ${c.price ? `<span class="price">${fmt(c.price)}</span>` : ""}
        <button class="check-btn ${got ? "is-checked" : ""}" type="button" data-stop data-catch-kind="creature" data-catch-id="${esc(c.id)}" aria-label="${esc(tr("det_caught"))}">${got ? SVG_CHECK : ""}</button>
      </div>`;
  }

  function creatureTileHtml(c) {
    const got = (state.data.caught_ids || []).includes(c.id);
    const rarity = getRarity(c);
    const stars = getStars(c);
    const dispName = creatureName(c);
    const src = imgSrc(c.category || "creature", c.image_name || c.name_en || c.name_pt, c.image_url, [c.name_en]);
    return `
      <div class="tile is-${rarity} ${got ? "is-caught" : ""}" data-open-kind="creature" data-open-id="${esc(c.id)}" role="button" tabindex="0">
        <button class="tile-check ${got ? "is-checked" : ""}" type="button" data-stop data-catch-kind="creature" data-catch-id="${esc(c.id)}" aria-label="${esc(tr("det_caught"))}">${got ? SVG_CHECK_SM : ""}</button>
        <div class="tile-img-wrap">
          <img src="${src}" alt="${esc(dispName)}" loading="lazy" decoding="async" />
        </div>
        <div class="tile-meta">
          ${starsHtml(stars, rarity)}
        </div>
        <div class="tile-name">${esc(dispName)}</div>
      </div>`;
  }

  function plantTileHtml(kind, p) {
    const id = p.id || `${kind}_${p.en}`;
    const key = kind === "crop" ? "caught_crop_ids" : "caught_flower_ids";
    const got = (state.data[key] || []).includes(id);
    const dispName = plantName(p);
    const src = imgSrc(kind, p.en, p.image_url, p.aliases_pt);
    return `
      <div class="tile is-plant ${got ? "is-caught" : ""}" data-open-kind="${kind}" data-open-id="${esc(id)}" role="button" tabindex="0">
        <button class="tile-check ${got ? "is-checked" : ""}" type="button" data-stop data-catch-kind="${kind}" data-catch-id="${esc(id)}" aria-label="${esc(tr("det_in_col"))}">${got ? SVG_CHECK_SM : ""}</button>
        <div class="tile-img-wrap">
          <img src="${src}" alt="${esc(dispName)}" loading="lazy" decoding="async" />
        </div>
        <div class="tile-name">${esc(dispName)}</div>
      </div>`;
  }

  // --- TAB 1: AGORA ---
  function renderAgora() {
    const p = currentPeriod();
    const s = state.data.season || "winter";
    const q = state.search.toLowerCase().trim();
    const sortLabels = { price: tr("sort_price"), rarity: tr("sort_rarity"), name: tr("sort_name") };
    const list = state.creatures
      .filter((c) => {
        if (state.catFilter !== "all" && c.category !== state.catFilter) return false;
        if (state.rarityFilter !== "all" && getRarity(c) !== state.rarityFilter) return false;
        if (state.agoraOnlyMissing && (state.data.caught_ids || []).includes(c.id)) return false;
        if (state.agoraOnlyWindow && c.time !== p) return false;
        if (Array.isArray(c.seasons) && c.seasons.length && !c.seasons.includes(s)) return false;
        if (c.time && c.time !== "all_day" && c.time !== p) return false;
        if (q && !`${c.name_pt || ""} ${c.name_en || ""} ${c.habitat || ""} ${c.album_pt || ""}`.toLowerCase().includes(q)) return false;
        return true;
      })
      .sort((a, b) => {
        if (state.agoraSort === "rarity") return getStars(b) - getStars(a) || (b.price || 0) - (a.price || 0);
        if (state.agoraSort === "name") return String(a.name_pt || a.name_en).localeCompare(String(b.name_pt || b.name_en), "pt-BR");
        return (b.price || 0) - (a.price || 0);
      });

    const pinnedList = (state.data.pinned_ids || [])
      .map((pid) => state.creatures.find((x) => x.id === pid))
      .filter(Boolean);
    const huntHtml = pinnedList.length ? `
      <div class="hunt-strip">
        <div class="hunt-head"><span>${esc(tr("hunting_now"))}</span><span class="mono-num">${pinnedList.length}/6</span></div>
        <div class="hunt-chips">
          ${pinnedList.map((hc) => `
            <div class="hunt-chip" data-open-kind="creature" data-open-id="${esc(hc.id)}" role="button" tabindex="0">
              <img src="${imgSrc(hc.category || "creature", hc.name_en || hc.name_pt, hc.image_url, [hc.name_en])}" alt="" decoding="async" />
              <span class="hunt-chip-name">${esc(creatureName(hc))}</span>
              <button class="hunt-chip-x" type="button" data-stop data-unpin-id="${esc(hc.id)}" title="${esc(tr("unpin_title"))}">${SVG_CLOSE_SM}</button>
            </div>`).join("")}
        </div>
      </div>` : "";

    let doughHtml = "";
    if (state.data.show_dough_goal) {
      const cur = Number(state.data.dough_current || 0);
      const goal = Math.max(1, Number(state.data.dough_goal || 100000));
      const pct = Math.min(100, Math.round((cur / goal) * 100));
      doughHtml = `
        <div class="dough-bar">
          <div class="dough-top">
            <span><strong class="mono-num">${fmt(cur)}</strong> <span class="meta-muted">/ ${fmt(goal)} (${pct}%)</span></span>
            <button class="icon-btn" id="btn-hide-dough" type="button" title="Ocultar">${SVG_CLOSE_SM}</button>
          </div>
          <div class="progress-track is-mini"><div class="progress-fill is-gold" style="width:${pct}%"></div></div>
        </div>`;
    }

    const moodHtml = p === "night"
      ? `<div class="period-mood-strip is-night" role="note">${SVG_MOON}<span>${esc(tr("mood_night"))}</span></div>`
      : `<div class="period-mood-strip is-day" role="note">${SVG_SUN}<span>${esc(tr("mood_day"))}</span></div>`;

    const mainList = list.filter((c) => !isIsletCreature(c));
    const isletList = list.filter((c) => isIsletCreature(c));
    const areaCounts = { all: list.length, main: mainList.length, islet: isletList.length };

    const sortBtnHtml = `<button class="sort-pill" id="btn-agora-sort" type="button">${esc(sortLabels[state.agoraSort] || tr("sort_price"))}</button>`;
    const sectionsHtml = (() => {
      if (!list.length) {
        return `<div class="card-section"><div class="empty-state">${esc(tr("empty_agora"))}</div></div>`;
      }
      if (state.agoraArea === "main") {
        return `
          <div class="section-label">
            <span>${esc(tr("main_islands"))} <span class="mono-num" style="margin-left:4px;opacity:0.75">${mainList.length}</span></span>
            ${sortBtnHtml}
          </div>
          <div class="card-section">
            ${mainList.length ? mainList.map(creatureRowHtml).join("") : `<div class="empty-state">${esc(tr("empty_main"))}</div>`}
          </div>`;
      }
      if (state.agoraArea === "islet") {
        return `
          <div class="section-label">
            <span>${esc(tr("islets_lock"))} <span class="mono-num" style="margin-left:4px;opacity:0.75">${isletList.length}</span></span>
            ${sortBtnHtml}
          </div>
          <div class="card-section">
            ${isletList.length ? isletList.map(creatureRowHtml).join("") : `<div class="empty-state">${esc(tr("empty_islets"))}</div>`}
          </div>`;
      }
      return `
        <div class="section-label">
          <span>${esc(tr("main_islands"))} <span class="mono-num" style="margin-left:4px;opacity:0.75">${mainList.length}</span></span>
          ${sortBtnHtml}
        </div>
        <div class="card-section">
          ${mainList.length ? mainList.map(creatureRowHtml).join("") : `<div class="empty-state">${esc(tr("empty_main"))}</div>`}
        </div>
        ${isletList.length ? `
          <div class="section-label is-islet-label">
            <span>${esc(tr("islets_lock"))} <span class="mono-num" style="margin-left:4px;opacity:0.75">${isletList.length}</span></span>
            <span class="islet-lock-badge">Starsea Voyage</span>
          </div>
          <div class="card-section">
            ${isletList.map(creatureRowHtml).join("")}
          </div>` : ""}`;
    })();

    const catEntries = [["all", tr("all")], ["fish", tr("cat_fish")], ["insect", tr("cat_insect")], ["shore", tr("cat_shore")]];
    return `
      <div class="view-stage">
        ${doughHtml}
        ${huntHtml}
        <div class="toolbar">
          ${searchBarHtml("inp-search", tr("search_agora"), state.search, "btn-clear-search")}
        </div>
        <div class="chip-bar">
          ${catEntries.map(([k, v]) => `<button class="filter-chip ${state.catFilter === k ? "is-active" : ""}" type="button" data-cat="${k}">${esc(v)}</button>`).join("")}
        </div>
        <div class="chip-bar is-compact">
          <div class="chip-group">
            ${[["all", tr("all_f")], ["rare", tr("rarity_rare")], ["legendary", tr("rarity_legendary")]].map(([k, v]) =>
              `<button class="filter-chip is-xs is-rarity-${k} ${state.rarityFilter === k ? "is-active" : ""}" type="button" data-rarity="${k}">${k !== "all" ? `<span class="rarity-dot is-${k}"></span>` : ""}${esc(v)}</button>`
            ).join("")}
            <button class="filter-chip is-xs ${state.agoraOnlyMissing ? "is-active" : ""}" id="btn-agora-missing" type="button">${esc(tr("only_missing"))}</button>
            <button class="filter-chip is-xs ${state.agoraOnlyWindow ? "is-active" : ""}" id="btn-agora-window" type="button">${esc(tr(p === "night" ? "only_night" : "only_day"))}</button>
          </div>
          <span class="period-badge">${p === "day" ? SVG_SUN : SVG_MOON} ${periodShiftCountdown()}</span>
        </div>
        <div class="area-seg" role="group" aria-label="Area filter">
          <button class="area-seg-btn ${state.agoraArea === "all" ? "is-active" : ""}" id="btn-area-all" type="button" data-area="all">${esc(tr("all_f"))} <span class="mono-num">${areaCounts.all}</span></button>
          <button class="area-seg-btn ${state.agoraArea === "main" ? "is-active" : ""}" id="btn-area-main" type="button" data-area="main">${esc(tr("area_islands"))} <span class="mono-num">${areaCounts.main}</span></button>
          <button class="area-seg-btn ${state.agoraArea === "islet" ? "is-active" : ""}" id="btn-area-islet" type="button" data-area="islet">${esc(tr("area_islets"))} <span class="mono-num">${areaCounts.islet}</span></button>
        </div>
        ${moodHtml}
        ${sectionsHtml}
      </div>`;
  }

  // --- TAB 2: OMNIFÓLIO (ZERO OCR scanner! Collapsible Albums + 3-Col Visual Tiles) ---
  function renderOmnifolio() {
    const caughtSet = new Set(state.data.caught_ids || []);
    const totalCreatures = state.creatures.length;
    const totalCaught = state.creatures.filter((c) => caughtSet.has(c.id)).length;
    const totalPct = totalCreatures ? Math.round((totalCaught / totalCreatures) * 100) : 0;

    let bodyHtml = "";
    const q = state.omniSearch.toLowerCase().trim();

    if (state.omniSub === "plants") {
      const singleCrops = state.crops.single_harvest || [];
      const multiCrops = state.crops.multi_harvest || [];
      const flowers = state.crops.flowers || [];
      const matchPlant = (p) => !q || `${p.pt || ""} ${p.en || ""} ${p.tip || ""}`.toLowerCase().includes(q);
      const cropCatch = new Set(state.data.caught_crop_ids || []);
      const flwCatch = new Set(state.data.caught_flower_ids || []);
      const keepMissing = (kind, p) => {
        if (!state.omniOnlyMissing) return true;
        const id = p.id || `${kind}_${p.en}`;
        return kind === "crop" ? !cropCatch.has(id) : !flwCatch.has(id);
      };

      const fSingle = singleCrops.filter((p) => matchPlant(p) && keepMissing("crop", p));
      const fMulti = multiCrops.filter((p) => matchPlant(p) && keepMissing("crop", p));
      const fFlowers = flowers.filter((p) => matchPlant(p) && keepMissing("flower", p));

      bodyHtml = `
        <div class="toolbar" style="justify-content:space-between">
          <span class="meta-muted">${esc(tr("crops_title"))} &amp; ${esc(tr("flowers_title"))}</span>
          <button class="btn-solid btn-xs" id="btn-open-guide" type="button">${SVG_BOOK} ${esc(tr("guide_btn"))}</button>
        </div>
        <div class="album-list">
          ${fSingle.length ? `
            <div class="album-card is-open">
              <div class="album-body" style="display:block;border-top:none">
                <div class="section-label" style="padding:2px 2px 8px"><span>${esc(currentLang() === "en" ? "Single harvest (1 day)" : "Colheita única (1 dia)")}</span><span class="mono-num">${fSingle.length}</span></div>
                <div class="tile-grid">${fSingle.map((p) => plantTileHtml("crop", p)).join("")}</div>
              </div>
            </div>` : ""}
          ${fMulti.length ? `
            <div class="album-card is-open">
              <div class="album-body" style="display:block;border-top:none">
                <div class="section-label" style="padding:2px 2px 8px"><span>${esc(currentLang() === "en" ? "Multi-harvest (up to 3×)" : "Multi-colheita (até 3×)")}</span><span class="mono-num">${fMulti.length}</span></div>
                <div class="tile-grid">${fMulti.map((p) => plantTileHtml("crop", p)).join("")}</div>
              </div>
            </div>` : ""}
          ${fFlowers.length ? `
            <div class="album-card is-open">
              <div class="album-body" style="display:block;border-top:none">
                <div class="section-label" style="padding:2px 2px 8px"><span>${esc(tr("flowers_title"))}</span><span class="mono-num">${fFlowers.length}</span></div>
                <div class="tile-grid">${fFlowers.map((p) => plantTileHtml("flower", p)).join("")}</div>
              </div>
            </div>` : ""}
          ${(!fSingle.length && !fMulti.length && !fFlowers.length) ? `<div class="empty-state">${esc(tr("empty_omni"))}</div>` : ""}
        </div>`;
    } else {
      // Group creatures by album_pt
      const catItems = state.creatures.filter((c) => c.category === state.omniSub);
      const albumMap = new Map();
      for (const c of catItems) {
        const album = getAlbumPt(c);
        if (!albumMap.has(album)) albumMap.set(album, []);
        albumMap.get(album).push(c);
      }

      const activeSeason = state.data.season || "winter";
      const albumKeys = Array.from(albumMap.keys()).sort((a, b) => {
        const ra = albumSortRank(a, activeSeason);
        const rb = albumSortRank(b, activeSeason);
        if (ra !== rb) return ra - rb;
        return a.localeCompare(b, "pt-BR");
      });
      // Auto-open the first album of this category the very first time
      if (albumKeys.length && !state.initializedAlbums.has(state.omniSub)) {
        state.openAlbums.add(`${state.omniSub}::${albumKeys[0]}`);
        state.initializedAlbums.add(state.omniSub);
      }

      const cardsHtml = albumKeys.map((albumName) => {
        const allInAlbum = albumMap.get(albumName);
        const caughtInAlbum = allInAlbum.filter((c) => caughtSet.has(c.id)).length;
        const totalInAlbum = allInAlbum.length;
        const pct = totalInAlbum ? Math.round((caughtInAlbum / totalInAlbum) * 100) : 0;

        const visible = allInAlbum
          .filter((c) => {
            if (state.omniOnlyMissing && caughtSet.has(c.id)) return false;
            if (state.omniRarity !== "all" && getRarity(c) !== state.omniRarity) return false;
            if (q && !`${c.name_pt || ""} ${c.name_en || ""} ${c.habitat || ""} ${albumName}`.toLowerCase().includes(q)) return false;
            return true;
          })
          .sort((a, b) => (a.album_order ?? 9999) - (b.album_order ?? 9999) || (a.game_id ?? 999999) - (b.game_id ?? 999999) || getStars(a) - getStars(b));

        if ((q || state.omniOnlyMissing || state.omniRarity !== "all") && !visible.length) return "";

        const key = `${state.omniSub}::${albumName}`;
        const isOpen = q ? true : state.openAlbums.has(key);

        return `
          <div class="album-card ${isOpen ? "is-open" : ""}" data-album-key="${esc(key)}">
            <button class="album-head" type="button" data-toggle-album="${esc(key)}" aria-expanded="${isOpen ? "true" : "false"}">
              <span class="album-chevron">${SVG_CHEVRON}</span>
              <div class="album-head-body">
                <div class="album-name">${esc(I18N.albumName(albumName, currentLang()))}</div>
                <div class="album-meta">
                  <div class="progress-track is-mini"><div class="progress-fill" style="width:${pct}%"></div></div>
                  <span class="album-ratio mono-num ${caughtInAlbum === totalInAlbum && totalInAlbum ? "is-complete" : ""}">${caughtInAlbum}/${totalInAlbum}</span>
                </div>
              </div>
            </button>
            <div class="album-body">
              <div class="tile-grid">
                ${visible.map(creatureTileHtml).join("")}
              </div>
            </div>
          </div>`;
      }).join("");

      bodyHtml = `<div class="album-list">${cardsHtml || `<div class="empty-state">${esc(tr("empty_omni"))}</div>`}</div>`;
    }

    const fishAll = state.creatures.filter((c) => c.category === "fish");
    const insAll = state.creatures.filter((c) => c.category === "insect");
    const shoAll = state.creatures.filter((c) => c.category === "shore");
    const fishGot = fishAll.filter((c) => caughtSet.has(c.id)).length;
    const insGot = insAll.filter((c) => caughtSet.has(c.id)).length;
    const shoGot = shoAll.filter((c) => caughtSet.has(c.id)).length;
    const omniSubs = [["fish", tr("cat_fish")], ["insect", tr("cat_insect")], ["shore", tr("cat_shore")], ["plants", tr("flowers_title")]];

    return `
      <div class="view-stage">
        <div class="omni-progress">
          <div class="omni-progress-top">
            <span class="omni-title">${esc(tr("omni_progress"))}</span>
            <span class="omni-count mono-num">${totalCaught} / ${totalCreatures}<span class="omni-pct">(${totalPct}%)</span></span>
          </div>
          <div class="progress-track"><div class="progress-fill" style="width:${totalPct}%"></div></div>
          <div class="omni-cat-stats mono-num">
            <span class="omni-cat-stat"><span class="cat-dot is-fish"></span>${esc(tr("cat_fish"))} <strong data-omni-stat="fish">${fishGot}/${fishAll.length}</strong></span>
            <span class="omni-cat-stat"><span class="cat-dot is-insect"></span>${esc(tr("cat_insect"))} <strong data-omni-stat="insect">${insGot}/${insAll.length}</strong></span>
            <span class="omni-cat-stat"><span class="cat-dot is-shore"></span>${esc(tr("cat_shore"))} <strong data-omni-stat="shore">${shoGot}/${shoAll.length}</strong></span>
          </div>
        </div>
        <div class="chip-bar" style="justify-content:center">
          ${omniSubs.map(([k, v]) => `<button class="filter-chip ${state.omniSub === k ? "is-active" : ""}" type="button" data-omni-sub="${k}">${esc(v)}</button>`).join("")}
        </div>
        <div class="toolbar">
          ${searchBarHtml("inp-omni-search", tr("search_omni"), state.omniSearch, "btn-clear-omni")}
          ${state.omniSub !== "plants" ? `
            <button class="filter-chip is-xs is-rarity-rare ${state.omniRarity === "rare" ? "is-active" : ""}" type="button" data-omni-rarity="rare"><span class="rarity-dot is-rare"></span>${esc(tr("rarity_rare"))}</button>
            <button class="filter-chip is-xs is-rarity-legendary ${state.omniRarity === "legendary" ? "is-active" : ""}" type="button" data-omni-rarity="legendary"><span class="rarity-dot is-legendary"></span>${esc(tr("rarity_legendary"))}</button>` : ""}
          <button class="filter-chip is-xs ${state.omniOnlyMissing ? "is-active" : ""}" id="btn-omni-missing" type="button">${esc(tr("only_missing"))}</button>
        </div>
        ${bodyHtml}
      </div>`;
  }

  // --- TAB 3: VIZINHOS (ONLY kept scan action: Detectar) ---
  function renderVizinhos() {
    const q = state.neighborSearch.toLowerCase().trim();
    const giftedSet = new Set(state.data.gifted_neighbors || []);
    const giftable = giftableNeighbors();
    const giftedCount = giftable.filter((n) => giftedSet.has(n.id)).length;
    const list = state.neighbors.filter((n) => {
      if (!q) return true;
      return `${n.name} ${n.role_pt || ""} ${(n.loved_gifts || []).join(" ")} ${(n.liked_gifts || []).join(" ")}`.toLowerCase().includes(q);
    });
    const friendshipList = list.filter((n) => !isNonGiftableNpc(n));
    const serviceList = list.filter((n) => isNonGiftableNpc(n));
    const showService = Boolean(state.showServiceNpcs || q);

    const rowHtml = (n) => {
      const isNpc = isNonGiftableNpc(n);
      const gifted = !isNpc && giftedSet.has(n.id);
      const lovedPreview = (n.loved_gifts || []).slice(0, 2).map((g) => I18N.giftLabel(g, currentLang())).join(" · ");
      return `
        <div class="item-row ${gifted ? "is-done" : ""} ${isNpc ? "is-service-npc" : ""}" data-open-kind="neighbor" data-open-id="${esc(n.id)}">
          <img class="avatar avatar-md" src="${imgSrc("neighbor", n.name, n.image_url, n.aliases)}" alt="${esc(n.name)}" loading="lazy" decoding="async" />
          <div class="item-body">
            <div class="item-title">${esc(n.name)}</div>
            <div class="item-sub">${isNpc ? esc(nbRole(n)) : `<span class="nb-heart" aria-hidden="true">${SVG_HEART}</span>${esc(lovedPreview)}`}</div>
          </div>
          ${isNpc
            ? `<span class="npc-badge">NPC</span>`
            : `<button class="check-btn ${gifted ? "is-checked" : ""}" type="button" data-stop data-gift-id="${esc(n.id)}" aria-label="${esc(tr("btn_delivered"))}">${gifted ? SVG_CHECK : ""}</button>`}
        </div>`;
    };

    const serviceSectionHtml = serviceList.length ? `
      <div class="npc-fold-wrap">
        <button class="npc-fold-btn ${showService ? "is-open" : ""}" id="btn-toggle-service-npcs" type="button" aria-expanded="${showService ? "true" : "false"}">
          <span>${esc(tr("service_npcs", { n: serviceList.length }))}</span>
          ${SVG_CHEVRON}
        </button>
        ${showService ? `<div class="card-section is-service-list">${serviceList.map(rowHtml).join("")}</div>` : ""}
      </div>` : "";

    const allGifted = giftable.length > 0 && giftedCount === giftable.length;
    return `
      <div class="view-stage">
        <div class="toolbar">
          ${searchBarHtml("inp-nb-search", tr("search_nb"), state.neighborSearch, "btn-clear-nb")}
          <button class="btn-solid btn-xs" id="btn-scan-nb" type="button" ${state.neighborScanBusy ? "disabled" : ""} title="${esc(tr("detect_title"))}">${SVG_SCAN} ${state.neighborScanBusy ? "..." : esc(tr("detect_btn"))}</button>
        </div>
        <div class="nb-summary-bar">
          <span>${esc(tr("gifted_today"))}</span>
          <strong class="mono-num" id="nb-gifted-count">${giftedCount} / ${giftable.length}</strong>
        </div>
        ${allGifted ? `<div class="celebrate-banner">${SVG_SPARK}<span>${esc(tr("nb_celebrate"))}</span></div>` : ""}
        <div class="card-section">${friendshipList.length ? friendshipList.map(rowHtml).join("") : `<div class="empty-state">${esc(tr("empty_nb"))}</div>`}</div>
        ${serviceSectionHtml}
      </div>`;
  }

  // --- TAB 4: DIÁRIAS (Global Reset 11:00 UTC + Timers) ---
  function renderDiarias() {
    const hidden = new Set(state.data.hidden_dailies || []);
    const builtIn = state.dailyMeta.filter((d) => !hidden.has(d.id));
    const custom = state.data.custom_dailies || [];
    const totalD = builtIn.length + custom.length;
    const doneD =
      builtIn.filter((d) => Boolean((state.data.dailies || {})[d.id])).length +
      custom.filter((c) => Boolean(c.done)).length;

    const nowSec = Date.now() / 1000;
    const timers = state.data.timers || [];

    const dailyRows = [
      ...builtIn.map((d) => {
        const done = Boolean((state.data.dailies || {})[d.id]);
        const lbl = currentLang() === "en" ? (d.label_en || d.label) : d.label;
        return `
          <div class="item-row is-static ${done ? "is-done" : ""}">
            <button class="check-btn ${done ? "is-checked" : ""}" type="button" data-daily-id="${esc(d.id)}" aria-label="${esc(lbl)}">${done ? SVG_CHECK : ""}</button>
            <div class="item-body"><div class="item-title">${esc(lbl)}</div></div>
            <button class="icon-btn" type="button" data-hide-daily="${esc(d.id)}" title="${esc(tr("remove_title"))}">${SVG_CLOSE_SM}</button>
          </div>`;
      }),
      ...custom.map((c) => `
        <div class="item-row is-static ${c.done ? "is-done" : ""}">
          <button class="check-btn ${c.done ? "is-checked" : ""}" type="button" data-custom-toggle="${esc(c.id)}" aria-label="${esc(c.title)}">${c.done ? SVG_CHECK : ""}</button>
          <div class="item-body"><div class="item-title">${esc(c.title)}</div></div>
          <button class="icon-btn" type="button" data-custom-del="${esc(c.id)}" title="${esc(tr("delete_title"))}">${SVG_CLOSE_SM}</button>
        </div>`)
    ].join("");

    const timerRows = timers.map((t) => {
      const rem = Math.max(0, Math.floor(Number(t.end_ts) - nowSec));
      const ready = rem === 0;
      const label = ready ? tr("timer_ready") : `${String(Math.floor(rem / 60)).padStart(2, "0")}:${String(rem % 60).padStart(2, "0")}`;
      return `
        <div class="item-row is-static">
          <span class="status-dot ${ready ? "is-alert" : ""}"></span>
          <div class="item-body"><div class="item-title">${esc(t.label)}</div></div>
          <span class="timer-actions">
            ${ready && t.duration_min ? `<button class="btn-repeat" type="button" data-timer-repeat="${esc(t.id)}">${esc(tr("repeat_btn"))}</button>` : ""}
            <span class="tag ${ready ? "is-terra" : ""} mono-num" data-timer-end="${t.end_ts}">${label}</span>
          </span>
          <button class="icon-btn" type="button" data-timer-del="${esc(t.id)}" title="${esc(tr("remove_title"))}">${SVG_CLOSE_SM}</button>
        </div>`;
    }).join("");

    const dailyPct = totalD ? Math.round((doneD / totalD) * 100) : 0;
    const allDone = totalD > 0 && doneD === totalD;
    return `
      <div class="view-stage">
        <div class="section-label">
          <span>${esc(tr("dailies_header", { time: localResetTimeStr() }))}</span>
          <span style="display:inline-flex;align-items:center;gap:6px">
            <button class="btn-outline btn-xs" id="btn-open-recipes" type="button">${SVG_BOOK} ${esc(tr("recipes_btn"))}</button>
            <span class="mono-num">${doneD}/${totalD}</span>
          </span>
        </div>
        <div class="daily-progress-wrap">
          <div class="progress-track is-mini"><div class="progress-fill" style="width:${dailyPct}%"></div></div>
        </div>
        ${allDone ? `<div class="celebrate-banner">${SVG_SPARK}<span>${esc(tr("dailies_celebrate"))}</span></div>` : ""}
        <div class="card-section">${dailyRows || `<div class="empty-state">${esc(tr("empty_dailies"))}</div>`}</div>
        <div class="toolbar" style="border-top:1px solid var(--line);margin-top:4px">
          <input class="input" id="inp-new-daily" style="flex:1" placeholder="${esc(tr("new_daily_ph"))}" />
          <button class="btn-solid btn-xs" id="btn-add-daily" type="button">${esc(tr("add_btn"))}</button>
        </div>
        <div class="section-label">
          <span>${esc(tr("timers_header"))}</span>
          <span class="mono-num">${timers.length}</span>
        </div>
        <div class="toolbar" style="border-top:1px solid var(--line)">
          <input class="input" id="inp-timer-label" style="flex:1" placeholder="${esc(tr("timer_ph"))}" value="${esc(state.timerLabelDraft)}" />
        </div>
        <div class="chip-bar" style="justify-content:center">
          ${[15, 30, 60, 120, 240].map((m) => `<button class="btn-outline btn-xs" type="button" data-add-timer="${m}">${m >= 60 ? `${m / 60}h` : `${m}m`}</button>`).join("")}
        </div>
        <div class="card-section" style="margin-top:8px">${timerRows || `<div class="empty-state">${esc(tr("empty_timers"))}</div>`}</div>
      </div>`;
  }

  let _themeSwitchTimer = null;
  function applyThemeSwitch(nextTheme) {
    const target = nextTheme === "dark" ? "dark" : "light";
    if (state.data.theme === target) return;
    document.body.classList.add("theme-switching");
    clearTimeout(_themeSwitchTimer);
    _themeSwitchTimer = setTimeout(() => {
      document.body.classList.remove("theme-switching");
    }, 260);
    state.data.theme = target;
    syncChrome();
    playChime("click");
    patchState({ theme: target }, false);
  }

  function applyStagger(container) {
    if (!container || _prefersReducedMotion()) return;
    const activeTag = (document.activeElement?.tagName || "").toLowerCase();
    if (activeTag === "input" || activeTag === "textarea") return;
    const nodes = container.querySelectorAll(
      state.activeTab === "omnifolio" ? ".album-card.is-open .tile" : ".item-row"
    );
    nodes.forEach((node, idx) => {
      if (idx > 8) return;
      node.style.setProperty("--stagger", String(idx));
      node.classList.add("stagger-in");
    });
  }

  function renderTab() {
    updateTabIndicator();
    const el = $("#content");
    if (state.activeTab === "agora") el.innerHTML = renderAgora();
    else if (state.activeTab === "omnifolio") el.innerHTML = renderOmnifolio();
    else if (state.activeTab === "vizinhos") el.innerHTML = renderVizinhos();
    else el.innerHTML = renderDiarias();
    if (["agora", "omnifolio", "vizinhos"].includes(state.activeTab)) applyStagger(el);
    bindTab();
  }

  function findItem(kind, id) {
    if (kind === "creature") return state.creatures.find((x) => x.id === id);
    if (kind === "neighbor") return state.neighbors.find((x) => x.id === id);
    if (kind === "crop") return [...(state.crops.single_harvest || []), ...(state.crops.multi_harvest || [])].find((x) => (x.id || `crop_${x.en}`) === id);
    if (kind === "flower") return (state.crops.flowers || []).find((x) => (x.id || `flw_${x.en}`) === id);
    return null;
  }

  function bindSearchInput(inputId, clearId, stateKey) {
    const inp = $(`#${inputId}`);
    if (inp) {
      inp.addEventListener("input", () => {
        state[stateKey] = inp.value;
        const pos = inp.selectionStart;
        renderTab();
        const next = $(`#${inputId}`);
        if (next) { next.focus(); next.setSelectionRange(pos, pos); }
      });
    }
    const clr = $(`#${clearId}`);
    if (clr) {
      clr.addEventListener("click", () => {
        state[stateKey] = "";
        renderTab();
        $(`#${inputId}`)?.focus();
      });
    }
  }

  function bindTab() {
    const c = $("#content");

    c.querySelectorAll("[data-stop]").forEach((el) => el.addEventListener("click", (e) => e.stopPropagation()));
    c.querySelectorAll("[data-open-id]").forEach((el) => {
      const openWithContext = () => {
        const kind = el.dataset.openKind;
        const id = el.dataset.openId;
        const it = findItem(kind, id);
        if (!it) return;
        const seen = new Set();
        const nav = [];
        c.querySelectorAll(`[data-open-kind="${kind}"][data-open-id]`).forEach((node) => {
          const nid = node.dataset.openId;
          if (!seen.has(nid)) { seen.add(nid); nav.push({ kind, id: nid }); }
        });
        openDetail(kind, it, nav);
      };
      el.addEventListener("click", openWithContext);
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openWithContext();
        }
      });
    });

    c.querySelectorAll("[data-catch-id]").forEach((el) => {
      el.addEventListener("click", () => toggleCaught(el.dataset.catchKind, el.dataset.catchId, el));
    });
    c.querySelectorAll("[data-gift-id]").forEach((el) => {
      el.addEventListener("click", () => toggleGift(el.dataset.giftId, el));
    });

    // Agora filters
    c.querySelectorAll("[data-cat]").forEach((el) => {
      el.addEventListener("click", () => { state.catFilter = el.dataset.cat; renderTab(); });
    });
    c.querySelectorAll("[data-rarity]").forEach((el) => {
      el.addEventListener("click", () => { state.rarityFilter = el.dataset.rarity; renderTab(); });
    });
    c.querySelectorAll("[data-unpin-id]").forEach((el) => {
      el.addEventListener("click", () => togglePinned(el.dataset.unpinId));
    });
    const btnAgoraMiss = $("#btn-agora-missing");
    if (btnAgoraMiss) btnAgoraMiss.addEventListener("click", () => { state.agoraOnlyMissing = !state.agoraOnlyMissing; renderTab(); });
    const btnAgoraWin = $("#btn-agora-window");
    if (btnAgoraWin) btnAgoraWin.addEventListener("click", () => { state.agoraOnlyWindow = !state.agoraOnlyWindow; renderTab(); });
    c.querySelectorAll("[data-area]").forEach((el) => {
      el.addEventListener("click", () => { state.agoraArea = el.dataset.area; playChime("click"); renderTab(); });
    });
    const btnAgoraSort = $("#btn-agora-sort");
    if (btnAgoraSort) btnAgoraSort.addEventListener("click", () => {
      const order = ["price", "rarity", "name"];
      state.agoraSort = order[(order.indexOf(state.agoraSort) + 1) % order.length];
      playChime("click");
      renderTab();
    });
    bindSearchInput("inp-search", "btn-clear-search", "search");

    const hideD = $("#btn-hide-dough");
    if (hideD) hideD.addEventListener("click", () => patchState({ show_dough_goal: false }));

    // Omnifólio filters & collapsible albums
    c.querySelectorAll("[data-omni-sub]").forEach((el) => {
      el.addEventListener("click", () => { state.omniSub = el.dataset.omniSub; renderTab(); });
    });
    bindSearchInput("inp-omni-search", "btn-clear-omni", "omniSearch");
    c.querySelectorAll("[data-omni-rarity]").forEach((el) => {
      el.addEventListener("click", () => {
        const r = el.dataset.omniRarity;
        state.omniRarity = state.omniRarity === r ? "all" : r;
        renderTab();
      });
    });
    const btnMiss = $("#btn-omni-missing");
    if (btnMiss) btnMiss.addEventListener("click", () => { state.omniOnlyMissing = !state.omniOnlyMissing; renderTab(); });

    c.querySelectorAll("[data-toggle-album]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.toggleAlbum;
        const card = btn.closest(".album-card");
        const willOpen = !card.classList.contains("is-open");
        if (willOpen) state.openAlbums.add(key); else state.openAlbums.delete(key);
        card.classList.toggle("is-open", willOpen);
        btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
      });
    });

    const btnGuide = $("#btn-open-guide");
    if (btnGuide) btnGuide.addEventListener("click", openDreamcrownModal);

    // Vizinhos
    bindSearchInput("inp-nb-search", "btn-clear-nb", "neighborSearch");
    const btnToggleService = $("#btn-toggle-service-npcs");
    if (btnToggleService) btnToggleService.addEventListener("click", () => {
      state.showServiceNpcs = !state.showServiceNpcs;
      renderTab();
    });
    const btnScanNb = $("#btn-scan-nb");
    if (btnScanNb) btnScanNb.addEventListener("click", async () => {
      state.neighborScanBusy = true;
      renderTab();
      try {
        const res = await api("/api/scan-neighbor", { method: "POST", body: {} });
        if (res.found && res.neighbor) showNeighborPopup(res.neighbor, "manual");
        else toast("Nenhum vizinho identificado na tela");
      } catch (e) {
        toast(e.message || "Erro ao detectar vizinho");
      } finally {
        state.neighborScanBusy = false;
        renderTab();
      }
    });

    const checkDailiesCelebration = () => {
      const hidden = new Set(state.data.hidden_dailies || []);
      const builtIn = state.dailyMeta.filter((d) => !hidden.has(d.id));
      const custom = state.data.custom_dailies || [];
      const totalD = builtIn.length + custom.length;
      const doneD =
        builtIn.filter((d) => Boolean((state.data.dailies || {})[d.id])).length +
        custom.filter((x) => Boolean(x.done)).length;
      if (totalD > 0 && doneD === totalD) {
        spawnBurst("festive");
        playChime("celebrate");
        toast(tr("dailies_celebrate"));
      }
    };
    const btnRecipes = $("#btn-open-recipes");
    if (btnRecipes) btnRecipes.addEventListener("click", () => openRecipesModal());

    // Diárias & timers
    c.querySelectorAll("[data-daily-id]").forEach((b) => b.addEventListener("click", async () => {
      const nextVal = !((state.data.dailies || {})[b.dataset.dailyId]);
      triggerPop(b);
      await patchState({ dailies: { [b.dataset.dailyId]: nextVal } });
      if (nextVal) checkDailiesCelebration();
    }));
    c.querySelectorAll("[data-hide-daily]").forEach((b) => b.addEventListener("click", () => {
      const next = new Set(state.data.hidden_dailies || []);
      next.add(b.dataset.hideDaily);
      patchState({ hidden_dailies: Array.from(next) });
    }));
    const addDailyAction = () => {
      const title = ($("#inp-new-daily")?.value || "").trim();
      if (!title) return;
      patchState({ custom_dailies: [...(state.data.custom_dailies || []), { id: `cd_${Date.now()}`, title, done: false }] });
    };
    const btnAddD = $("#btn-add-daily");
    if (btnAddD) btnAddD.addEventListener("click", addDailyAction);
    const inpNewD = $("#inp-new-daily");
    if (inpNewD) inpNewD.addEventListener("keydown", (e) => { if (e.key === "Enter") addDailyAction(); });

    c.querySelectorAll("[data-custom-toggle]").forEach((b) => b.addEventListener("click", async () => {
      const cur = (state.data.custom_dailies || []).find((x) => x.id === b.dataset.customToggle);
      const nextVal = !cur?.done;
      triggerPop(b);
      await patchState({ custom_dailies: (state.data.custom_dailies || []).map((x) => x.id === b.dataset.customToggle ? { ...x, done: !x.done } : x) });
      if (nextVal) checkDailiesCelebration();
    }));
    c.querySelectorAll("[data-custom-del]").forEach((b) => b.addEventListener("click", () => {
      patchState({ custom_dailies: (state.data.custom_dailies || []).filter((x) => x.id !== b.dataset.customDel) });
    }));
    const inpTimerLabel = $("#inp-timer-label");
    if (inpTimerLabel) inpTimerLabel.addEventListener("input", () => { state.timerLabelDraft = inpTimerLabel.value; });
    c.querySelectorAll("[data-add-timer]").forEach((b) => b.addEventListener("click", () => {
      const m = Number(b.dataset.addTimer);
      const customLbl = (state.timerLabelDraft || "").trim();
      const label = customLbl || `Colheita (${m >= 60 ? `${m / 60}h` : `${m}m`})`;
      state.timerLabelDraft = "";
      triggerPop(b);
      playChime("click");
      patchState({ timers: [...(state.data.timers || []), { id: `t_${Date.now()}`, label, end_ts: Math.floor(Date.now() / 1000) + m * 60, duration_min: m }] });
    }));
    c.querySelectorAll("[data-timer-repeat]").forEach((b) => b.addEventListener("click", () => {
      const tid = b.dataset.timerRepeat;
      state.alertedTimers.delete(tid);
      playChime("click");
      const list = (state.data.timers || []).map((t) =>
        t.id === tid ? { ...t, end_ts: Math.floor(Date.now() / 1000) + Number(t.duration_min || 30) * 60 } : t
      );
      patchState({ timers: list });
    }));
    c.querySelectorAll("[data-timer-del]").forEach((b) => b.addEventListener("click", () => {
      state.alertedTimers.delete(b.dataset.timerDel);
      patchState({ timers: (state.data.timers || []).filter((t) => t.id !== b.dataset.timerDel) });
    }));
  }

  function openDreamcrownModal() {
    const lang = currentLang();
    const titleEl = $("#guide-modal-title");
    if (titleEl) titleEl.textContent = tr("guide_title");
    const body = $("#guide-modal-body");
    const colors = state.crops.flower_colors || [];
    const steps = lang === "en" ? (state.crops.dreamcrown_steps_en || state.crops.dreamcrown_steps || []) : (state.crops.dreamcrown_steps || []);
    const tiers = state.crops.price_tiers || [];

    body.innerHTML = `
      <div style="display:flex;gap:12px;align-items:center">
        <div class="dc-grid" aria-label="2x3 Diagram">
          <div class="dc-cell is-plump">P</div><div class="dc-cell">N</div><div class="dc-cell">N</div>
          <div class="dc-cell is-strange">S</div><div class="dc-cell">N</div><div class="dc-cell">N</div>
        </div>
        <div class="meta-muted" style="line-height:1.45">
          <strong>P</strong> = Plump · <strong>S</strong> = Strange<br/>
          <strong>N</strong> = ${lang === "en" ? "New seed" : "Nova semente"}<br/>
          Radiant Top: <strong style="color:var(--r-legend)">540 Dough</strong>
        </div>
      </div>
      ${colors.length ? `
        <div class="setting-group">
          <div class="group-title">${esc(tr("flower_colors"))}</div>
          <div class="gift-list">${colors.map((x) => `<span class="tag"><span class="swatch-dot" style="background:${esc(x.hex)}"></span>${esc(lang === "en" ? (x.name || x.pt) : x.pt)}</span>`).join("")}</div>
        </div>` : ""}
      ${tiers.length ? `
        <div class="setting-group">
          <div class="group-title">${esc(tr("price_tiers"))}</div>
          <div class="card-section" style="margin:0">
            ${tiers.map((t) => `<div class="item-row is-static"><div class="item-title" style="flex:1">${esc(t.tier)}</div><span class="meta-muted mono-num">${t.single} / <strong style="color:var(--r-legend)">${t.multi}</strong></span></div>`).join("")}
          </div>
        </div>` : ""}
      ${steps.length ? `
        <div class="setting-group">
          <div class="group-title">${esc(tr("dreamcrown_steps"))}</div>
          <div class="tip-box">${steps.map((s) => `<div style="margin-bottom:4px">• ${esc(s)}</div>`).join("")}</div>
        </div>` : ""}`;
    $("#guide-modal").hidden = false;
  }

  function openRecipesModal(highlightId = null) {
    const lang = currentLang();
    const titleEl = $("#guide-modal-title");
    if (titleEl) titleEl.textContent = tr("recipes_title");
    const body = $("#guide-modal-body");
    const recipes = state.recipes?.cooking_recipes || [];
    const tips = state.recipes?.economy_tips || [];
    const renderBody = (focusId = null) => {
      const q = (state.recipeSearch || "").toLowerCase().trim();
      const filtered = recipes.filter((r) => {
        if (!q) return true;
        return `${r.name_pt || ""} ${r.name_en || ""} ${r.cookware || ""} ${r.cookware_en || ""} ${(r.ingredients || []).join(" ")} ${(r.ingredients_en || []).join(" ")}`.toLowerCase().includes(q);
      });
      body.innerHTML = `
        <div class="search-wrap">
          <span class="search-icon">${SVG_SEARCH}</span>
          <input class="input" id="inp-recipe-search" placeholder="${esc(lang === "en" ? "Search recipe or ingredient..." : "Buscar receita ou ingrediente...")}" value="${esc(state.recipeSearch)}" />
          ${state.recipeSearch ? `<button class="search-clear" id="btn-clear-recipe" type="button" title="Clear">${SVG_CLOSE_SM}</button>` : ""}
        </div>
        <div class="recipe-list">
          ${filtered.map((r) => {
            const title = lang === "en" ? (r.name_en || r.name_pt) : (r.name_pt || r.name_en);
            const cook = lang === "en" ? (r.cookware_en || r.cookware || "") : (r.cookware || "");
            const lvl = lang === "en" ? (r.level_en || r.level || "") : (r.level || "");
            const ings = lang === "en" ? (r.ingredients_en || r.ingredients || []) : (r.ingredients || []);
            const eff = lang === "en" ? (r.effect_en || r.effect_pt || "") : (r.effect_pt || "");
            const tip = lang === "en" ? (r.tip_en || r.tip_pt || "") : (r.tip_pt || "");
            return `
            <div class="recipe-card ${focusId === r.id ? "is-highlight" : ""}" data-recipe-id="${esc(r.id)}">
              <div class="recipe-head">
                <img class="recipe-img" src="${imgSrc("gift", r.name_en || r.name_pt)}" alt="" loading="lazy" decoding="async" />
                <div class="recipe-title-wrap">
                  <div class="recipe-title">${esc(title)}</div>
                  <div class="recipe-meta">${esc(cook)} · ${esc(lvl)}</div>
                </div>
              </div>
              <div class="recipe-ing-row">
                ${ings.map((ing) => `<span class="tag">${esc(ing)}</span>`).join("")}
              </div>
              ${eff ? `<div class="recipe-eff">${esc(eff)}</div>` : ""}
              ${tip ? `<div class="recipe-tip">${esc(tip)}</div>` : ""}
            </div>`;
          }).join("") || `<div class="empty-state">${esc(lang === "en" ? "No recipes found." : "Nenhuma receita encontrada.")}</div>`}
        </div>
        <div class="setting-group">
          <div class="group-title">${esc(tr("wood_calc_label"))}</div>
          <div class="wood-calc-row">
            <label class="meta-muted" for="inp-wood-qty">${esc(tr("wood_unit"))}</label>
            <input class="input" id="inp-wood-qty" type="number" min="0" max="99999" value="1122" />
            <div class="wood-calc-out" id="wood-calc-out"></div>
          </div>
        </div>
        ${tips.length ? `
          <div class="setting-group">
            <div class="group-title">${esc(tr("tips_section"))}</div>
            <div class="tip-box">
              ${tips.map((tp) => `<div style="margin-bottom:5px"><strong>${esc(lang === "en" ? (tp.title_en || tp.title_pt) : tp.title_pt)}:</strong> ${esc(lang === "en" ? (tp.summary_en || tp.summary_pt) : tp.summary_pt)}</div>`).join("")}
            </div>
          </div>` : ""}`;

      const updateWoodCalc = () => {
        const qty = Math.max(0, Number($("#inp-wood-qty")?.value || 0));
        const rawDough = qty * 2;
        const craftedDough = Math.floor(qty / 4) * 35;
        const out = $("#wood-calc-out");
        if (out) out.innerHTML = `${lang === "en" ? "Raw" : "Crua"}: <span class="mono-num">${fmt(rawDough)}</span><br/>${lang === "en" ? "Craft est." : "Móvel est."}: <strong class="mono-num">${fmt(craftedDough)}</strong>`;
      };
      updateWoodCalc();
      $("#inp-wood-qty")?.addEventListener("input", updateWoodCalc);

      const inp = $("#inp-recipe-search");
      if (inp) {
        inp.addEventListener("input", () => {
          state.recipeSearch = inp.value;
          const pos = inp.selectionStart;
          renderBody(null);
          const next = $("#inp-recipe-search");
          if (next) { next.focus(); next.setSelectionRange(pos, pos); }
        });
      }
      $("#btn-clear-recipe")?.addEventListener("click", () => {
        state.recipeSearch = "";
        renderBody(null);
        $("#inp-recipe-search")?.focus();
      });
    };
    if (highlightId) state.recipeSearch = "";
    renderBody(highlightId);
    $("#guide-modal").hidden = false;
    if (highlightId) {
      requestAnimationFrame(() => {
        body.querySelector(`[data-recipe-id="${CSS.escape(highlightId)}"]`)?.scrollIntoView({ block: "center", behavior: "smooth" });
      });
    }
  }

  // --- LIVE EVENTS FROM BACKEND ---
  window.__onHubEvent = (evt) => {
    if (!evt || evt.seq <= state.lastEventSeq) return;
    state.lastEventSeq = evt.seq;
    if (evt.type === "pill_mode_changed" && evt.payload) {
      state.data.pill_mode = Boolean(evt.payload.pill_mode);
      if (!state.data.pill_mode && evt.payload.neighbor_card === false) state.activeNeighbor = null;
      syncChrome();
    } else if (evt.type === "neighbor_detected" && evt.payload?.found && evt.payload?.neighbor) {
      showNeighborPopup(evt.payload.neighbor, evt.payload.source || "auto_watcher");
    } else if (evt.type === "neighbor_cleared") {
      if (state.activeNeighbor && state.activeNeighborSource === "Auto") {
        state.activeNeighbor = null;
        syncChrome();
      }
    } else if (evt.type === "visibility") {
      const isHidden = Boolean(evt.payload?.hidden);
      document.body.classList.toggle("is-hidden", isHidden);
      if (!isHidden) syncClockTick(true);
    }
  };

  function switchTab(tabId) {
    if (!TAB_ORDER.includes(tabId)) return;
    closeDetail();
    state.activeTab = tabId;
    renderTab();
  }

  function focusActiveSearch() {
    if (state.activeTab === "agora") $("#inp-search")?.focus();
    else if (state.activeTab === "omnifolio") $("#inp-omni-search")?.focus();
    else if (state.activeTab === "vizinhos") $("#inp-nb-search")?.focus();
    else $("#inp-new-daily")?.focus();
  }

  function bindGlobal() {
    // Hydrate crisp inline SVG chrome icons
    $("#btn-collapse").innerHTML = SVG_COLLAPSE;
    const btnThemeInit = $("#btn-theme-quick");
    if (btnThemeInit) btnThemeInit.innerHTML = state.data.theme === "dark" ? SVG_SUN : SVG_MOON;
    $("#btn-settings").innerHTML = SVG_GEAR;
    $("#btn-close").innerHTML = SVG_CLOSE;
    $("#btn-nb-close").innerHTML = SVG_CLOSE_SM;
    $("#btn-pn-close").innerHTML = SVG_CLOSE_SM;
    $("#btn-guide-close").innerHTML = SVG_CLOSE;
    $("#btn-settings-close").innerHTML = SVG_CLOSE;

    document.querySelectorAll(".tab").forEach((b) => {
      b.addEventListener("click", () => switchTab(b.dataset.tab));
    });

    $("#btn-auto-watch").addEventListener("click", () => patchState({ auto_neighbor_watch: !state.data.auto_neighbor_watch }, false));
    $("#btn-collapse").addEventListener("click", () => api("/api/toggle-pill", { method: "POST", body: { pill_mode: true } }).then(() => { state.data.pill_mode = true; syncChrome(); }));
    $("#btn-pill-expand").addEventListener("click", () => api("/api/toggle-pill", { method: "POST", body: { pill_mode: false } }).then(() => { state.data.pill_mode = false; syncChrome(); }));
    $("#btn-close").addEventListener("click", () => api("/api/window-action", { method: "POST", body: { action: "close" } }));

    const pill = $("#ghost-pill");
    pill.addEventListener("mouseenter", () => { if (state.data.pill_mode) api("/api/pill-hover", { method: "POST", body: { hovering: true } }).catch(() => {}); });
    pill.addEventListener("mouseleave", () => { if (state.data.pill_mode && !state.activeNeighbor) api("/api/pill-hover", { method: "POST", body: { hovering: false } }).catch(() => {}); });

    let opT = null;
    $("#opacity-slider").addEventListener("input", (e) => {
      const val = Number(e.target.value);
      state.data.opacity = val;
      clearTimeout(opT);
      opT = setTimeout(() => api("/api/state", { method: "POST", body: { opacity: val } }).catch(() => {}), 35);
    });

    $("#btn-nb-close").addEventListener("click", dismissNeighbor);
    $("#btn-pn-close").addEventListener("click", dismissNeighbor);
    $("#btn-nb-gift").addEventListener("click", () => state.activeNeighbor && toggleGift(state.activeNeighbor.id));
    $("#btn-pn-gift").addEventListener("click", () => state.activeNeighbor && toggleGift(state.activeNeighbor.id));

    // Global click delegation for clickable recipe gift chips
    document.addEventListener("click", (e) => {
      const btn = e.target?.closest?.("[data-open-recipe]");
      if (!btn) return;
      e.stopPropagation();
      const rid = btn.dataset.openRecipe;
      if (state.data.pill_mode) {
        api("/api/toggle-pill", { method: "POST", body: { pill_mode: false } }).then(() => {
          state.data.pill_mode = false;
          syncChrome();
          openRecipesModal(rid);
        }).catch(() => openRecipesModal(rid));
      } else {
        openRecipesModal(rid);
      }
    });

    // Settings & Modal
    $("#btn-settings").addEventListener("click", () => {
      $("#settings-backdrop").hidden = false;
      $("#cache-stats-line").textContent = tr("cache_stats", { n: state.imgCache.cached_files, mb: state.imgCache.cached_mb });
    });
    $("#btn-settings-close").addEventListener("click", () => { $("#settings-backdrop").hidden = true; });
    $("#settings-backdrop").addEventListener("click", (e) => { if (e.target.id === "settings-backdrop") $("#settings-backdrop").hidden = true; });
    $("#btn-guide-close").addEventListener("click", () => { $("#guide-modal").hidden = true; });
    $("#guide-modal").addEventListener("click", (e) => { if (e.target.id === "guide-modal") $("#guide-modal").hidden = true; });

    const btnThemeQuick = $("#btn-theme-quick");
    if (btnThemeQuick) {
      btnThemeQuick.addEventListener("click", () => {
        applyThemeSwitch(state.data.theme === "dark" ? "light" : "dark");
      });
    }

    const optLang = $("#opt-language");
    if (optLang) optLang.addEventListener("change", (e) => {
      patchState({ language: e.target.value }, true);
    });
    const optDark = $("#opt-dark-theme");
    if (optDark) optDark.addEventListener("change", (e) => applyThemeSwitch(e.target.checked ? "dark" : "light"));
    const optSound = $("#opt-sound");
    if (optSound) optSound.addEventListener("change", (e) => {
      patchState({ sound_enabled: e.target.checked }, false).then(() => { if (e.target.checked) playChime("click"); });
    });
    const optSeasonal = $("#opt-seasonal-fx");
    if (optSeasonal) optSeasonal.addEventListener("change", (e) => {
      patchState({ seasonal_fx: e.target.checked }, false);
    });
    $("#opt-alt-tab").addEventListener("change", (e) => patchState({ auto_hide_on_alt_tab: e.target.checked }, false));
    $("#opt-pin").addEventListener("change", (e) => patchState({ always_on_top: e.target.checked }, false));
    $("#opt-auto-watch").addEventListener("change", (e) => patchState({ auto_neighbor_watch: e.target.checked }, false));
    $("#opt-show-dough").addEventListener("change", (e) => patchState({ show_dough_goal: e.target.checked }));
    $("#opt-season").addEventListener("change", (e) => patchState({ season: e.target.value }));
    $("#btn-restore-dailies").addEventListener("click", () => { patchState({ hidden_dailies: [] }); toast(tr("toast_dailies_restored")); });
    $("#btn-replay-tour")?.addEventListener("click", () => {
      $("#settings-backdrop").hidden = true;
      openTour(0);
    });
    $("#btn-clear-img-cache").addEventListener("click", async () => {
      try {
        const r = await api("/api/cache/clear-images", { method: "POST", body: {} });
        state.imgCache = r.stats || state.imgCache;
        $("#cache-stats-line").textContent = tr("cache_stats", { n: state.imgCache.cached_files, mb: state.imgCache.cached_mb });
        toast(tr("toast_cache_cleared", { n: r.removed || 0 }));
      } catch (e) { toast(e.message || tr("toast_save_err")); }
    });

    $("#btn-update-save").addEventListener("click", async () => {
      const url = $("#opt-manifest-url").value.trim();
      await patchState({ remote_manifest_url: url }, false);
      if (!url) { $("#update-status").textContent = `v${state.appVersion}`; return; }
      $("#update-status").textContent = "Verificando...";
      try {
        const res = await api(`/api/update/check?url=${encodeURIComponent(url)}`);
        state.updateInfo = res;
        const has = res.has_data_update || res.has_app_update;
        $("#update-status").textContent = has ? `Nova: ${res.remote_app_version} / ${res.remote_data_version}` : `Atualizado (v${res.remote_app_version})`;
        $("#btn-update-apply").hidden = !has;
      } catch (e) { $("#update-status").textContent = e.message; }
    });
    $("#btn-update-apply").addEventListener("click", async () => {
      try {
        const res = await api("/api/update/apply", { method: "POST", body: { url: $("#opt-manifest-url").value.trim(), include_app: Boolean(state.updateInfo?.has_app_update) } });
        toast(res.ok ? `Atualizado (${(res.updated_files || []).length})` : (res.error || "Erro"));
      } catch (e) { toast(e.message || "Erro ao atualizar"); }
    });

    $("#btn-export-json").addEventListener("click", () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(state.data, null, 2)], { type: "application/json" }));
      a.download = "petit_planet_backup.json";
      a.click();
    });
    $("#input-import-json").addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (!f) return;
      const r = new FileReader();
      r.onload = async () => {
        try { await patchState(JSON.parse(String(r.result || "{}"))); toast("Backup importado"); }
        catch { toast("JSON inválido"); }
      };
      r.readAsText(f);
    });

    // Fluid Keyboard Shortcuts (ignored when typing, except Esc & Ctrl+K)
    document.addEventListener("keydown", (e) => {
      if (state.data.pill_mode) return;
      const tag = (e.target?.tagName || "").toLowerCase();
      const isTyping = tag === "input" || tag === "select" || tag === "textarea" || e.target?.isContentEditable;

      if (e.key === "Escape") {
        if (!$("#tour-modal").hidden) { finishTour(); return; }
        if (!$("#guide-modal").hidden) { $("#guide-modal").hidden = true; return; }
        if (!$("#settings-backdrop").hidden) { $("#settings-backdrop").hidden = true; return; }
        if (state.detail) { closeDetail(); return; }
        if (isTyping) { e.target.blur(); }
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (state.detail) closeDetail();
        focusActiveSearch();
        return;
      }

      if (isTyping || e.ctrlKey || e.metaKey || e.altKey) return;

      if (state.detail) {
        if (e.key === "ArrowLeft") { e.preventDefault(); stepDetail(-1); return; }
        if (e.key === "ArrowRight") { e.preventDefault(); stepDetail(1); return; }
        if (e.key.toLowerCase() === "p" && state.detail.kind === "creature") {
          e.preventDefault();
          togglePinned(state.detail.item.id);
          return;
        }
        if (e.key === " ") {
          e.preventDefault();
          $("#det-toggle")?.click();
          return;
        }
      }

      if (["1", "2", "3", "4"].includes(e.key)) {
        e.preventDefault();
        switchTab(TAB_ORDER[Number(e.key) - 1]);
      }
    });

    document.addEventListener("visibilitychange", () => {
      const isHidden = Boolean(document.hidden);
      document.body.classList.toggle("is-hidden", isHidden);
      if (!isHidden) syncClockTick(true);
    });

    // Live clock + timer ticker (zero DOM churn when idle/unchanged)
    setInterval(() => syncClockTick(false), 1000);

    // Fallback event polling (skipped while hidden)
    setInterval(async () => {
      if (document.hidden || document.body.classList.contains("is-hidden")) return;
      try {
        const res = await api(`/api/events?since=${state.lastEventSeq}`);
        for (const ev of (res.events || [])) window.__onHubEvent(ev);
      } catch {}
    }, 8000);
  }

  // --- 3-STEP GUIDED ONBOARDING TOUR (v1.0.0) ---
  function openTour(step = 0) {
    state.tourStep = Math.max(0, Math.min(2, step));
    const modal = $("#tour-modal");
    if (!modal) return;
    renderTour();
    modal.hidden = false;
  }

  async function finishTour() {
    const modal = $("#tour-modal");
    if (modal) modal.hidden = true;
    state.data.onboarding_done = true;
    await patchState({ onboarding_done: true }, false);
    playChime("click");
  }

  function renderTour() {
    const card = $("#tour-card");
    if (!card) return;
    const step = state.tourStep;
    const lang = currentLang();
    const curPref = state.data.language || "auto";
    const curSeason = state.data.season || "winter";
    const dots = [0, 1, 2].map((i) => `<span class="tour-dot ${i === step ? "is-active" : ""}"></span>`).join("");

    let body = "";
    if (step === 0) {
      body = `
        <div class="tour-hero">
          <img src="/icon.png" alt="Petit Planet Hub" class="tour-logo" />
          <div class="tour-title">${esc(tr("tour_s1_title"))}</div>
          <div class="tour-sub">${esc(tr("tour_s1_sub"))}</div>
        </div>
        <div>
          <div class="tour-label">${esc(tr("tour_s1_lang"))}</div>
          <div class="tour-choice-row">
            <button type="button" class="tour-pill ${curPref === "pt-BR" || (curPref === "auto" && lang === "pt-BR") ? "is-active" : ""}" data-tour-lang="pt-BR">Português (BR)</button>
            <button type="button" class="tour-pill ${curPref === "en" || (curPref === "auto" && lang === "en") ? "is-active" : ""}" data-tour-lang="en">English</button>
          </div>
        </div>
        <div>
          <div class="tour-label">${esc(tr("tour_s1_season"))}</div>
          <div class="tour-choice-row is-seasons">
            ${["spring", "summer", "autumn", "winter"].map((s) => `<button type="button" class="tour-pill ${curSeason === s ? "is-active" : ""}" data-tour-season="${s}">${esc(seasonLabelOf(s))}</button>`).join("")}
          </div>
        </div>`;
    } else if (step === 1) {
      body = `
        <div class="tour-hero">
          <div class="tour-title">${esc(tr("tour_s2_title"))}</div>
          <div class="tour-sub">${esc(tr("tour_s2_sub"))}</div>
        </div>
        <div class="tour-feature-list">
          <div class="tour-feature"><span class="tour-feature-dot is-blue"></span><span>${esc(tr("tour_f_agora"))}</span></div>
          <div class="tour-feature"><span class="tour-feature-dot is-rare"></span><span>${esc(tr("tour_f_omni"))}</span></div>
          <div class="tour-feature"><span class="tour-feature-dot is-gold"></span><span>${esc(tr("tour_f_nb"))}</span></div>
          <div class="tour-feature"><span class="tour-feature-dot"></span><span>${esc(tr("tour_f_daily", { time: localResetTimeStr() }))}</span></div>
        </div>`;
    } else {
      body = `
        <div class="tour-hero">
          <div class="tour-title">${esc(tr("tour_s3_title"))}</div>
          <div class="tour-sub">${esc(tr("tour_s3_sub"))}</div>
        </div>
        <div class="tour-kbd-list">
          <div class="tour-kbd-row"><kbd>Ctrl+T</kbd><span>${esc(tr("tour_s3_pill_desc"))}</span></div>
          <div class="tour-kbd-row"><kbd>Ctrl+Shift+V</kbd><span>${esc(tr("tour_s3_nb_desc"))}</span></div>
        </div>
        <div class="tour-note">${esc(tr("tour_s3_alttab"))}</div>
        <div class="tour-note">${esc(tr("tour_s3_fx"))}</div>`;
    }

    card.innerHTML = `
      <div class="tour-top">
        <span class="meta-muted">${esc(tr("tour_step_label", { cur: step + 1 }))}</span>
        <div class="tour-dots">${dots}</div>
      </div>
      ${body}
      <div class="tour-foot">
        <button id="btn-tour-skip" class="icon-btn" style="width:auto;padding:0 6px;font-size:11.5px" type="button">${esc(tr("tour_skip"))}</button>
        <div class="tour-foot-right">
          ${step > 0 ? `<button id="btn-tour-prev" class="btn-outline btn-xs" type="button">${esc(tr("tour_prev"))}</button>` : ""}
          <button id="btn-tour-next" class="btn-solid btn-xs" type="button">${esc(tr(step === 2 ? "tour_finish" : "tour_next"))}</button>
        </div>
      </div>`;

    card.querySelectorAll("[data-tour-lang]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const nextLang = btn.dataset.tourLang;
        state.data.language = nextLang;
        applyStaticI18n();
        renderTour();
        renderTab();
        syncChrome();
        await patchState({ language: nextLang }, false);
      });
    });
    card.querySelectorAll("[data-tour-season]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const nextSeason = btn.dataset.tourSeason;
        state.data.season = nextSeason;
        syncChrome();
        renderTour();
        renderTab();
        await patchState({ season: nextSeason }, false);
      });
    });
    $("#btn-tour-skip")?.addEventListener("click", finishTour);
    $("#btn-tour-prev")?.addEventListener("click", () => { state.tourStep = Math.max(0, state.tourStep - 1); renderTour(); });
    $("#btn-tour-next")?.addEventListener("click", () => {
      if (state.tourStep < 2) { state.tourStep += 1; renderTour(); playChime("click"); }
      else finishTour();
    });
  }

  async function init() {
    bindGlobal();
    try {
      const boot = await api("/api/bootstrap");
      state.data = { ...state.data, ...(boot.state || {}) };
      if (state.data.auto_hide_on_alt_tab === undefined) state.data.auto_hide_on_alt_tab = true;
      if (state.data.show_dough_goal === undefined) state.data.show_dough_goal = false;
      if (state.data.seasonal_fx === undefined) state.data.seasonal_fx = true;
      state.appVersion = boot.app_version || "1.0.0";
      state.systemLanguage = boot.system_language || navigator.language || "en";
      state.resetUtcHour = Number.isFinite(Number(boot.reset_utc_hour)) ? Number(boot.reset_utc_hour) : 11;
      state.dailyMeta = boot.daily_meta || [];
      state.creatures = boot.creatures || [];
      state.neighbors = boot.neighbors || [];
      state.recipes = boot.recipes || state.recipes;
      state.crops = boot.crops || state.crops;
      state.imgCache = boot.img_cache || state.imgCache;
      $("#update-status").textContent = `v${state.appVersion}`;
      syncChrome();
      renderTab();
      if (state.data.onboarding_done === false && !state.data.pill_mode) {
        openTour(0);
      }
    } catch (e) {
      $("#content").innerHTML = `<div class="empty-state">${esc(e.message)}</div>`;
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
