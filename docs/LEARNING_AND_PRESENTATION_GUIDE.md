# Öğrenme ve Sunum Hazırlık Rehberi

Amaç: projeyi sunumda kendi cümlelerinle anlatabilmek, kod üzerinde soru geldiğinde ilgili dosyayı açıp gösterebilmek ve kendi katkını gerçekten yapmak. Bu projenin kodu yapay zekâ desteğiyle yazıldı (`docs/AI_ASSISTANCE.md`); sözlü savunmada kodu anlamış olman beklenir.

## 1. Temel sorular ve kısa yanıtlar

**HTML ve CSS nerede kullanıldı?**
`app/templates/*.html` sayfaların iskeletidir: `<header>`, `<nav>`, `<main>`, `<section>`, etiketli formlar (`<label for>`), tablolar. CSS `app/static/css/` altında: `tokens.css` renk/boşluk/yazı değişkenlerini (custom properties) tanımlar, `app.css` bunları kullanır. Yerleşim Grid (`.dash`, `.form-grid`) ve Flexbox (`.topbar`, `.toolbar`) ile; mobil uyum `@media` sorgularıyla (≤720 px'de tablolar karta dönüşür).

**JavaScript ne işe yarıyor?**
Sayfa yenilenmeden çalışan her şey: yazarken arama (`list.js`, debounce), form hatalarını gönderim öncesi gösterme (`forms.js`), silme onay penceresi ve hızlı stok hareketi (`app.js`), grafiğin çizilmesi ve kritik listenin güncellenmesi (`dashboard.js`). JS kapalıyken de formlar çalışır; JS yalnızca deneyimi iyileştirir.

**Flask nasıl çalışıyor?**
`run.py` → `create_app()` (`app/__init__.py`) uygulamayı kurar ve blueprint'leri kaydeder. Bir URL'ye istek gelince eşleşen fonksiyon çalışır: ör. `@bp.route("/yeni", methods=["GET", "POST"])` (`app/routes/products.py`). GET formu gösterir, POST veriyi doğrular, kaydeder ve başka sayfaya yönlendirir (Post/Redirect/Get).

**Jinja2 nedir?**
HTML içine Python verisi yerleştiren şablon dili. `{% extends "base.html" %}` ile tüm sayfalar aynı menü/üst çubuğu kullanır; `{% block content %}` sayfaya özel kısımdır; `{{ urun.ad }}` değer basar ve özel karakterleri otomatik kaçışlar (XSS koruması); `_macros.html` tekrar eden parçalar (rozet, sıralama başlığı) içindir.

**SQLite neden tercih edildi?**
Kurulum gerektirmeyen, tek dosyalık (`instance/stok.db`) ilişkisel veritabanı; küçük işletme ve tek kullanıcı için yeterli. Python'da yerleşik `sqlite3` modülüyle kullanılır; öneride de taahhüt edildi.

**Tablolar arasındaki ilişkiler nelerdir?**
`kategoriler` 1 — N `urunler` 1 — N `stok_hareketleri`. Bir kategoride çok ürün, bir üründe çok hareket olur; her ürün tam bir kategoriye, her hareket tam bir ürüne aittir (`docs/diagrams/rendered/ERD.png`).

**Primary Key ve Foreign Key nedir?**
PK bir satırı benzersiz tanımlar (`urunler.id`). FK başka tablonun PK'sına işaret eder (`urunler.kategori_id → kategoriler.id`). SQLite'ta FK denetimi varsayılan kapalıdır; `app/database.py` her bağlantıda `PRAGMA foreign_keys = ON` çalıştırır. `ON DELETE RESTRICT` sayesinde ürünü olan kategori silinemez.

**CRUD işlemleri nasıl gerçekleşiyor?**
Create/Read/Update/Delete → `app/services/product_service.py` ve `category_service.py` içindeki `INSERT/SELECT/UPDATE/DELETE` sorguları; hepsi `?` parametreli (SQL injection'a karşı). Geçmişi olan ürün silinmez, `aktif = 0` ile arşivlenir (hareket geçmişi kaybolmasın diye).

**JSON API ne işe yarıyor?**
Sayfayı yeniden yüklemeden veri almak/göndermek için. `GET /api/kritik-stok` kritik ürünleri JSON döndürür; `app.js` bunu `fetch` ile alır ve sol alttaki uyarıyı, paneldeki listeyi DOM üzerinden günceller (öneride taahhüt edilen "dinamik işlev"). `POST /api/stok-hareketleri` hızlı stok girişinde kullanılır.

**Kritik stok nasıl hesaplanıyor?**
`stok_miktari <= kritik_esik` olan aktif ürün kritiktir; stok 0 ise "Tükendi" (tükenenler de kritik sayıma girer). Tanım tek yerde: `v_urun_durum` görünümü (`app/schema.sql`) ve `product_service.critical_products`.

**Transaction neden gerekli?**
Stok hareketi iki yazma işidir: ürünün stoğunu değiştirmek ve hareket satırı eklemek. Biri başarılı diğeri başarısız olursa stok ile geçmiş uyuşmaz. `database.transaction()` ikisini tek bloğa alır: hata olursa ROLLBACK, ikisi de geri alınır. `BEGIN IMMEDIATE` iki kullanıcının aynı anda son ürünü satmasını da engeller.

**Veri seti nasıl kullanıldı?**
Tableau "Sample - Superstore" verisinin Office Supplies kategorisinden 48 ürün seçildi, adları Türkçeleştirildi, alt kategoriler 6 kategoriye eşlendi. Fiyat (₺), stok, eşik ve hareketler **sentetik**tir (`scripts/prepare_seed_data.py`, sabit tohum). Ayrıntı: `docs/DATA_SOURCE.md`, `docs/DATA_TRANSFORMATION.md`.

**Testler nasıl gerçekleştirildi?**
`pytest` ile üç katman: unit (tek fonksiyon, ör. fiyat dönüşümü), integration (veritabanı + servis + HTTP), E2E (Playwright gerçek Chromium açar, tıklar, yazar). Her test geçici veritabanı kullanır. `TEST_ET.bat` hepsini çalıştırır; sonuçlar `docs/TEST_REPORT.md`.

## 2. Muhtemel öğretim elemanı soruları ve gösterilecek kod
| Soru | Açılacak yer | Söylenecek |
|---|---|---|
| Negatif stok nasıl engelleniyor? | `stock_service.insert_movement` | `UPDATE … WHERE stok_miktari >= ?` — yetmezse hiçbir satır değişmez; ayrıca şemada `CHECK (stok_miktari >= 0)` |
| Fiyat neden kuruş? | `validators/forms.py parse_price` | 0,1 + 0,2 ondalık hatası olmasın; 12,50 → 1250 |
| Kategori neden ürün tablosunda isim olarak yok? | `schema.sql` | Normalizasyon: isim tek yerde; FK ile bağlanır |
| "kagit" yazınca "Kâğıt" nasıl bulunuyor? | `services/search.py normalize` | Türkçe küçük harf + aksan katlama |
| Form hatası nerede kontrol ediliyor? | `forms.js` ve `validators/forms.py` | İkisi de; asıl güvence sunucu |
| Aynı formu iki kez gönderirsem? | `security.py consume_form_token` | Tek kullanımlık token; ikinci gönderim kaydedilmez |
| Hareket neden silinemiyor? | `schema.sql` trigger'ları | Denetim izi; düzeltme ters hareketle |
| JS kapalıysa ne olur? | Herhangi bir liste sayfası | Formlar ve aramalar normal GET/POST ile çalışır |

## 3. Okuma sırası (yaklaşık 4–6 saat)
1. `app/__init__.py` → 2. `app/schema.sql`, `app/database.py` → 3. `app/validators/forms.py` → 4. `app/services/stock_service.py` → 5. `app/routes/products.py` → 6. `app/templates/base.html`, `products/list.html` → 7. `app/static/css/tokens.css` → 8. `app/static/js/forms.js`, `app.js` → 9. `app/services/search.py` → 10. `tests/integration/test_services.py`.

## 4. Uygulamalı görevler (kendi katkın için)
Her görevde: önce testi yaz/çalıştır → kodu değiştir → `TEST_ET.bat --hizli` → `docs/PROJECT_LOG.md`'ye kendi adınla not → commit.
1. **Ürün adlarını gözden geçir:** `data/seed/urun_secimi.csv` çevirilerini kontrol et, `python scripts/prepare_seed_data.py` çalıştır.
2. **"Fazla stok" filtresi:** stok > eşik × 5 (`product_service.STATUS_FILTERS`, ürün listesindeki segment, bir integration testi).
3. **Ürün sayfasında son 5 hareket:** `routes/products.py edit` + şablon.
4. **CSV dışa aktarma:** `/urunler.csv` route'u; Excel için UTF-8 BOM'lu.
5. **Yeni test:** kritik eşiği 0 olan ürün 1'den 0'a düştüğünde panelde "Tükendi" görünür.
6. **Renk denemesi:** `tokens.css`'te vurgu rengini değiştir, kontrastı `docs/DESIGN_SYSTEM.md` yöntemiyle hesapla.

## 5. Sunum akışı önerisi (8–10 dakika)
1. Problem (defterle stok takibi) ve kırtasiye senaryosu — 1 dk
2. Canlı demo: panel → ürün ekle → stok çıkışı (yetersiz stok uyarısını göster) → kritik listede "Stok gir" → arama "kagit" — 4 dk
3. Veritabanı: ERD, PK/FK, transaction — 2 dk
4. Testler ve karşılaşılan gerçek hatalardan biri (ör. çift gönderim) — 1 dk
5. Sınırlılıklar, yapay zekâ kullanım beyanı ve kendi katkın — 1 dk

## 6. Faydalı komutlar
```powershell
.venv\Scripts\python -m pytest tests\unit -q
.venv\Scripts\python -m pytest -k stok -q
.venv\Scripts\python manage.py check
git log --oneline
```
