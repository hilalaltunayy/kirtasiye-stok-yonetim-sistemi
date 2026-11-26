// İstemci tarafı form doğrulama (Türkçe mesajlar) ve stok hareketi önizlemesi.
// Not: Asıl doğrulama sunucudadır (app/validators/forms.py); bu katman kullanıcıya
// hatayı göndermeden önce, ilgili alanın yanında gösterir.
import { formatNumber, icon } from "./core.js";

const trDate = (iso) => iso.split("-").reverse().join(".");

const PRICE_RE = /^(\d{1,3}(\.\d{3})+|\d+)([.,]\d{1,2})?$/;

function messageFor(input) {
  const label = input.dataset.label || "Bu alan";
  const value = input.value.trim();
  if (input.required && !value) return input.tagName === "SELECT" ? `${label} seçin.` : `${label} zorunludur.`;
  if (!value) return "";
  if (input.dataset.kind === "price") {
    const clean = value.replace(/[₺\s]|TL/g, "");
    if (clean.startsWith("-")) return `${label} negatif olamaz.`;
    if (!PRICE_RE.test(clean)) return `${label} geçerli bir tutar olmalıdır (ör. 12,50).`;
  }
  if (input.type === "number") {
    if (!/^-?\d+$/.test(value)) return `${label} tam sayı olmalıdır.`;
    const n = Number(value);
    if (input.min !== "" && n < Number(input.min)) return n < 0 ? `${label} negatif olamaz.` : `${label} en az ${input.min} olmalıdır.`;
    if (input.max !== "" && n > Number(input.max)) return `${label} en fazla ${formatNumber(Number(input.max))} olabilir.`;
  }
  if (input.minLength > 0 && value.length < input.minLength) return `${label} en az ${input.minLength} karakter olmalıdır.`;
  if (input.pattern && !new RegExp(`^(?:${input.pattern})$`).test(value)) {
    return `${label} yalnızca harf, rakam ve tire içerebilir.`;
  }
  if (input.type === "date" && input.max && value > input.max) return `${label} ileri bir tarih olamaz.`;
  return "";
}

function showError(input, message) {
  const box = document.getElementById(`${input.name}-error`);
  if (message) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
  if (box) box.replaceChildren(...(message ? [icon("triangle-alert", "icon--sm"), message] : []));
}

function initValidation(form) {
  const fields = [...form.querySelectorAll("input[data-label], select[data-label], textarea[data-label]")];
  fields.forEach((input) => {
    input.addEventListener("blur", () => { if (input.value || input.hasAttribute("aria-invalid")) showError(input, messageFor(input)); });
    input.addEventListener("input", () => { if (input.hasAttribute("aria-invalid")) showError(input, messageFor(input)); });
  });
  form.addEventListener("submit", (e) => {
    let firstInvalid = null;
    for (const input of fields) {
      const message = messageFor(input);
      showError(input, message);
      if (message && !firstInvalid) firstInvalid = input;
    }
    if (form.dataset.movementForm !== undefined && !firstInvalid) firstInvalid = movementStockProblem(form);
    if (firstInvalid) { e.preventDefault(); firstInvalid.focus(); return; }
    lockSubmit(form, e.submitter);
  });
  form.querySelector("[data-form-alert]")?.focus();   // sunucu hatası varsa okunur
}

/** Çift tıklamayla aynı formun iki kez gönderilmesini önler (sunucu ayrıca form_token ile korur).
 *  Tıklanan düğmenin adı/değeri (ör. "Kaydet ve yeni ekle") devre dışı kalınca gönderilmeyeceği
 *  için gizli alan olarak eklenir. */
function lockSubmit(form, submitter) {
  if (submitter && submitter.name) {
    const hidden = document.createElement("input");
    hidden.type = "hidden";
    hidden.name = submitter.name;
    hidden.value = submitter.value;
    form.append(hidden);
  }
  form.querySelectorAll("button[type=submit]").forEach((b) => {
    b.disabled = true;
    b.setAttribute("aria-busy", "true");
  });
}

/* --- Stok hareketi formu: seçilen ürünün stoğu ve işlem sonrası değer --- */
function movementStockProblem(form) {
  const state = movementState(form);
  if (state && state.type === "CIKIS" && state.qty > state.current) {
    showError(form.elements.miktar, `Yetersiz stok: mevcut ${formatNumber(state.current)} adet.`);
    return form.elements.miktar;
  }
  const date = form.elements.islem_tarihi;
  if (state && state.lastDate && date.value && date.value < state.lastDate) {
    showError(date, `İşlem tarihi bu ürünün son hareket tarihinden (${trDate(state.lastDate)}) önce olamaz.`);
    return date;
  }
  return null;
}

function movementState(form) {
  const option = form.elements.urun_id.selectedOptions[0];
  if (!option || !option.value) return null;
  return {
    current: Number(option.dataset.stock),
    threshold: Number(option.dataset.threshold),
    qty: /^\d+$/.test(form.elements.miktar.value) ? Number(form.elements.miktar.value) : 0,
    type: form.elements.hareket_tipi.value,
    lastDate: option.dataset.lastDate || "",
  };
}

function initMovementPreview(form) {
  const preview = form.querySelector("[data-stock-preview]");
  const warning = form.querySelector("[data-stock-warning]");
  const update = () => {
    const state = movementState(form);
    // Tarih seçici, ürünün son hareket tarihinden önceki günleri sunmaz
    form.elements.islem_tarihi.min = (state && state.lastDate) || "2000-01-01";
    preview.hidden = !state;
    if (!state) { warning.hidden = true; return; }
    const after = state.type === "CIKIS" ? state.current - state.qty : state.current + state.qty;
    form.querySelector("[data-preview-current]").textContent = formatNumber(state.current);
    form.querySelector("[data-preview-threshold]").textContent = formatNumber(state.threshold);
    const afterNode = form.querySelector("[data-preview-after]");
    afterNode.textContent = after < 0 ? "Yetersiz" : formatNumber(after);
    afterNode.classList.toggle("is-danger", after < 0 || after === 0);
    afterNode.classList.toggle("is-warning", after > 0 && after <= state.threshold);
    if (after < 0) {
      warning.lastElementChild.textContent =
        `Yetersiz stok: mevcut ${formatNumber(state.current)} adet, en fazla ${formatNumber(state.current)} adet çıkış yapılabilir.`;
      warning.hidden = false;
    } else if (after <= state.threshold && state.type === "CIKIS") {
      warning.lastElementChild.textContent = "Bu çıkıştan sonra ürün kritik stok seviyesine düşecek.";
      warning.hidden = false;
    } else {
      warning.hidden = true;
    }
  };
  form.addEventListener("input", update);
  form.addEventListener("change", update);
  update();
}

document.querySelectorAll("form[data-validate]").forEach(initValidation);
document.querySelectorAll("form[data-movement-form]").forEach(initMovementPreview);
