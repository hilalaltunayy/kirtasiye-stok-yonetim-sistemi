// Tüm sayfalarda çalışan arayüz davranışları:
// menü, bildirimler, silme onayı, global arama, kritik stok göstergesi, hızlı stok hareketi.
import {
  applyFills, closeDialog, debounce, el, fetchJSON, formatNumber, icon, removeToast,
  scheduleToastRemoval, toast,
} from "./core.js";

/* --- Mobil menü --------------------------------------------------------- */
function initMenu() {
  const toggle = document.querySelector("[data-menu-toggle]");
  const sidebar = document.getElementById("kenar-cubugu");
  if (!toggle || !sidebar) return;
  let backdrop = null;
  const setOpen = (open) => {
    sidebar.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    if (open) {
      backdrop = el("div", { class: "sidebar-backdrop" });
      backdrop.addEventListener("click", () => setOpen(false));
      document.body.append(backdrop);
      sidebar.querySelector("a")?.focus();
    } else {
      backdrop?.remove();
      backdrop = null;
    }
  };
  toggle.addEventListener("click", () => setOpen(!sidebar.classList.contains("is-open")));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && sidebar.classList.contains("is-open")) { setOpen(false); toggle.focus(); }
  });
}

/* --- Sunucudan gelen flash bildirimleri --------------------------------- */
function initToasts() {
  document.querySelectorAll("[data-toast]").forEach((node) => {
    if (!node.classList.contains("toast--error")) scheduleToastRemoval(node, 6000);
  });
  document.addEventListener("click", (e) => {
    const button = e.target.closest("[data-toast-close]");
    if (button) removeToast(button.closest("[data-toast]"));
  });
}

/* --- Silme/arşivleme onayı (data-confirm formları) ---------------------- */
function initConfirm() {
  const dialog = document.getElementById("onay-diyalogu");
  if (!dialog) return;
  let pendingForm = null;
  const okButton = dialog.querySelector("[data-confirm-ok]");

  document.addEventListener("submit", (e) => {
    const form = e.target.closest("form[data-confirm]");
    if (!form || form.dataset.confirmed === "1") return;
    e.preventDefault();
    pendingForm = form;
    dialog.querySelector("[data-confirm-title]").textContent = form.dataset.confirmTitle;
    dialog.querySelector("[data-confirm-message]").textContent = form.dataset.confirmMessage;
    okButton.textContent = form.dataset.confirmLabel || "Onayla";
    const danger = form.dataset.confirmVariant !== "primary";
    okButton.className = `btn ${danger ? "btn--danger" : "btn--primary"}`;
    dialog.querySelector("[data-confirm-icon]").classList.toggle("modal__icon--accent", !danger);
    dialog.showModal();
    dialog.querySelector("[data-confirm-cancel]").focus();   // güvenli seçenek odakta
  });
  okButton.addEventListener("click", () => {
    if (!pendingForm) return;
    pendingForm.dataset.confirmed = "1";
    okButton.disabled = true;
    pendingForm.requestSubmit();
  });
  dialog.querySelector("[data-confirm-cancel]").addEventListener("click", () => closeDialog(dialog));
  dialog.addEventListener("close", () => { okButton.disabled = false; pendingForm = null; });
}

/* --- Global arama (Ctrl+K) ---------------------------------------------- */
function initGlobalSearch() {
  const form = document.querySelector("[data-global-search]");
  if (!form) return;
  const input = form.querySelector("input");
  const panel = form.querySelector(".gsearch__panel");
  let controller = null;
  let activeIndex = -1;

  const options = () => [...panel.querySelectorAll("[role=option]")];
  const setOpen = (open) => {
    panel.hidden = !open;
    input.setAttribute("aria-expanded", String(open));
    if (!open) { activeIndex = -1; input.removeAttribute("aria-activedescendant"); }
  };
  const highlight = (index) => {
    const items = options();
    if (!items.length) return;
    activeIndex = (index + items.length) % items.length;
    items.forEach((item, i) => item.setAttribute("aria-selected", String(i === activeIndex)));
    input.setAttribute("aria-activedescendant", items[activeIndex].id);
    items[activeIndex].scrollIntoView({ block: "nearest" });
  };

  const group = (title, rows) => rows.length
    ? el("div", { class: "gsearch__group", role: "group", "aria-label": title },
        el("div", { class: "gsearch__group-title eyebrow" }, title), rows)
    : null;
  const option = (id, href, iconName, title, meta, trailing) =>
    el("a", { class: "gsearch__item", role: "option", id, href, "aria-selected": "false" },
      icon(iconName), el("span", { class: "gsearch__item-main" },
        el("span", { class: "gsearch__item-title" }, title), el("span", { class: "gsearch__item-meta" }, meta)),
      trailing || null);

  const render = (data) => {
    panel.replaceChildren();
    const products = data.urunler.map((p, i) => option(`gs-u-${i}`, p.url, "package", p.ad,
      `${p.urun_kodu} · ${p.kategori} · ${p.birim_fiyat}`,
      el("span", { class: `badge badge--${p.stok_durumu}` }, `${formatNumber(p.stok_miktari)} adet`)));
    const categories = data.kategoriler.map((c, i) => option(`gs-k-${i}`, c.url, "tags", c.ad,
      `${c.urun_sayisi} aktif ürün`));
    const movements = data.hareketler.map((m, i) => option(`gs-h-${i}`, m.url,
      m.hareket_tipi === "CIKIS" ? "arrow-up-from-line" : "arrow-down-to-line",
      `${m.hareket_etiket}: ${m.urun_adi}`, `${m.islem_tarihi_tr} · ${formatNumber(m.miktar)} adet`));
    const groups = [group("Ürünler", products), group("Kategoriler", categories), group("Stok hareketleri", movements)]
      .filter(Boolean);
    if (!groups.length) {
      panel.append(el("div", { class: "gsearch__empty", role: "option", "aria-disabled": "true", id: "gs-bos" },
        `“${data.sorgu}” için sonuç bulunamadı.`));
    } else {
      panel.append(...groups);
    }
    setOpen(true);
  };

  const search = debounce(async () => {
    const query = input.value.trim();
    controller?.abort();
    if (!query) { setOpen(false); return; }
    controller = new AbortController();
    try {
      render(await fetchJSON(`/api/arama?q=${encodeURIComponent(query)}`, { signal: controller.signal }));
    } catch (error) {
      if (error.name !== "AbortError") toast(error.message, "error");
    }
  }, 220);

  input.addEventListener("input", search);
  input.addEventListener("focus", () => { if (input.value.trim() && panel.childElementCount) setOpen(true); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); highlight(activeIndex + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); highlight(activeIndex - 1); }
    else if (e.key === "Escape") { setOpen(false); }
    else if (e.key === "Enter" && activeIndex >= 0) { e.preventDefault(); options()[activeIndex].click(); }
  });
  document.addEventListener("click", (e) => { if (!form.contains(e.target)) setOpen(false); });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); input.focus(); input.select(); }
  });
}

