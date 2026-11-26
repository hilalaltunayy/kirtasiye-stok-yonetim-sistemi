// Gösterge paneli: giriş/çıkış grafiği (kütüphanesiz SVG) ve canlı güncellemeler.
// Veriler /api/panel ve /api/kritik-stok uç noktalarından fetch ile alınır.
import { applyFills, el, fetchJSON, formatNumber, icon } from "./core.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const svgEl = (tag, attrs = {}) => {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
};

/** Eksen için "yuvarlak" üst sınır: 37 → 40, 412 → 500 */
function niceMax(value) {
  if (value <= 5) return 5;
  const magnitude = 10 ** Math.floor(Math.log10(value));
  const step = [1, 2, 2.5, 5, 10].map((s) => s * magnitude).find((s) => s * 4 >= value);
  return step * 4;
}

const shortDate = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("tr-TR", { day: "numeric", month: "short" });
};

export function renderFlowChart(container, series) {
  // Genişlik kapsayıcıdan alınır: mobilde yazılar küçülmez, yalnızca daha az etiket gösterilir
  const W = Math.max(300, Math.round(container.clientWidth || 720));
  const H = W < 520 ? 200 : 240;
  const labelEvery = W < 520 ? 10 : 5;
  const PAD = { top: 12, right: 8, bottom: 26, left: 34 };
  const innerW = W - PAD.left - PAD.right;
  const innerH = H - PAD.top - PAD.bottom;
  const max = niceMax(Math.max(1, ...series.flatMap((d) => [d.giris, d.cikis])));
  const slot = innerW / series.length;
  const barW = Math.max(2, Math.min(9, slot * 0.34));
  const y = (v) => PAD.top + innerH - (v / max) * innerH;

  const svg = svgEl("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, "aria-hidden": "true" });
  const grid = svgEl("g", { class: "grid" });
  for (let i = 0; i <= 4; i += 1) {
    const value = (max / 4) * i;
    grid.append(svgEl("line", { x1: PAD.left, x2: W - PAD.right, y1: y(value), y2: y(value) }));
    const label = svgEl("text", { x: PAD.left - 8, y: y(value) + 4, "text-anchor": "end" });
    label.textContent = formatNumber(value);
    grid.append(label);
  }
  svg.append(grid);

  const tip = document.querySelector(".chart-tip") || document.body.appendChild(el("div", { class: "chart-tip", hidden: true }));
  series.forEach((d, i) => {
    const cx = PAD.left + slot * i + slot / 2;
    const group = svgEl("g", { class: "day" });
    const bars = [["giris", "bar bar-in", cx - barW - 1], ["cikis", "bar bar-out", cx + 1]];
    for (const [key, cls, x] of bars) {
      const h = Math.max(d[key] ? 1.5 : 0, (d[key] / max) * innerH);
      const rect = svgEl("rect", { class: cls, x, y: PAD.top + innerH - h, width: barW, height: h, rx: Math.min(2, barW / 2) });
      rect.style.animationDelay = `${i * 12}ms`;
      group.append(rect);
    }
    // Görünmez geniş alan: fareyle gün üzerine gelince ipucu
    const hit = svgEl("rect", { x: PAD.left + slot * i, y: PAD.top, width: slot, height: innerH, fill: "transparent" });
    hit.addEventListener("mousemove", (e) => {
      tip.replaceChildren(el("strong", {}, shortDate(d.tarih)), el("br"),
        `Giriş: ${formatNumber(d.giris)} · Çıkış: ${formatNumber(d.cikis)}`);
      tip.hidden = false;
      tip.style.left = `${Math.min(e.clientX + 14, window.innerWidth - 200)}px`;
      tip.style.top = `${e.clientY + 14}px`;
    });
    hit.addEventListener("mouseleave", () => { tip.hidden = true; });
    group.append(hit);
    if (i % labelEvery === 0 || i === series.length - 1) {
      const label = svgEl("text", { x: cx, y: H - 6, "text-anchor": "middle" });
      label.textContent = shortDate(d.tarih);
      group.append(label);
    }
    svg.append(group);
  });
  container.replaceChildren(svg);
}

function renderCriticalList(data) {
  const list = document.querySelector("[data-critical-list]");
  if (!list) return;
  document.querySelector("[data-critical-total]").textContent = formatNumber(data.sayi);
  if (!data.urunler.length) {
    list.replaceChildren(el("li", { class: "empty" }, icon("circle-check"), el("p", {}, "Kritik seviyede ürün yok.")));
    return;
  }
  list.replaceChildren(...data.urunler.map((p, i) => {
    const item = el("li", { class: "critical__item" },
      el("div", {},
        el("a", { class: "critical__name", href: p.url, title: p.ad }, p.ad),
        el("span", { class: "critical__meta" },
          el("span", { class: "mono" }, p.urun_kodu),
          el("span", { class: `badge badge--${p.stok_durumu}` }, p.stok_durumu_etiket),
          el("span", { class: "critical__level" }, `${formatNumber(p.stok_miktari)} / eşik ${formatNumber(p.kritik_esik)}`))),
      el("button", { type: "button", class: "btn btn--sm",
        dataset: { quickMove: "", id: p.id, name: p.ad, type: "GIRIS", stock: p.stok_miktari } },
        icon("plus", "icon--sm"), "Stok gir"));
    item.style.animationDelay = `${i * 30}ms`;
    return item;
  }));
}

function renderMetrics(panel) {
  const m = panel.metrikler;
  const [lira, kurus] = m.stok_degeri.replace(" ₺", "").split(",");
  const hero = document.querySelector('[data-metric="stok_degeri"]');
  hero.replaceChildren(lira, el("small", {}, `,${kurus} ₺`));
  for (const key of ["urun_cesidi", "toplam_stok", "kritik_sayisi", "tukenen_sayisi"]) {
    const node = document.querySelector(`[data-metric="${key}"]`);
    if (node) node.textContent = formatNumber(m[key]);
  }
  document.querySelector("[data-flow-totals]").textContent =
    `${formatNumber(panel.akis_toplam.giris)} adet giriş · ${formatNumber(panel.akis_toplam.cikis)} adet çıkış`;
  const maxValue = Math.max(1, ...panel.kategori_dagilimi.map((c) => c.stok_degeri_kurus));
  const bars = document.querySelectorAll("[data-cat-bars] > li");
  panel.kategori_dagilimi.forEach((c, i) => {
    const row = bars[i];
    if (!row) return;
    row.querySelector(".catbar__name").textContent = c.ad;
    row.querySelector(".catbar__row .num").textContent = c.stok_degeri;
    row.querySelector(".catbar__fill").dataset.fill = ((c.stok_degeri_kurus / maxValue) * 100).toFixed(1);
  });
  applyFills();
}

const chart = document.querySelector("[data-flow-chart]");
const initial = JSON.parse(document.getElementById("panel-verisi")?.textContent || "{}");
let currentSeries = initial.gunluk_akis;
if (chart && currentSeries) {
  renderFlowChart(chart, currentSeries);
  let lastWidth = chart.clientWidth;
  new ResizeObserver(() => {
    if (Math.abs(chart.clientWidth - lastWidth) > 24) { lastWidth = chart.clientWidth; renderFlowChart(chart, currentSeries); }
  }).observe(chart);
}

// Kenar çubuğu her kritik stok sorgusunda olay yayar → liste de güncellenir
document.addEventListener("stok:kritik", (e) => renderCriticalList(e.detail));

// Hızlı stok hareketinden sonra tüm panel API'den tazelenir
document.addEventListener("stok:hareket", async () => {
  try {
    const panel = await fetchJSON("/api/panel");
    renderMetrics(panel);
    currentSeries = panel.gunluk_akis;
    renderFlowChart(chart, currentSeries);
  } catch { /* panel bir sonraki yenilemede güncellenir */ }
});
