# Proje Günlüğü

Kronolojik kayıt. Her girdi: tarih · aşama · yapılan · bulgu/hata · çözüm.

## 26.11.2026

**P0 — Kaynak belgeler.** `Dosyalar/` altında 10 dosya bulundu. `pdftotext -layout` ve docx XML çıkarımı ile okundu (orijinaller değiştirilmedi).
- `Web_Proje_Onerisi.pdf` (3 sayfa): teknoloji, sayfalar, 3 tablo, JSON API taahhütleri çıkarıldı → REQUIREMENTS.md §1.
- `proje_teslim_formu.pdf` ve `python 5.pdf` metin çıktıları byte-eşit; ikisi de Python dersi nihai rapor şablonu (OI-02).
- `python 1.docx` boş Python öneri şablonu, `python 3.docx` Python öneri yönergesi. Web'e uygulanmadı.
- `Python_Proje_Onerisi.*`: ayrı proje ("Satış Analizi ve Kritik Stok Raporlama Programı", CSV+pandas).

**P0 — Ortam.** Bkz. ENVIRONMENT.md. Bulgu: konsol kod sayfası 857, `locale` cp1254 → Türkçe karakter riski; BAT'larda `chcp 65001` + `PYTHONUTF8=1` kararı.

**P0 — Veri kaynağı.** Tableau Public resmi bağlantısından `sample_-_superstore.xls` indirildi (3.422.208 bayt, SHA-256 `5045ed4f…bbd`). İlk profil: Orders sayfası 10.194 satır × 21 sütun; Office Supplies 6.128 satır / 1.083 benzersiz Product ID; 15 Product ID birden fazla ada, 17 ad birden fazla ID'ye sahip; kaynakta `R�sum�` gibi bozuk karakterler mevcut; yapıştırıcı alt kategorisi yok.

**P1 — Planlama.** CLAUDE.md, REQUIREMENTS, ARCHITECTURE, PLAN, TASKS, DECISIONS (ADR-001…017), OPEN_ISSUES oluşturuldu. `pytest-playwright` eklentisi kaldırıldı (ADR-017).

**P0 düzeltme.** Kaynak adlarındaki `R�sum�` görüntüsü kaynak hatası değil, Windows konsol kod sayfası (857) kaynaklı görüntüleme sorunuydu: dosyada doğru `Résumé` (U+00E9) var. Önceki not düzeltildi.

**P2 — Veri.** `scripts/prepare_seed_data.py` yazıldı. Bulgu: seçilen 5 Product ID kaynakta iki farklı ürün adına bağlı (ör. `OFF-PA-10002377` hem "Xerox 1916" hem "Adams Telephone Message Book"). İlk sürüm ID başına en sık adı seçtiği için yanlış ürünü eşliyordu → seçim (ID, ad) çiftine çevrildi (`kaynak_ad_ipucu`). Aynı girdiyle iki çalıştırma MD5-eşit çıktı verdi.

**P2 — Gerçek hata.** İlk `manage.py seed` denemesi `InsufficientStockError` ile durdu: hareketler `(gün, ürün, tip)` ile sıralandığından aynı gün `CIKIS`, `GIRIS`'ten önce geldi. İş kuralı hatayı doğru yakaladı. Çözüm: güne göre kararlı sıralama + yükleyiciye bellek içi ön doğrulama (`validate_seed`) — hatalı seed artık yarım veri bırakmıyor. Sonuç: 6 kategori, 48 ürün, 964 hareket, 8 kritik/1 tükenmiş; `manage.py check` başarılı; `seed` ikinci kez çalıştırıldığında veri korundu.

**P2 — Şema.** `app/schema.sql` (3 tablo, görünüm, 2 değişmezlik trigger'ı, kısmi UNIQUE indeks). `tests/integration/test_schema.py`: 25 test geçti.

**P3 — Backend.** `database.py` (FK + WAL + BEGIN IMMEDIATE), `validators/forms.py`, servisler (kategori, ürün, stok, panel, arama), route'lar ve JSON API. Testler: unit 97, integration (şema 25 + servis 24 + route 38 + API 12). Eş zamanlılık testi: 20 thread × 1 adet çıkış, stok 10 → tam 10 başarı, 10 red, mutabakat tutarlı.
- Hata: test istemcisinde `response.charset` yok (Werkzeug 3) → `Content-Type` başlığı ile doğrulandı.

**P4 — Arayüz.** Tasarım token'ları (`tokens.css`), bileşen stilleri, Jinja şablonları, ES modülleri (core, app, list, dashboard, forms). Manrope/JetBrains Mono (OFL) ve Lucide (ISC) yerel. Tarayıcı incelemesinde bulunan ve düzeltilen gerçek hatalar:
- Masaüstünde menü düğmesi görünüyordu: `.btn { display: inline-flex }` daha sonra tanımlandığı için `.topbar__menu { display: none }` eziliyordu → seçici özgüllüğü artırıldı.
- Global arama ikonu metnin üstüne biniyordu (aynı özgüllük sorunu, `.input` padding'i) → `.gsearch .gsearch__input`.
- Stok çubukları boş görünüyordu: `<span>` satır içi öğe olduğu için `width` uygulanmıyordu → `display: block`.
- 1440 px'de ürün tablosu yatay kaydırma gerektiriyordu → kategori sütunu ürün adının altına alındı; kodlar `nowrap`.
- Fieldset varsayılan kenarlığı görünüyordu → sıfırlandı.
- Waitress şablonları önbelleğe aldığı için değişiklikler görünmedi → geliştirmede sunucu yeniden başlatılmalı (KNOWN_LIMITATIONS değil, bilinçli: debug kapalı).

**P5 — Arama.** "kagit" araması "Kâğıdı" kelimesini bulmuyordu (Türkçe ünsüz yumuşaması t→d). `search._soft_stem()` eklendi; ürün alan ağırlıkları yeniden dengelendi (ad 3 > kategori 1,5) ki ad eşleşmesi kategori eşleşmesinin önüne geçsin.