/* --- Kritik stok göstergesi (JSON API + DOM güncellemesi) ---------------- */
export async function refreshCriticalChip() {
  const chip = document.querySelector("[data-critical-chip]");
  if (!chip) return null;
  try {
    const data = await fetchJSON("/api/kritik-stok");
    chip.querySelector("[data-critical-count]").textContent = formatNumber(data.sayi);
    chip.querySelector("[data-critical-text]").textContent = data.sayi ? "ürün kritik stokta" : "kritik ürün yok";
    chip.classList.toggle("alert-chip--ok", data.sayi === 0);
    const svg = chip.querySelector("svg.icon");
    svg.replaceWith(icon(data.sayi ? "triangle-alert" : "circle-check"));
    document.dispatchEvent(new CustomEvent("stok:kritik", { detail: data }));
    return data;
  } catch {
    return null;   // ağ hatası: mevcut değer korunur
  }
}

/* --- Hızlı stok hareketi (POST /api/stok-hareketleri) -------------------- */
function initQuickMovement() {
  const dialog = document.getElementById("hizli-hareket");
  if (!dialog) return;
  const form = dialog.querySelector("[data-quick-form]");
  const qty = form.elements.miktar;
  const error = dialog.querySelector("#hizli-miktar-error");
  const submit = dialog.querySelector("[data-quick-submit]");
  let opener = null;

  const showError = (message) => {
    error.replaceChildren(...(message ? [icon("triangle-alert", "icon--sm"), message] : []));
    qty.toggleAttribute("aria-invalid", Boolean(message));
  };

  document.addEventListener("click", (e) => {
    const button = e.target.closest("[data-quick-move]");
    if (!button) return;
    opener = button;
    form.reset();
    showError("");
    form.elements.urun_id.value = button.dataset.id;
    form.querySelector(`input[name=hareket_tipi][value=${button.dataset.type || "GIRIS"}]`).checked = true;
    const stock = button.dataset.stock;
    dialog.querySelector("[data-quick-product]").textContent =
      button.dataset.name + (stock !== undefined ? ` · mevcut stok ${formatNumber(stock)}` : "");
    dialog.showModal();
    qty.focus();
  });

  dialog.querySelector("[data-quick-cancel]").addEventListener("click", () => closeDialog(dialog));
  dialog.addEventListener("close", () => opener?.focus());

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const value = qty.value.trim();
    if (!/^\d+$/.test(value) || Number(value) < 1) { showError("Miktar 1 veya daha büyük bir tam sayı olmalıdır."); qty.focus(); return; }
    submit.disabled = true;
    try {
      const result = await fetchJSON("/api/stok-hareketleri", {
        method: "POST",
        body: {
          urun_id: form.elements.urun_id.value,
          hareket_tipi: form.elements.hareket_tipi.value,
          miktar: value,
          aciklama: form.elements.aciklama.value,
        },
      });
      closeDialog(dialog);
      toast(result.mesaj, "success");
      await refreshCriticalChip();
      document.dispatchEvent(new CustomEvent("stok:hareket", { detail: result }));
    } catch (err) {
      showError(err.fields?.miktar || err.message);
      qty.focus();
    } finally {
      submit.disabled = false;
    }
  });
}

initMenu();
initToasts();
initConfirm();
initGlobalSearch();
initQuickMovement();
applyFills();
setInterval(refreshCriticalChip, 60_000);   // başka sekmede yapılan değişiklikler için
document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshCriticalChip(); });
