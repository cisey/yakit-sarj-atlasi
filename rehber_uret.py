# -*- coding: utf-8 -*-
"""
81 İl ve tüm ilçeler için bağımsız akaryakıt & elektrikli araç şarj istasyonu sayfaları üretir.

Çıktılar:
  rehberler/index.html              -> 81 il & ilçe dizini
  rehberler/dizin.json              -> Sol açılır menü için kompakt il/ilçe indeksi
  rehberler/<Il>.html               -> 81 il sayfası
  rehberler/<Il>-<Ilce>.html        -> Tüm ilçe sayfaları
  sitemap.xml & robots.txt          -> Arama motoru site haritası
"""
import collections
import html
import json
import os
import re
import time
import urllib.parse

KOK = os.path.dirname(os.path.abspath(__file__))
YAKIT_YOL = os.path.join(KOK, "istasyonlar_yakit.json")
SARJ_YOL = os.path.join(KOK, "istasyonlar_sarj.json")
CIKTI_KLASOR = os.path.join(KOK, "rehberler")
DIZIN_JSON_YOL = os.path.join(CIKTI_KLASOR, "dizin.json")
SITEMAP_YOL = os.path.join(KOK, "sitemap.xml")
ROBOTS_YOL = os.path.join(KOK, "robots.txt")
CANLI_KOK = "https://cisey.github.io/akaryakit-istasyonlari"

TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")
TR_LOWER_MAP = {"İ": "i", "I": "ı"}
TR_UPPER_MAP = {"i": "İ", "ı": "I"}
TR_ALFABESI = "0123456789abcçdefgğhıijklmnoöprsştuüvyzqwx"
TR_SIRA = {ch: i for i, ch in enumerate(TR_ALFABESI)}

MARKA_AD = {
    "OP": "Opet",
    "PO": "Petrol Ofisi",
    "SH": "Shell",
    "TO": "Total",
    "AY": "Aytemiz",
    "AL": "Alpet",
    "SU": "Sunpet",
    "MO": "M Oil",
    "TP": "TPPD",
    "KA": "Kadoil",
}
FB = {"lpg": 1, "sarj": 2, "market": 4, "yikama": 8, "dc": 16, "ac": 32}

YASAL_SONEK = re.compile(
    r"(^|[\s.])(Limited|Ltd\.?|Şirketi|Sirketi|Şti\.?|Sti\.?|Anonim|Sanayi|Ticaret|San\.?|Tic\.?|Ve|A\.?\s?Ş\.?)\s*$",
    re.I,
)


def tr_lower(s):
    return "".join(TR_LOWER_MAP.get(ch, ch.lower()) for ch in (s or ""))


def tr_upper(s):
    return "".join(TR_UPPER_MAP.get(ch, ch.upper()) for ch in (s or ""))


def tr_fold(s):
    return tr_lower(s).translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))


def tr_title(s):
    low = tr_lower(s)
    return re.sub(r"(^|[ .\-\/(])([^\W\d_])", lambda m: m.group(1) + tr_upper(m.group(2)), low, flags=re.U)


def tr_sort_key(s):
    return [TR_SIRA.get(ch, 100 + ord(ch)) for ch in tr_lower(s)]


def ilce_temiz(s):
    t = re.sub(r"\(.*?\)", "", str(s or ""))
    t = re.sub(r"\s+MERKEZ$", " Merkez", t, flags=re.I).strip()
    return tr_title(t)


def isim_temizle(s, is_kadoil=False):
    t = re.sub(r"\s+", " ", str(s or "")).strip()
    if t == tr_upper(t) or t == tr_lower(t):
        if is_kadoil:
            t = t.replace("I", "İ")
        t = tr_title(t)
    for _ in range(6):
        t = YASAL_SONEK.sub(r"\1", t).rstrip(" .,-")
    return t or str(s or "").strip()


def slug_parca(s):
    t = (s or "").strip().translate(TR_ASCII)
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-")
    return t or "diger"


def ilde_eki(ad):
    k = tr_fold(ad or "")
    if not k:
        return ad
    unlu = "a"
    for ch in reversed(k):
        if ch in "aeıioöuü":
            unlu = ch
            break
    sert = k[-1] in "fstkcshp"
    d = "t" if sert else "d"
    v = "a" if unlu in ("a", "ı", "o", "u") else "e"
    return f"{ad}'{d}{v}"


