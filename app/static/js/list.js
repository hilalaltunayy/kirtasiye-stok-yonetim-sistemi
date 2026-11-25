// Liste sayfaları: yazarken arama (debounce), sıralama, filtre ve sayfalama
// bağlantılarını sayfayı yenilemeden uygular. Sunucu aynı şablonun yalnızca tablo
// parçasını döndürür (X-Partial başlığı). JS kapalıysa bağlantılar normal çalışır.
import { applyFills, debounce } from "./core.js";

const section = document.querySelector("[data-list]");

if (section) {
  const results = section.querySelector("[data-list-results]");
  const form = section.querySelector("[data-list-form]");
  const input = section.querySelector("[data-list-search]");
  let controller = null;

  const load = async (url, { push = false } = {}) => {
    controller?.abort();
    controller = new AbortController();
    const wrap = results.querySelector(".table-wrap");
    wrap?.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(url, { headers: { "X-Partial": "1" }, signal: controller.signal });
      if (!response.ok) throw new Error(String(response.status));
      results.innerHTML = await response.text();   // sunucuda Jinja ile kaçışlanmış HTML
      applyFills(results);
      history[push ? "pushState" : "replaceState"]({}, "", url);
    } catch (error) {
      if (error.name !== "AbortError") window.location.href = url;   // yedek: tam sayfa
    } finally {
      results.querySelector(".table-wrap")?.removeAttribute("aria-busy");
    }
  };

  const urlFromForm = () => {
    const url = new URL(form.action, window.location.origin);
    const current = new URL(window.location.href);
    for (const [key, value] of new FormData(form)) if (value) url.searchParams.set(key, value);
    const status = current.searchParams.get("durum");
    const type = current.searchParams.get("tip");
    if (status) url.searchParams.set("durum", status);
    if (type) url.searchParams.set("tip", type);
    return url.toString();
  };

  input?.addEventListener("input", debounce(() => load(urlFromForm()), 280));
  form?.addEventListener("submit", (e) => { e.preventDefault(); load(urlFromForm()); });

  // Sıralama, filtre ve sayfa bağlantıları
  section.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-list-link]");
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    const url = new URL(link.href);
    // Arama kutusundaki güncel metni koru
    if (input) { if (input.value.trim()) url.searchParams.set("q", input.value.trim()); else url.searchParams.delete("q"); }
    section.querySelectorAll(".segmented a").forEach((a) => {
      if (a.closest(".segmented") === link.closest(".segmented")) a.setAttribute("aria-current", String(a === link));
    });
    load(url.toString(), { push: true });
  });

  window.addEventListener("popstate", () => window.location.reload());

  // Hızlı stok hareketinden sonra tabloyu tazele
  document.addEventListener("stok:hareket", () => load(window.location.href));
}
