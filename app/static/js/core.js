// Ortak yardımcılar. Kullanıcı verisi DOM'a yalnızca textContent ile yazılır (XSS önlemi).

export const csrfToken = () => document.body.dataset.csrf || "";

export const prefersReducedMotion = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Belirli bir süre yeni çağrı gelmezse fonksiyonu çalıştırır (arama kutuları için). */
export function debounce(fn, wait = 250) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), wait);
  };
}

/** JSON isteği. Hata durumunda sunucunun Türkçe mesajını taşıyan Error fırlatır. */
export async function fetchJSON(url, { method = "GET", body, signal } = {}) {
  const options = { method, signal, headers: { Accept: "application/json" } };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.headers["X-CSRF-Token"] = csrfToken();
    options.body = JSON.stringify(body);
  }
  const response = await fetch(url, options);
  let data = null;
  try { data = await response.json(); } catch { /* boş gövde */ }
  if (!response.ok) {
    const error = new Error((data && data.hata) || `İstek başarısız (${response.status})`);
    error.status = response.status;
    error.fields = (data && data.alanlar) || {};
    throw error;
  }
  return data;
}

/** Küçük DOM üretici: el("a", {class: "x", href: "/"}, "metin", childNode) */
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

export function icon(name, extra = "") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", `icon ${extra}`.trim());
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#i-${name}`);
  svg.append(use);
  return svg;
}

const numberFormat = new Intl.NumberFormat("tr-TR");
export const formatNumber = (n) => numberFormat.format(n);

/** Sağ altta bildirim gösterir. type: success | error | info */
export function toast(message, type = "success", { timeout = 6000 } = {}) {
  const region = document.querySelector("[data-toasts]");
  if (!region) return;
  const iconName = type === "success" ? "circle-check" : type === "error" ? "triangle-alert" : "info";
  const close = el("button", { type: "button", "aria-label": "Bildirimi kapat", dataset: { toastClose: "" } }, icon("x", "icon--sm"));
  const node = el("div", { class: `toast toast--${type}`, dataset: { toast: "" } },
    icon(iconName), el("p", { class: "toast__text" }, message), close);
  region.append(node);
  if (type !== "error") scheduleToastRemoval(node, timeout);
}

export function scheduleToastRemoval(node, timeout = 6000) {
  setTimeout(() => removeToast(node), timeout);
}

export function removeToast(node) {
  if (!node.isConnected) return;
  node.classList.add("is-leaving");
  setTimeout(() => node.remove(), prefersReducedMotion() ? 0 : 220);
}

/** Dolgu çubuklarının genişliğini data-fill (%) değerinden uygular. */
export function applyFills(root = document) {
  requestAnimationFrame(() => {
    root.querySelectorAll("[data-fill]").forEach((bar) => {
      const value = Math.max(0, Math.min(100, parseFloat(bar.dataset.fill) || 0));
      bar.style.width = `${value}%`;
    });
  });
}

/** <dialog> kapatma animasyonu, ardından close(). */
export function closeDialog(dialog, returnValue = "") {
  if (!dialog.open) return;
  dialog.classList.add("is-closing");
  setTimeout(() => {
    dialog.classList.remove("is-closing");
    dialog.close(returnValue);
  }, prefersReducedMotion() ? 0 : 130);
}