def html_esc(s):
    return html.escape(str(s or ""), quote=True)


def atomik_yaz(yol, icerik):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    tmp = yol + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(icerik)
    os.replace(tmp, yol)


def kayit_hazirla(ham_liste, is_il):
    urls = []
    url_idx = {}
    ogeler = []
    for x in ham_liste:
        ev = x.get("tur") == "sarj"
        fl = 0
        for fk in x.get("f") or []:
            fl |= FB.get(fk, 0)
        if ev:
            fl |= 2
        m = x.get("m") or ""
        if ev and m == tr_lower(m):
            m = tr_title(m)
        obj = {
            "t": 1 if ev else 0,
            "m": m,
            "n": isim_temizle(x.get("n"), x.get("m") == "KA"),
            "f": fl,
            "la": round(float(x["e"]), 5),
            "lo": round(float(x["b"]), 5),
        }
        if is_il and x.get("_ic"):
            obj["d"] = x["_ic"]
        if x.get("kw"):
            obj["kw"] = x["kw"]
        u = x.get("url") or ""
        if u.startswith(("http://", "https://")):
            if u not in url_idx:
                url_idx[u] = len(urls)
                urls.append(u)
            obj["u"] = url_idx[u]
        ogeler.append(obj)
    return urls, ogeler


def sayfa_html_uret(
    dosya_adi,
    baslik,
    alt_baslik,
    aciklama,
    geri_link,
    geri_metin,
    ilce_serit_html,
    ham_liste,
    il_ad,
    ilce_ad,
    il_dosya,
    tarih,
    is_il=True,
):
    urls, ogeler = kayit_hazirla(ham_liste, is_il)
    yakit_n = sum(1 for x in ogeler if x["t"] == 0)
    sarj_n = sum(1 for x in ogeler if x["t"] == 1)

    veri_obj = {
        "isIl": is_il,
        "il": il_ad,
        "ilce": ilce_ad,
        "ilDosya": il_dosya,
        "U": urls,
        "I": ogeler,
    }
    veri_json = json.dumps(veri_obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    canon = f"{CANLI_KOK}/rehberler/{dosya_adi}"
    top_n = sorted(ogeler, key=lambda x: (tr_sort_key(x.get("d", "")), tr_sort_key(x["n"])))[:25]
    ld_json = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": baslik,
            "description": aciklama,
            "numberOfItems": len(ogeler),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "item": {
                        "@type": "ElectricVehicleChargingStation" if x["t"] == 1 else "GasStation",
                        "name": x["n"],
                        "url": f"https://www.google.com/maps/dir/?api=1&destination={x['la']},{x['lo']}&travelmode=driving",
                    },
                }
                for i, x in enumerate(top_n[:15])
            ],
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

    noscript_li = "".join(
        f'<li><a href="https://www.google.com/maps/dir/?api=1&destination={x["la"]},{x["lo"]}&travelmode=driving">'
        f'{html_esc(x["n"])}</a> ({html_esc(MARKA_AD.get(x["m"], x["m"]))}'
        + (f' · {html_esc(x["d"])}' if x.get("d") else "")
        + ")</li>"
        for x in top_n
    )

    sub_text = (
        f'Veri tarihi: {tarih} · <span id="istSayisi">{len(ogeler)}</span> istasyon · '
        f'⛽ {yakit_n} akaryakıt · ⚡ {sarj_n} şarj'
    )

    return f"""<!DOCTYPE html>
<html lang="tr" data-tema="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#0b0f17">
<title>{html_esc(baslik)}</title>
<meta name="description" content="{html_esc(aciklama)}">
<link rel="canonical" href="{html_esc(canon)}">
<link rel="icon" href="../icon-192.png">
<meta property="og:title" content="{html_esc(baslik)}">
<meta property="og:description" content="{html_esc(aciklama)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{html_esc(canon)}">
<script type="application/ld+json">{ld_json}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css">
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css">
<link rel="stylesheet" href="./rehber.css">
<script>try{{var _t=localStorage.getItem('tema');document.documentElement.dataset.tema=(_t==='light')?'light':'dark';}}catch(e){{document.documentElement.dataset.tema='dark';}}</script>
</head>
<body>
<div class="wrap">
  <nav class="top-nav" aria-label="Gezinti">
    <div class="nav-links">
      <button id="openNavBtn" type="button" class="nav-menu-btn" aria-label="İl ve ilçe menüsü" aria-controls="navDrawer" aria-expanded="false" title="İl ve ilçe sayfaları">☰</button>
      <a class="back" href="{html_esc(geri_link)}">{html_esc(geri_metin)}</a>
      <a class="back" href="../">⛽ Ana Uygulama</a>
    </div>
    <button type="button" id="temaBtn" class="tema-btn">☀️ Açık</button>
  </nav>

  <header class="head">
    <h1>{html_esc(alt_baslik)}</h1>
    <div class="sub-meta">{sub_text}</div>
  </header>

  {ilce_serit_html}

  <div class="filters">
    <input id="q" type="search" placeholder="🔍 İstasyon adı, marka veya ilçe ara...">
    <details class="fdr" id="fdr">
      <summary>⚙️ Sırala · Filtrele · Seç</summary>
      <div class="fdr-icerik">
        <div class="frow">
          <select id="ic" aria-label="İlçe" style="display:none"></select>
          <select id="marka" aria-label="Marka veya şarj ağı"></select>
          <select id="sirala" aria-label="Sıralama">
            <option value="az">🔤 Alfabetik (A–Z)</option>
            <option value="yakin">📍 Bana Yakın</option>
            <option value="kw">⚡ En Yüksek Güç (kW)</option>
          </select>
        </div>
        <div class="check-row" id="ozChecks">
          <label class="chk"><input type="checkbox" data-o="1"> LPG</label>
          <label class="chk"><input type="checkbox" data-o="2"> ⚡ Şarj</label>
          <label class="chk"><input type="checkbox" data-o="4"> 🛒 Market</label>
          <label class="chk"><input type="checkbox" data-o="8"> 🚿 Yıkama</label>
          <label class="chk"><input type="checkbox" data-o="16"> DC hızlı</label>
          <label class="chk"><input type="checkbox" data-o="32"> AC</label>
        </div>
        <div class="act-row">
          <button type="button" id="btnYakin" class="reset">📍 Bana Yakın</button>
          <button type="button" id="btnPaylas" class="reset">🔗 Paylaş</button>
          <button type="button" id="btnWa" class="reset">💬 WhatsApp</button>
          <button type="button" id="btnSifirla" class="reset">↺ Sıfırla</button>
        </div>
      </div>
    </details>
  </div>

  <div class="tabs" id="tabs" role="tablist"></div>
  <div class="chips" id="chips"></div>
  <div id="sarjNot" class="sarj-not hidden">ℹ️ AC/DC ve kW bilgileri operatör ve konum eşleştirmesiyle derlenmiştir, tahmini olabilir. Yola çıkmadan operatörün uygulamasından teyit et.</div>
  <div id="map"></div>
  <main id="list"></main>
  <noscript><ul>{noscript_li}</ul></noscript>

  <footer class="foot">
    ⛽ Yakıt &amp; Şarj Radarı · Harita: © OpenStreetMap<br>
    <a href="./index.html">Tüm 81 İl ve İlçe Sayfaları</a> · <a href="../">Etkileşimli Ana Uygulama</a> · <a href="../hakkinda.html">Hakkında</a>
  </footer>
</div>

<script id="veri" type="application/json">{veri_json}</script>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script src="../istasyon-google.js"></script>
<script src="./rehber.js"></script>
</body>
</html>
"""


