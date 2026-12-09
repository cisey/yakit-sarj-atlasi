(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[c]));
  }

  function tl(s) {
    return String(s || "")
      .replace(/İ/g, "i")
      .replace(/I/g, "ı")
      .toLowerCase()
      .replace(/ı/g, "i")
      .replace(/ç/g, "c")
      .replace(/ğ/g, "g")
      .replace(/ö/g, "o")
      .replace(/ş/g, "s")
      .replace(/ü/g, "u")
      .replace(/â/g, "a")
      .replace(/î/g, "i")
      .replace(/û/g, "u");
  }

  // Tema anahtari
  const temaBtn = $("temaBtn");
  function syncTema() {
    const acik = document.documentElement.dataset.tema === "light";
    if (temaBtn) {
      temaBtn.textContent = acik ? "🌙 Koyu" : "☀️ Açık";
      temaBtn.title = acik ? "Koyu temaya geç" : "Açık temaya geç";
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = acik ? "#f3f4f6" : "#0b0f17";
  }
  if (temaBtn) {
    temaBtn.addEventListener("click", () => {
      const mevcut = document.documentElement.dataset.tema || "dark";
      const yeni = mevcut === "dark" ? "light" : "dark";
      document.documentElement.dataset.tema = yeni;
      try { localStorage.setItem("tema", yeni); } catch {}
      syncTema();
    });
  }
  syncTema();

  // Sol Acilir Menu (#navDrawer)
  function initDrawer(pageCtx) {
    const openBtn = $("openNavBtn");
    if (!openBtn) return;

    const drawer = document.createElement("div");
    drawer.id = "navDrawer";
    drawer.className = "nav-drawer";
    drawer.setAttribute("aria-hidden", "true");
    drawer.innerHTML = `
      <div class="nav-drawer-backdrop" data-close-nav="true"></div>
      <nav class="nav-drawer-panel" aria-label="İl ve ilçe sayfaları menüsü">
        <div class="nav-drawer-head">
          <div class="nav-brand"><span aria-hidden="true">⛽</span><span>Yakıt &amp; Şarj Radarı</span></div>
          <button id="closeNavBtn" type="button" class="nav-close" aria-label="Menüyü kapat">✕</button>
        </div>
        <div class="nav-drawer-body">
          <a href="./index.html" class="nav-primary-link">
            <span>📚 Tüm İl &amp; İlçe Sayfaları</span>
            <small id="navTotalMeta">81 İl →</small>
          </a>
          <div id="navContextLink" class="nav-context-slot hidden"></div>
          <div class="nav-section-label">Araçlar</div>
          <div class="nav-quick-grid">
            <a class="nav-quick-btn" href="../">⛽ Ana Uygulama</a>
            <a class="nav-quick-btn" href="../hakkinda.html">ℹ️ Hakkında</a>
            <a class="nav-quick-btn" href="../?mod=konum">📍 Canlı Konum</a>
            <a class="nav-quick-btn" href="https://cisey.github.io/">← Tüm Projeler</a>
          </div>
          <div class="nav-section-label">İl &amp; İlçe Sayfaları</div>
          <div class="nav-search-wrap">
            <span class="nav-search-icon" aria-hidden="true">🔍</span>
            <input id="navGuideSearch" type="search" placeholder="İl veya ilçe ara (ör. Çankaya)..." autocomplete="off">
            <button id="navGuideSearchClear" type="button" class="nav-clear hidden" aria-label="Aramayı temizle">✕</button>
          </div>
          <div id="navGuideList" class="nav-guide-list">
            <p class="none" style="padding:14px 4px">Yükleniyor…</p>
          </div>
        </div>
      </nav>
    `;
    document.body.appendChild(drawer);

    const closeBtn = $("closeNavBtn");
    const searchEl = $("navGuideSearch");
    const clearEl = $("navGuideSearchClear");
    const listEl = $("navGuideList");
    const metaEl = $("navTotalMeta");
    const ctxSlot = $("navContextLink");

    if (ctxSlot && pageCtx && pageCtx.il) {
      if (!pageCtx.isIl && pageCtx.ilDosya) {
        ctxSlot.innerHTML = `<a class="nav-context-link" href="./${esc(pageCtx.ilDosya)}"><span>📍 ${esc(pageCtx.il)} İl Sayfası</span><span aria-hidden="true">→</span></a>`;
        ctxSlot.classList.remove("hidden");
      } else if (pageCtx.isIl) {
        ctxSlot.innerHTML = `<a class="nav-context-link" href="../#kesfet=${encodeURIComponent(pageCtx.il)}"><span>⛽ Ana Haritada ${esc(pageCtx.il)}</span><span aria-hidden="true">→</span></a>`;
        ctxSlot.classList.remove("hidden");
      }
    }

    let dizinData = null;
    let dizinPromise = null;
    const expanded = new Set();
    let touched = false;
    let searchTimer = null;

    function normalizeDizin(raw) {
      const totalDistricts = raw.reduce((s, r) => s + (r[4] ? r[4].length : 0), 0);
      if (metaEl) metaEl.textContent = `${raw.length} İl · ${totalDistricts} İlçe →`;
      return raw.map((r) => ({
        il: r[0],
        dosya: r[1],
        tot: (r[2] || 0) + (r[3] || 0),
        folded: tl(r[0]),
        ilceler: (r[4] || []).map((d) => ({
          ad: d[0],
          dosya: d[1],
          tot: (d[2] || 0) + (d[3] || 0),
          folded: tl(d[0]),
        })),
      }));
    }

    function loadDizin() {
      if (dizinData) return Promise.resolve(dizinData);
      if (dizinPromise) return dizinPromise;
      const inlineEl = $("dizin");
      if (inlineEl) {
        try {
          const parsed = JSON.parse(inlineEl.textContent);
          const raw = parsed.map((x) => [x.il, x.dosya, x.yk, x.sj, x.ilceler]);
          dizinData = normalizeDizin(raw);
          return Promise.resolve(dizinData);
        } catch {}
      }
      dizinPromise = fetch("./dizin.json")
        .then((r) => {
          if (!r.ok) throw new Error();
          return r.json();
        })
        .then((raw) => {
          dizinData = normalizeDizin(raw);
          return dizinData;
        })
        .catch(() => {
          listEl.innerHTML = `<p class="none" style="padding:14px 4px">Liste yüklenemedi.</p>`;
          dizinPromise = null;
          return null;
        });
      return dizinPromise;
    }

    const curFile = location.pathname.split("/").pop() || "index.html";

    function renderDrawerList(rawQ) {
      if (!dizinData) return;
      const fq = tl((rawQ || "").trim());
      if (!fq && !touched && pageCtx && pageCtx.il) {
        expanded.add(pageCtx.il);
      }

      const ilMatchCount = fq ? dizinData.filter((x) => x.folded.includes(fq)).length : 0;
      const parts = [];

      for (const item of dizinData) {
        const ilHit = !fq || item.folded.includes(fq);
        const distHits = fq ? item.ilceler.filter((d) => d.folded.includes(fq)) : [];
        if (fq && !ilHit && distHits.length === 0) continue;

        const isExp = fq
          ? distHits.length > 0 || (ilHit && item.ilceler.length > 0 && ilMatchCount <= 3)
          : expanded.has(item.il);
        const shown = fq && !ilHit ? distHits : item.ilceler;

        const toggleBtn = item.ilceler.length
          ? `<button type="button" class="nav-prov-toggle" data-nav-prov="${esc(item.il)}" aria-expanded="${isExp ? "true" : "false"}">${item.ilceler.length} ${isExp ? "▴" : "▾"}</button>`
          : "";

        const distHtml = isExp && shown.length
          ? `<div class="nav-dist-list">${shown.map((d) => {
              const hitCls = fq && d.folded.includes(fq) ? " hit" : "";
              const actCls = d.dosya === curFile ? " aktif" : "";
              return `<a class="nav-dist-link${hitCls}${actCls}" href="./${esc(d.dosya)}">${esc(d.ad)} <span>(${d.tot})</span></a>`;
            }).join("")}</div>`
          : "";

        const ilAct = item.dosya === curFile ? " aktif" : "";
        parts.push(
          `<div class="nav-prov-item">` +
            `<div class="nav-prov-row">` +
              `<a class="nav-prov-link${ilAct}" href="./${esc(item.dosya)}">` +
                `<span>${esc(item.il)}</span>` +
                `<span class="nav-cnt">${item.tot}</span>` +
              `</a>` +
              toggleBtn +
            `</div>` +
            distHtml +
          `</div>`
        );
      }

      listEl.innerHTML = parts.length
        ? parts.join("")
        : `<p class="none" style="padding:12px 4px">Eşleşen il veya ilçe bulunamadı.</p>`;
    }

    function openDrawer() {
      drawer.classList.add("open");
      drawer.setAttribute("aria-hidden", "false");
      openBtn.setAttribute("aria-expanded", "true");
      loadDizin().then((d) => {
        if (d) renderDrawerList(searchEl ? searchEl.value : "");
      });
    }

    function closeDrawer() {
      drawer.classList.remove("open");
      drawer.setAttribute("aria-hidden", "true");
      openBtn.setAttribute("aria-expanded", "false");
    }

    openBtn.addEventListener("click", openDrawer);
    if (closeBtn) closeBtn.addEventListener("click", closeDrawer);
    drawer.querySelectorAll("[data-close-nav]").forEach((el) => el.addEventListener("click", closeDrawer));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && drawer.classList.contains("open")) closeDrawer();
    });

    if (searchEl) {
      searchEl.addEventListener("input", () => {
        const v = searchEl.value;
        if (clearEl) clearEl.classList.toggle("hidden", !v);
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => renderDrawerList(v), 120);
      });
    }
    if (clearEl) {
      clearEl.addEventListener("click", () => {
        clearTimeout(searchTimer);
        if (searchEl) searchEl.value = "";
        clearEl.classList.add("hidden");
        renderDrawerList("");
      });
    }
    listEl.addEventListener("click", (e) => {
      const btn = e.target.closest(".nav-prov-toggle");
      if (!btn) return;
      const prov = btn.dataset.navProv;
      if (!prov) return;
      touched = true;
      if (expanded.has(prov)) expanded.delete(prov);
      else expanded.add(prov);
      renderDrawerList(searchEl ? searchEl.value : "");
    });
  }

  // Veri sayfasi degilse (ornegin rehberler/index.html) sadece drawer + tema calissin
  const dataEl = $("veri");
  if (!dataEl) {
    initDrawer(null);
    return;
  }

  const V = JSON.parse(dataEl.textContent);
  const URLS = V.U || [];
  const I = V.I || [];
  const IS_IL = Boolean(V.isIl);
  const IL_AD = V.il || "";
  const ILCE_AD = V.ilce || "";
  const IL_DOSYA = V.ilDosya || "";

  initDrawer({ isIl: IS_IL, il: IL_AD, ilce: ILCE_AD, ilDosya: IL_DOSYA });

  const BR_MAP = {
    OP: ["Opet", "#2563eb"],
    PO: ["Petrol Ofisi", "#dc2626"],
    SH: ["Shell", "#eab308"],
    TO: ["Total", "#f43f5e"],
    AY: ["Aytemiz", "#16a34a"],
    AL: ["Alpet", "#0891b2"],
    SU: ["Sunpet", "#f97316"],
    MO: ["M Oil", "#8b5cf6"],
    TP: ["TPPD", "#64748b"],
    KA: ["Kadoil", "#14b8a6"],
  };

  function markaBilgi(x) {
    if (x.t === 0) return BR_MAP[x.m] || [x.m, "#64748b"];
    return [x.m, "#10b981"];
  }

  const LIM = 60;
  const HARITA = "__MAP__";

  const tabs = $("tabs");
  const chips = $("chips");
  const list = $("list");
  const mapEl = $("map");
  const istSayisi = $("istSayisi");
  const sarjNot = $("sarjNot");
  const q = $("q");
  const ic = $("ic");
  const markaSel = $("marka");
  const sirala = $("sirala");
  const ozCheckWrap = $("ozChecks");

  let tab = "";       // "", "yakit", "sarj", "__MAP__"
  let chipM = "";     // hizli marka / ag secimi
  let chipOz = 0;     // hizli AC(32)/DC(16) secimi
  let ozMask = 0;     // checkbox bitmask
  let gosterilen = LIM;
  let sonImza = "";
  let map = null;
  let katman = null;
  let pin = null;
  let konum = null;
  let qt = null;

  for (const x of I) {
    const [mAd] = markaBilgi(x);
    x._mAd = mAd;
    x._fn = tl(`${x.n} ${mAd} ${x.d || ""} ${IL_AD}`);
  }

  // Ilce secicisi (yalnizca il sayfasinda)
  if (ic) {
    const ilceler = [...new Set(I.map((x) => x.d).filter(Boolean))].sort((a, b) => a.localeCompare(b, "tr"));
    if (IS_IL && ilceler.length >= 2) {
      ic.style.display = "";
      ic.innerHTML =
        `<option value="">Tüm ilçeler (${ilceler.length})</option>` +
        ilceler.map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("");
    } else {
      ic.style.display = "none";
    }
  }

  function markaListesiDoldur() {
    if (!markaSel) return;
    const prev = markaSel.value;
    const say = new Map();
    for (const x of I) {
      if (tab === "yakit" && x.t !== 0) continue;
      if (tab === "sarj" && x.t !== 1) continue;
      const key = `${x.t}:${x.m}`;
      if (!say.has(key)) say.set(key, { key, label: x._mAd, t: x.t, n: 0 });
      say.get(key).n += 1;
    }
    const items = [...say.values()].sort((a, b) => b.n - a.n || a.label.localeCompare(b.label, "tr"));
    markaSel.innerHTML =
      `<option value="">Tüm markalar / ağlar (${items.length})</option>` +
      items.map((it) => `<option value="${esc(it.key)}">${esc(it.label)} (${it.n})</option>`).join("");
    if (prev && items.some((it) => it.key === prev)) markaSel.value = prev;
  }

  function km(lat1, lon1, lat2, lon2) {
    const rad = (d) => (d * Math.PI) / 180;
    const dLat = rad(lat2 - lat1);
    const dLon = rad(lon2 - lon1);
    const a =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(dLon / 2) ** 2;
    return 12742 * Math.asin(Math.sqrt(a));
  }

  function uzak(x) {
    return konum ? km(konum.lat, konum.lon, x.la, x.lo) : null;
  }

  function mesafeYazi(d) {
    return d < 1 ? `${Math.round(d * 1000)} m` : `${d.toFixed(1).replace(".", ",")} km`;
  }

  function konumAl(sonra) {
    if (!navigator.geolocation) {
      alert("Bu tarayıcıda konum özelliği desteklenmiyor.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        konum = { lat: pos.coords.latitude, lon: pos.coords.longitude };
        if (sonra) sonra();
      },
      () => {
        alert("Konum izni alınamadı.");
        if (sirala.value === "yakin") {
          sirala.value = "az";
          draw();
        }
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  }

  function ozEt(x) {
    const f = x.f || 0;
    return [
      f & 1 ? "LPG" : "",
      f & 2 ? "⚡" : "",
      x.kw ? `${x.kw} kW` : "",
      f & 16 ? "DC" : "",
      f & 32 ? "AC" : "",
      f & 4 ? "🛒" : "",
      f & 8 ? "🚿" : "",
    ].filter(Boolean).join(" ");
  }

  const googleProfil = (x) => globalThis.istasyonGoogleProfili?.(x._mAd, x.la, x.lo) || "";
  const gitLink = (x) => `https://www.google.com/maps/dir/?api=1&destination=${x.la},${x.lo}&travelmode=driving`;

  function ok(x, ignoreTab) {
    if (!ignoreTab) {
      if (tab === "yakit" && x.t !== 0) return false;
      if (tab === "sarj" && x.t !== 1) return false;
    }
    if (ic && ic.style.display !== "none" && ic.value && x.d !== ic.value) return false;
    if (markaSel && markaSel.value && `${x.t}:${x.m}` !== markaSel.value) return false;
    if (chipM && `${x.t}:${x.m}` !== chipM) return false;
    const reqF = ozMask | chipOz;
    if (reqF && ((x.f || 0) & reqF) !== reqF) return false;
    const txt = tl(q.value.trim());
    if (txt) {
      const words = txt.split(/\s+/).filter(Boolean);
      if (words.length && !words.every((w) => x._fn.includes(w))) return false;
    }
    return true;
  }

  function kiyas(a, b) {
    const s = sirala.value;
    if (s === "yakin" && konum) {
      return (uzak(a) ?? 1e9) - (uzak(b) ?? 1e9);
    }
    if (s === "kw") {
      return (b.kw || 0) - (a.kw || 0) || ((b.f & 16) - (a.f & 16)) || a.n.localeCompare(b.n, "tr");
    }
    return (a.d || "").localeCompare(b.d || "", "tr") || a.n.localeCompare(b.n, "tr");
  }

  function satir(x) {
    const [mAd, renk] = markaBilgi(x);
    const dm = uzak(x);
    const konumMeta = IS_IL && x.d ? `${x.d}, ${IL_AD}` : `${ILCE_AD || x.d || IL_AD}, ${IL_AD}`;
    const ozl = ozEt(x);
    const uUrl = x.u != null ? URLS[x.u] : "";
    const ucretHtml = uUrl
      ? `<a class="ucret" href="${esc(uUrl)}" target="_blank" rel="noopener noreferrer">ücret ↗</a>`
      : "";
    const solHtml = dm != null
      ? `<div class="ok"><b>${esc(mesafeYazi(dm))}</b><small>${x.t === 1 ? "⚡ Şarj" : "⛽ Yakıt"}</small></div>`
      : "";

    return `<div class="row">
      ${solHtml}
      <div class="body">
        <div class="nm">${esc(x.n)}</div>
        <div class="meta">
          <span class="br" style="background:${renk}">${esc(mAd)}</span>
          <span>${esc(konumMeta)}</span>
          ${ozl ? `<span class="tag">${esc(ozl)}</span>` : ""}
          ${ucretHtml}
          ${googleProfil(x)}
        </div>
      </div>
      <a class="git" href="${gitLink(x)}" target="_blank" rel="noopener noreferrer">Yol tarifi</a>
    </div>`;
  }

  function haritaCiz(f) {
    list.style.display = "none";
    mapEl.style.display = "block";
    if (!map && typeof L !== "undefined") {
      map = L.map("map", { zoomSnap: 0.25, zoomDelta: 0.5 });
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "© OpenStreetMap",
      }).addTo(map);
    }
    if (!map) return;

    map.invalidateSize({ pan: false });
    if (katman) map.removeLayer(katman);
    if (pin) { map.removeLayer(pin); pin = null; }

    if (konum) {
      pin = L.circleMarker([konum.lat, konum.lon], {
        radius: 9, weight: 3, color: "#fff", fillColor: "#f43f5e", fillOpacity: 1,
      }).addTo(map);
    }

    const kumeli = typeof L.markerClusterGroup === "function";
    katman = kumeli
      ? L.markerClusterGroup({ chunkedLoading: true, maxClusterRadius: 48, disableClusteringAtZoom: 15 })
      : L.featureGroup();

    const isaretler = f.map((x) => {
      const [mAd, renk] = markaBilgi(x);
      const ozl = ozEt(x);
      const uUrl = x.u != null ? URLS[x.u] : "";
      const ucretStr = uUrl ? ` · <a href="${esc(uUrl)}" target="_blank" rel="noopener noreferrer">ücret ↗</a>` : "";
      const dm = uzak(x);
      const distStr = dm != null ? ` · <b>${esc(mesafeYazi(dm))}</b>` : "";
      return L.circleMarker([x.la, x.lo], {
        radius: 7,
        weight: 2,
        color: "#fff",
        fillColor: renk,
        fillOpacity: 0.94,
      }).bindPopup(
        `<b>${esc(x.n)}</b><br>${esc(mAd)}${x.d ? " · " + esc(x.d) : ""}${distStr}${ozl ? "<br>" + esc(ozl) : ""}${ucretStr}<br><a href="${gitLink(x)}" target="_blank" rel="noopener noreferrer">Yol tarifi →</a>${googleProfil(x) ? `<br>${googleProfil(x)}` : ""}`
      );
    });

    if (katman.addLayers) katman.addLayers(isaretler);
    else isaretler.forEach((m) => katman.addLayer(m));
    katman.addTo(map);

    if (f.length) {
      const b = L.latLngBounds(f.map((x) => [x.la, x.lo]));
      if (konum) b.extend([konum.lat, konum.lon]);
      map.fitBounds(b, { padding: [20, 20], maxZoom: 14, animate: false });
      requestAnimationFrame(() => {
        if (!map || mapEl.style.display === "none") return;
        map.invalidateSize({ pan: false });
        map.fitBounds(b, { padding: [20, 20], maxZoom: 14, animate: false });
      });
    } else if (konum) {
      map.setView([konum.lat, konum.lon], 12);
    } else {
      map.setView([39.0, 35.2], 6);
    }
  }

  function hashYaz() {
    try {
      const p = new URLSearchParams();
      if (tab) p.set("tab", tab);
      if (q.value.trim()) p.set("q", q.value.trim());
      if (ic && ic.value) p.set("ic", ic.value);
      if (markaSel && markaSel.value) p.set("m", markaSel.value);
      if (chipM) p.set("cm", chipM);
      if (ozMask | chipOz) p.set("f", String(ozMask | chipOz));
      if (sirala.value !== "az") p.set("s", sirala.value);
      const str = p.toString();
      history.replaceState(null, "", location.pathname + location.search + (str ? `#${str}` : ""));
    } catch {}
  }

  function hashOku() {
    try {
      const p = new URLSearchParams(location.hash.slice(1));
      const t0 = p.get("tab");
      if (t0 && ["yakit", "sarj", HARITA].includes(t0)) tab = t0;
      if (p.get("q")) q.value = p.get("q");
      if (ic && p.get("ic") && [...ic.options].some((o) => o.value === p.get("ic"))) ic.value = p.get("ic");
      markaListesiDoldur();
      if (markaSel && p.get("m") && [...markaSel.options].some((o) => o.value === p.get("m"))) markaSel.value = p.get("m");
      if (p.get("cm")) chipM = p.get("cm");
      const f0 = parseInt(p.get("f") || "0", 10);
      if (f0 > 0) {
        ozMask = f0;
        if (ozCheckWrap) {
          ozCheckWrap.querySelectorAll("input[data-o]").forEach((cb) => {
            cb.checked = Boolean(ozMask & Number(cb.dataset.o));
          });
        }
      }
      const s0 = p.get("s");
      if (s0 && ["az", "kw"].includes(s0)) sirala.value = s0;
    } catch {}
  }

  function syncOzChecks() {
    if (!ozCheckWrap) return;
    ozCheckWrap.querySelectorAll("label.chk").forEach((lbl) => {
      const cb = lbl.querySelector("input[data-o]");
      if (!cb) return;
      const o = Number(cb.dataset.o);
      const hide = (tab === "yakit" && o >= 16) || (tab === "sarj" && (o === 1 || o === 4 || o === 8));
      lbl.classList.toggle("hidden", hide);
    });
  }

  function draw() {
    const imza = [tab, q.value, ic ? ic.value : "", markaSel ? markaSel.value : "", chipM, chipOz, ozMask, sirala.value].join("|");
    if (imza !== sonImza) {
      gosterilen = LIM;
      sonImza = imza;
    }
    hashYaz();
    syncOzChecks();

    // Sekme sayaclari (aktif tab disindaki filtrelerle)
    const tabBase = I.filter((x) => ok(x, true));
    const nAll = tabBase.length;
    const nYak = tabBase.filter((x) => x.t === 0).length;
    const nSarj = tabBase.filter((x) => x.t === 1).length;

    tabs.innerHTML =
      `<button type="button" role="tab" aria-selected="${tab === ""}" data-tab="">Hepsi (${nAll})</button>` +
      `<button type="button" role="tab" aria-selected="${tab === "yakit"}" data-tab="yakit">⛽ Akaryakıt (${nYak})</button>` +
      `<button type="button" role="tab" aria-selected="${tab === "sarj"}" data-tab="sarj">⚡ Şarj (${nSarj})</button>` +
      `<button type="button" role="tab" aria-selected="${tab === HARITA}" data-tab="${HARITA}">🗺️ Harita</button>`;

    const f = I.filter((x) => ok(x, false));
    if (istSayisi) istSayisi.textContent = f.length.toLocaleString("tr");

    // Sarj uyarisi gorunurlugu
    const sarjVar = tab !== "yakit" && f.some((x) => x.t === 1);
    if (sarjNot) sarjNot.classList.toggle("hidden", !sarjVar);

    // Hizli cipler
    if (tab === "sarj") {
      const sarjList = tabBase.filter((x) => x.t === 1);
      const dcN = sarjList.filter((x) => x.f & 16).length;
      const acN = sarjList.filter((x) => x.f & 32).length;
      const netSay = new Map();
      for (const x of sarjList) {
        const k = `1:${x.m}`;
        netSay.set(k, (netSay.get(k) || 0) + 1);
      }
      const topNets = [...netSay.entries()].sort((a, b) => b[1] - a[1]).slice(0, 7);
      chips.innerHTML =
        `<button type="button" aria-pressed="${!chipM && !chipOz}" data-cm="" data-co="0">Hepsi</button>` +
        `<button type="button" aria-pressed="${chipOz === 16}" data-co="16">DC hızlı (${dcN})</button>` +
        `<button type="button" aria-pressed="${chipOz === 32}" data-co="32">AC (${acN})</button>` +
        topNets.map(([k, n]) => {
          const ad = k.slice(2);
          return `<button type="button" aria-pressed="${chipM === k}" data-cm="${esc(k)}"><span class="dot" style="background:#10b981"></span>${esc(ad)} (${n})</button>`;
        }).join("");
      chips.style.display = "";
    } else if (tab !== HARITA) {
      const yakList = tabBase.filter((x) => x.t === 0);
      const brSay = new Map();
      for (const x of yakList) {
        const k = `0:${x.m}`;
        brSay.set(k, (brSay.get(k) || 0) + 1);
      }
      const brKeys = [...brSay.entries()].sort((a, b) => b[1] - a[1]);
      if (brKeys.length > 0) {
        chips.innerHTML =
          `<button type="button" aria-pressed="${!chipM}" data-cm="">Tüm Markalar</button>` +
          brKeys.map(([k, n]) => {
            const code = k.slice(2);
            const [ad, col] = BR_MAP[code] || [code, "#64748b"];
            return `<button type="button" aria-pressed="${chipM === k}" data-cm="${esc(k)}"><span class="dot" style="background:${col}"></span>${esc(ad)} (${n})</button>`;
          }).join("");
        chips.style.display = "";
      } else {
        chips.style.display = "none";
      }
    } else {
      chips.style.display = "none";
    }

    if (tab === HARITA) {
      haritaCiz(f);
      return;
    }

    mapEl.style.display = "none";
    list.style.display = "";

    if (!f.length) {
      list.innerHTML = `<div class="card-group"><p class="none">Seçili filtrelere uyan istasyon bulunamadı.</p></div>`;
      return;
    }

    f.sort(kiyas);
    const kesit = f.slice(0, gosterilen);
    let out = `<h2>İstasyonlar (${f.length.toLocaleString("tr")})</h2><div class="card-group">${kesit.map(satir).join("")}</div>`;
    if (f.length > gosterilen) {
      out += `<button type="button" class="daha" id="dahaBtn">Daha fazla göster (${(f.length - gosterilen).toLocaleString("tr")} istasyon daha)</button>`;
    }
    list.innerHTML = out;
  }

  // Olaylar
  tabs.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    tab = b.dataset.tab || "";
    if (tab === "yakit") {
      chipOz = 0;
      ozMask &= ~(16 | 32);
      if (chipM.startsWith("1:")) chipM = "";
    } else if (tab === "sarj") {
      ozMask &= ~(1 | 4 | 8);
      if (chipM.startsWith("0:")) chipM = "";
    }
    if (ozCheckWrap) {
      ozCheckWrap.querySelectorAll("input[data-o]").forEach((cb) => {
        cb.checked = Boolean(ozMask & Number(cb.dataset.o));
      });
    }
    markaListesiDoldur();
    draw();
  });

  chips.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.co !== undefined) {
      const co = Number(b.dataset.co);
      if (co === 0) {
        chipOz = 0;
        chipM = "";
      } else {
        chipOz = chipOz === co ? 0 : co;
      }
    } else if (b.dataset.cm !== undefined) {
      const cm = b.dataset.cm;
      chipM = chipM === cm ? "" : cm;
    }
    draw();
  });

  list.addEventListener("click", (e) => {
    const db = e.target.closest("#dahaBtn");
    if (!db) return;
    const y = window.scrollY;
    gosterilen += LIM;
    draw();
    window.scrollTo(0, y);
  });

  q.addEventListener("input", () => {
    clearTimeout(qt);
    qt = setTimeout(draw, 160);
  });
  if (ic) ic.addEventListener("change", draw);
  if (markaSel) markaSel.addEventListener("change", draw);
  if (ozCheckWrap) {
    ozCheckWrap.addEventListener("change", () => {
      let m = 0;
      ozCheckWrap.querySelectorAll("input[data-o]").forEach((cb) => {
        if (cb.checked) m |= Number(cb.dataset.o);
      });
      ozMask = m;
      draw();
    });
  }
  sirala.addEventListener("change", () => {
    if (sirala.value === "yakin" && !konum) {
      konumAl(draw);
      return;
    }
    draw();
  });

  $("btnYakin").addEventListener("click", () => {
    sirala.value = "yakin";
    if (!konum) konumAl(draw);
    else draw();
  });

  $("btnPaylas").addEventListener("click", () => {
    hashYaz();
    const u = location.href;
    if (navigator.share) {
      navigator.share({ title: document.title, url: u }).catch(() => {});
    } else if (navigator.clipboard) {
      navigator.clipboard.writeText(u).then(() => {
        const b = $("btnPaylas");
        b.textContent = "✓ Link kopyalandı";
        setTimeout(() => { b.textContent = "🔗 Paylaş"; }, 1800);
      });
    } else {
      prompt("Bağlantıyı kopyala:", u);
    }
  });

  $("btnWa").addEventListener("click", () => {
    hashYaz();
    window.open(`https://wa.me/?text=${encodeURIComponent(document.title + " " + location.href)}`, "_blank");
  });

  $("btnSifirla").addEventListener("click", () => {
    q.value = "";
    if (ic) ic.value = "";
    if (markaSel) markaSel.value = "";
    chipM = "";
    chipOz = 0;
    ozMask = 0;
    tab = "";
    sirala.value = "az";
    if (ozCheckWrap) ozCheckWrap.querySelectorAll("input[data-o]").forEach((cb) => { cb.checked = false; });
    markaListesiDoldur();
    draw();
  });

  const fdr = $("fdr");
  if (fdr && window.innerWidth >= 700) fdr.open = true;

  markaListesiDoldur();
  hashOku();
  draw();
})();