def dizin_html_uret(il_ozetleri, toplam_istasyon, toplam_yakit, toplam_sarj, toplam_ilce, tarih):
    kart_verisi = json.dumps(il_ozetleri, ensure_ascii=False).replace("</", "<\\/")
    fmt = lambda n: f"{n:,}".replace(",", ".")
    return f"""<!DOCTYPE html>
<html lang="tr" data-tema="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#0b0f17">
<title>Türkiye İl &amp; İlçe Akaryakıt ve Şarj İstasyonları · 81 İl ve {toplam_ilce} İlçe</title>
<meta name="description" content="Türkiye'nin 81 ili ve {toplam_ilce} ilçesi için {fmt(toplam_yakit)} akaryakıt istasyonu ve {fmt(toplam_sarj)} elektrikli araç şarj noktası rehberi.">
<link rel="canonical" href="{CANLI_KOK}/rehberler/">
<link rel="icon" href="../icon-192.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="./rehber.css">
<style>
.wrap {{ max-width: 920px; }}
.idx-sticky {{
  position: sticky;
  top: 0;
  z-index: 40;
  background: var(--bg);
  padding: 8px 0 8px;
  margin-bottom: 10px;
  border-bottom: 1px solid var(--line);
}}
.idx-bar {{ display: flex; gap: 8px; flex-wrap: wrap; }}
.idx-bar input {{ flex: 1; min-width: 180px; }}
.idx-bar select {{ flex: 0 0 190px; }}
.harf-bar {{
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 8px;
}}
.harf-bar.hidden {{ display: none; }}
.harf-btn {{
  min-width: 28px;
  height: 28px;
  padding: 0 7px;
  border-radius: 8px;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}}
.harf-btn:hover {{ border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }}
.idx-meta-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}}
.idx-meta-row .sub-meta {{ margin-top: 0; }}
.tum-ilce-btn {{
  font-size: 12px;
  font-weight: 700;
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--muted);
  cursor: pointer;
}}
.tum-ilce-btn:hover, .tum-ilce-btn.on {{ border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }}
.il-grid {{
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
  align-items: start;
}}
@media (min-width: 720px) {{
  .il-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}
.il-kart {{
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 13px 14px;
  scroll-margin-top: 136px;
}}
@media (max-width: 520px) {{
  .il-kart {{ scroll-margin-top: 168px; }}
}}
.il-ust {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}}
.il-ad {{
  font-size: 16px;
  font-weight: 800;
  color: var(--text);
  text-decoration: none;
}}
.il-ad:hover {{ color: var(--accent); }}
.il-meta {{
  font-size: 12px;
  color: var(--muted);
  margin-top: 2px;
}}
.il-aksiyon {{
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}}
.il-ilce-btn {{
  padding: 6px 10px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--card2);
  color: var(--muted);
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
}}
.il-ilce-btn:hover, .il-ilce-btn[aria-expanded="true"] {{
  border-color: var(--accent);
  color: var(--accent);
  background: var(--accent-soft);
}}
.il-git {{
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 12.5px;
  font-weight: 700;
  text-decoration: none;
  white-space: nowrap;
}}
.il-git:hover {{ background: var(--accent); color: #fff; }}
.il-ilceler {{
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 9px;
  padding-top: 9px;
  border-top: 1px solid var(--line);
}}
.ilce-mini {{
  font-size: 11.5px;
  font-weight: 600;
  color: var(--muted);
  background: transparent;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 3px 9px;
  text-decoration: none;
}}
.ilce-mini:hover {{ border-color: var(--accent); color: var(--accent); }}
.ilce-mini.match {{ border-color: var(--gold); color: var(--gold); background: var(--gold-soft); }}
.yukari-btn {{
  position: fixed;
  right: 16px;
  bottom: 18px;
  z-index: 50;
  padding: 9px 14px;
  border-radius: 999px;
  border: 1px solid var(--accent);
  background: var(--card);
  color: var(--accent);
  font-size: 13px;
  font-weight: 800;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
  cursor: pointer;
  opacity: 0;
  pointer-events: none;
  transform: translateY(10px);
  transition: opacity 0.2s ease, transform 0.2s ease;
}}
.yukari-btn.gorunur {{
  opacity: 1;
  pointer-events: auto;
  transform: translateY(0);
}}
.yukari-btn:hover {{ background: var(--accent); color: #fff; }}
</style>
<script>try{{var _t=localStorage.getItem('tema');document.documentElement.dataset.tema=(_t==='light')?'light':'dark';}}catch(e){{document.documentElement.dataset.tema='dark';}}</script>
</head>
<body>
<div class="wrap">
  <nav class="top-nav">
    <div class="nav-links">
      <button id="openNavBtn" type="button" class="nav-menu-btn" aria-label="İl ve ilçe menüsü" aria-controls="navDrawer" aria-expanded="false" title="İl ve ilçe sayfaları">☰</button>
      <a class="back" href="../">← Ana Uygulama</a>
    </div>
    <button type="button" id="temaBtn" class="tema-btn">☀️ Açık</button>
  </nav>

  <header class="head">
    <h1>⛽ Türkiye İl &amp; İlçe İstasyon Sayfaları</h1>
    <div class="sub-meta">81 il · {toplam_ilce} ilçe · {fmt(toplam_istasyon)} istasyon ({fmt(toplam_yakit)} akaryakıt · {fmt(toplam_sarj)} şarj) · {tarih}</div>
  </header>

  <div class="idx-sticky">
    <div class="idx-bar">
      <input id="ara" type="search" placeholder="🔍 İl veya ilçe ara (ör. Şanlıurfa, Çankaya, Bodrum)...">
      <select id="sirala" aria-label="Sıralama">
        <option value="az">Alfabetik (A–Z)</option>
        <option value="toplam">En Çok İstasyon</option>
        <option value="yakit">En Çok Akaryakıt</option>
        <option value="sarj">En Çok Şarj</option>
      </select>
    </div>
    <nav id="harfBar" class="harf-bar" aria-label="Harfe göre atla"></nav>
  </div>

  <div class="idx-meta-row">
    <div id="sayac" class="sub-meta"></div>
    <button type="button" id="tumIlceBtn" class="tum-ilce-btn">Tüm ilçeleri aç</button>
  </div>
  <main id="liste" class="il-grid"></main>

  <footer class="foot">
    ⛽ Yakıt &amp; Şarj Radarı · <a href="../">Ana Uygulamaya Dön</a> · <a href="../hakkinda.html">Hakkında</a>
  </footer>
</div>

<button type="button" id="yukariBtn" class="yukari-btn" aria-label="Yukarı çık">↑ Yukarı</button>

<script id="dizin" type="application/json">{kart_verisi}</script>
<script src="./rehber.js"></script>
<script>
(() => {{
  const ILLER = JSON.parse(document.getElementById("dizin").textContent);
  const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));
  const tl = (s) => String(s || "").replace(/İ/g,"i").replace(/I/g,"ı").toLowerCase()
    .replace(/ş/g,"s").replace(/ı/g,"i").replace(/ğ/g,"g").replace(/ü/g,"u").replace(/ö/g,"o").replace(/ç/g,"c");
  const ara = document.getElementById("ara");
  const sir = document.getElementById("sirala");
  const liste = document.getElementById("liste");
  const sayac = document.getElementById("sayac");
  const harfBar = document.getElementById("harfBar");
  const tumIlceBtn = document.getElementById("tumIlceBtn");
  const yukariBtn = document.getElementById("yukariBtn");

  const acikIller = new Set();
  let tumAcik = false;

  function ciz() {{
    const q = tl(ara.value.trim());
    let f = ILLER.filter((x) => !q || tl(x.il).includes(q) || x.ilceler.some((d) => tl(d[0]).includes(q)));
    if (sir.value === "toplam") f.sort((a, b) => (b.yk + b.sj) - (a.yk + a.sj) || a.il.localeCompare(b.il, "tr"));
    else if (sir.value === "yakit") f.sort((a, b) => b.yk - a.yk || a.il.localeCompare(b.il, "tr"));
    else if (sir.value === "sarj") f.sort((a, b) => b.sj - a.sj || a.il.localeCompare(b.il, "tr"));
    else f.sort((a, b) => a.il.localeCompare(b.il, "tr"));

    sayac.textContent = q ? `${{f.length}} il eşleşti` : `81 il · {toplam_ilce} ilçe sayfası`;
    tumIlceBtn.classList.toggle("on", tumAcik);
    tumIlceBtn.textContent = tumAcik ? "Tüm ilçeleri kapat" : "Tüm ilçeleri aç";

    const harfGoster = sir.value === "az" && !q && f.length > 0;
    const gorulenHarfler = [];
    const harfSet = new Set();

    if (!f.length) {{
      harfBar.classList.add("hidden");
      harfBar.innerHTML = "";
      liste.innerHTML = `<p class="none" style="grid-column:1/-1">Eşleşen il veya ilçe bulunamadı.</p>`;
      return;
    }}

    liste.innerHTML = f.map((x) => {{
      const ilEslesme = q && tl(x.il).includes(q);
      const ilceler = x.ilceler.filter((d) => !q || ilEslesme || tl(d[0]).includes(q));
      const ilceEslesme = Boolean(q && !ilEslesme && ilceler.length > 0);
      const acik = ilceler.length > 0 && (tumAcik || acikIller.has(x.il) || ilceEslesme);

      let harfAttr = "";
      if (harfGoster) {{
        const h = x.il.charAt(0).toLocaleUpperCase("tr");
        if (!harfSet.has(h)) {{
          harfSet.add(h);
          gorulenHarfler.push(h);
          harfAttr = ` data-harf="${{esc(h)}}"`;
        }}
      }}

      const ilceBtn = x.ilceler.length
        ? `<button type="button" class="il-ilce-btn" data-il="${{esc(x.il)}}" aria-expanded="${{acik ? "true" : "false"}}">${{ilceler.length}} ilçe ${{acik ? "▴" : "▾"}}</button>`
        : "";

      const ilceHtml = acik
        ? `<div class="il-ilceler">${{ilceler.map((d) => `<a class="ilce-mini${{q && tl(d[0]).includes(q) ? " match" : ""}}" href="./${{esc(d[1])}}">${{esc(d[0])}} (${{(d[2] + d[3]).toLocaleString("tr")}})</a>`).join("")}}</div>`
        : "";

      return `<section class="il-kart"${{harfAttr}}>
        <div class="il-ust">
          <div>
            <a class="il-ad" href="./${{esc(x.dosya)}}">${{esc(x.il)}}</a>
            <div class="il-meta">${{(x.yk + x.sj).toLocaleString("tr")}} istasyon · ⛽ ${{x.yk.toLocaleString("tr")}} · ⚡ ${{x.sj.toLocaleString("tr")}}</div>
          </div>
          <div class="il-aksiyon">
            ${{ilceBtn}}
            <a class="il-git" href="./${{esc(x.dosya)}}">Aç →</a>
          </div>
        </div>
        ${{ilceHtml}}
      </section>`;
    }}).join("");

    if (harfGoster) {{
      harfBar.classList.remove("hidden");
      harfBar.innerHTML = gorulenHarfler.map((h) => `<button type="button" class="harf-btn" data-git-harf="${{esc(h)}}">${{esc(h)}}</button>`).join("");
    }} else {{
      harfBar.classList.add("hidden");
      harfBar.innerHTML = "";
    }}
  }}

  liste.addEventListener("click", (e) => {{
    const btn = e.target.closest(".il-ilce-btn");
    if (!btn) return;
    const il = btn.dataset.il;
    if (!il) return;
    if (tumAcik) {{
      tumAcik = false;
      ILLER.forEach((x) => {{ if (x.il !== il && x.ilceler.length) acikIller.add(x.il); }});
      acikIller.delete(il);
    }} else {{
      if (acikIller.has(il)) acikIller.delete(il);
      else acikIller.add(il);
    }}
    ciz();
  }});

  harfBar.addEventListener("click", (e) => {{
    const btn = e.target.closest("[data-git-harf]");
    if (!btn) return;
    const target = liste.querySelector(`.il-kart[data-harf="${{CSS.escape(btn.dataset.gitHarf)}}"]`);
    if (!target) return;
    const sticky = document.querySelector(".idx-sticky");
    const offset = (sticky ? sticky.getBoundingClientRect().height : 120) + 10;
    const top = target.getBoundingClientRect().top + window.scrollY - offset;
    window.scrollTo({{ top: Math.max(0, top), behavior: "smooth" }});
  }});

  tumIlceBtn.addEventListener("click", () => {{
    tumAcik = !tumAcik;
    if (!tumAcik) acikIller.clear();
    ciz();
  }});

  window.addEventListener("scroll", () => {{
    yukariBtn.classList.toggle("gorunur", window.scrollY > 320);
  }}, {{ passive: true }});

  yukariBtn.addEventListener("click", () => {{
    window.scrollTo({{ top: 0, behavior: "smooth" }});
  }});

  ara.addEventListener("input", ciz);
  sir.addEventListener("change", ciz);
  ciz();
}})();
</script>
</body>
</html>
"""


def main():
    if not os.path.exists(YAKIT_YOL) or not os.path.exists(SARJ_YOL):
        print("HATA: istasyonlar_yakit.json veya istasyonlar_sarj.json bulunamadı.")
        return 1

    with open(YAKIT_YOL, encoding="utf-8") as f:
        yakit_list = json.load(f)
    with open(SARJ_YOL, encoding="utf-8") as f:
        sarj_list = json.load(f)

    tum = yakit_list + sarj_list
    tarih = time.strftime("%d.%m.%Y")
    os.makedirs(CIKTI_KLASOR, exist_ok=True)

    for fn in os.listdir(CIKTI_KLASOR):
        if fn.endswith(".html"):
            os.remove(os.path.join(CIKTI_KLASOR, fn))

    illere_gore = collections.defaultdict(list)
    for x in tum:
        il = tr_title(x.get("il") or "")
        if not il:
            continue
        x["_il"] = il
        x["_ic"] = ilce_temiz(x.get("ic") or "")
        illere_gore[il].append(x)

    il_ozetleri = []
    dizin_kompakt = []
    sitemap_urls = [
        f"{CANLI_KOK}/",
        f"{CANLI_KOK}/hakkinda.html",
        f"{CANLI_KOK}/rehberler/",
    ]
    toplam_ilce_sayfa = 0

    for il in sorted(illere_gore.keys(), key=tr_sort_key):
        il_kayitlar = illere_gore[il]
        il_slug = slug_parca(il)
        il_dosya = f"{il_slug}.html"

        ilceler_map = collections.defaultdict(list)
        for x in il_kayitlar:
            d = x["_ic"]
            if d:
                ilceler_map[d].append(x)

        ilce_meta = []
        kullanilan_slug = set()
        for ilce_ad in sorted(ilceler_map.keys(), key=tr_sort_key):
            base_slug = f"{il_slug}-{slug_parca(ilce_ad)}"
            s = base_slug
            say = 2
            while s in kullanilan_slug:
                s = f"{base_slug}-{say}"
                say += 1
            kullanilan_slug.add(s)
            ilce_dosya = f"{s}.html"
            d_list = ilceler_map[ilce_ad]
            d_yk = sum(1 for x in d_list if x.get("tur") != "sarj")
            d_sj = len(d_list) - d_yk
            ilce_meta.append([ilce_ad, ilce_dosya, d_yk, d_sj])

        if ilce_meta:
            chips_html = "".join(
                f'<a class="ilce-chip" href="./{html_esc(fn)}">{html_esc(ad)} <span>({yk + sj})</span></a>'
                for ad, fn, yk, sj in ilce_meta
            )
            ilce_serit_il = (
                f'<details class="ilce-kutusu">'
                f'<summary><span>📍 {html_esc(il)} İlçeleri ({len(ilce_meta)})</span><span>▾</span></summary>'
                f'<div class="ilce-strip">{chips_html}</div>'
                f'</details>'
            )
        else:
            ilce_serit_il = ""

        il_yk = sum(1 for x in il_kayitlar if x.get("tur") != "sarj")
        il_sj = len(il_kayitlar) - il_yk

        il_baslik = f"{il} Akaryakıt ve Şarj İstasyonları ({len(il_kayitlar)} İstasyon)"
        il_h1 = f"⛽ {il} Akaryakıt & Şarj İstasyonları"
        il_aciklama = (
            f"{ilde_eki(il)} bulunan {il_yk} akaryakıt istasyonu ve {il_sj} elektrikli araç şarj noktası; "
            f"marka, LPG, AC/DC ve konuma göre filtrele."
        )
        il_html = sayfa_html_uret(
            dosya_adi=il_dosya,
            baslik=il_baslik,
            alt_baslik=il_h1,
            aciklama=il_aciklama,
            geri_link="./index.html",
            geri_metin="← Tüm İller",
            ilce_serit_html=ilce_serit_il,
            ham_liste=il_kayitlar,
            il_ad=il,
            ilce_ad="",
            il_dosya=il_dosya,
            tarih=tarih,
            is_il=True,
        )
        atomik_yaz(os.path.join(CIKTI_KLASOR, il_dosya), il_html)
        sitemap_urls.append(f"{CANLI_KOK}/rehberler/{il_dosya}")

        for ilce_ad, ilce_dosya, d_yk, d_sj in ilce_meta:
            d_list = ilceler_map[ilce_ad]
            kardes_chips = "".join(
                f'<a class="ilce-chip{" aktif" if fn == ilce_dosya else ""}" href="./{html_esc(fn)}">{html_esc(ad)} <span>({yk + sj})</span></a>'
                for ad, fn, yk, sj in ilce_meta
            )
            ilce_serit_d = (
                f'<details class="ilce-kutusu">'
                f'<summary><span>📍 {html_esc(il)} · Diğer İlçeler ({len(ilce_meta)})</span><span>▾</span></summary>'
                f'<div class="ilce-strip">{kardes_chips}</div>'
                f'</details>'
            ) if len(ilce_meta) >= 2 else ""

            d_baslik = f"{ilce_ad} ({il}) Akaryakıt ve Şarj İstasyonları"
            d_h1 = f"⛽ {ilce_ad} · {il}"
            d_aciklama = (
                f"{il} {ilde_eki(ilce_ad)} {d_yk} akaryakıt istasyonu ve {d_sj} elektrikli şarj noktası; "
                f"haritada gör, filtrele ve yol tarifi al."
            )
            d_html = sayfa_html_uret(
                dosya_adi=ilce_dosya,
                baslik=d_baslik,
                alt_baslik=d_h1,
                aciklama=d_aciklama,
                geri_link=f"./{il_dosya}",
                geri_metin=f"← {il}",
                ilce_serit_html=ilce_serit_d,
                ham_liste=d_list,
                il_ad=il,
                ilce_ad=ilce_ad,
                il_dosya=il_dosya,
                tarih=tarih,
                is_il=False,
            )
            atomik_yaz(os.path.join(CIKTI_KLASOR, ilce_dosya), d_html)
            sitemap_urls.append(f"{CANLI_KOK}/rehberler/{ilce_dosya}")
            toplam_ilce_sayfa += 1

        il_ozetleri.append({
            "il": il,
            "dosya": il_dosya,
            "yk": il_yk,
            "sj": il_sj,
            "ilceler": ilce_meta,
        })
        dizin_kompakt.append([il, il_dosya, il_yk, il_sj, ilce_meta])

    atomik_yaz(
        DIZIN_JSON_YOL,
        json.dumps(dizin_kompakt, ensure_ascii=False, separators=(",", ":")),
    )

    atomik_yaz(
        os.path.join(CIKTI_KLASOR, "index.html"),
        dizin_html_uret(
            il_ozetleri,
            len(tum),
            len(yakit_list),
            len(sarj_list),
            toplam_ilce_sayfa,
            tarih,
        ),
    )

    bugun_iso = time.strftime("%Y-%m-%d")
    sm_satirlari = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in sitemap_urls:
        sm_satirlari.append(f"  <url><loc>{html_esc(u)}</loc><lastmod>{bugun_iso}</lastmod></url>")
    sm_satirlari.append("</urlset>\n")
    atomik_yaz(SITEMAP_YOL, "\n".join(sm_satirlari))
    atomik_yaz(ROBOTS_YOL, f"User-agent: *\nAllow: /\n\nSitemap: {CANLI_KOK}/sitemap.xml\n")

    boyut_mb = sum(
        os.path.getsize(os.path.join(CIKTI_KLASOR, f))
        for f in os.listdir(CIKTI_KLASOR)
        if os.path.isfile(os.path.join(CIKTI_KLASOR, f))
    ) / 1048576
    print(
        f"Sayfalar üretildi: {len(il_ozetleri)} il + {toplam_ilce_sayfa} ilçe + 1 dizin = "
        f"{len(il_ozetleri) + toplam_ilce_sayfa + 1} HTML ({boyut_mb:.2f} MB) | "
        f"dizin.json: {os.path.getsize(DIZIN_JSON_YOL):,} B | sitemap: {len(sitemap_urls)} URL"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
