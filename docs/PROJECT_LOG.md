# Proje Günlüğü

Kronolojik kayıt. Her girdi: tarih · aşama · yapılan · bulgu/hata · çözüm.

## 26.11.2026

**P0 — Kaynak belgeler.** `Dosyalar/` altında 10 dosya bulundu. `pdftotext -layout` ve docx XML çıkarımı ile okundu (orijinaller değiştirilmedi).
- `Web_Proje_Onerisi.pdf` (3 sayfa): teknoloji, sayfalar, 3 tablo, JSON API taahhütleri çıkarıldı → REQUIREMENTS.md §1.
- `proje_teslim_formu.pdf` ve `python 5.pdf` metin çıktıları byte-eşit; ikisi de Python dersi nihai rapor şablonu (OI-02).
- `python 1.docx` boş Python öneri şablonu, `python 3.docx` Python öneri yönergesi. Web'e uygulanmadı.
- `Python_Proje_Onerisi.*`: ayrı proje ("Satış Analizi ve Kritik Stok Raporlama Programı", CSV+pandas).

**P0 — Ortam.** Bkz. ENVIRONMENT.md. Bulgu: konsol kod sayfası 857, `locale` cp1254 → Türkçe karakter riski; BAT'larda `chcp 65001` + `PYTHONUTF8=1` kararı.

**P0 — Veri kaynağı.** Tableau Public resmi bağlantısından `sample_-_superstore.xls` indirildi (3.422.208 bayt, SHA-256 `5045ed4f…bbd`). İlk profil: Orders sayfası 10.194 satır × 21 sütun; Office Supplies 6.128 satır / 1.083 benzersiz Product ID; 15 Product ID birden fazla ada, 17 ad birden fazla ID'ye sahip; kaynakta `R?sum?` (konsolda U+FFFD olarak görünen) gibi bozuk karakterler mevcut; yapıştırıcı alt kategorisi yok.

**P1 — Planlama.** CLAUDE.md, REQUIREMENTS, ARCHITECTURE, PLAN, TASKS, DECISIONS (ADR-001…017), OPEN_ISSUES oluşturuldu. `pytest-playwright` eklentisi kaldırıldı (ADR-017).

**P0 düzeltme.** Kaynak adlarındaki `R?sum?` (konsolda U+FFFD olarak görünen) görüntüsü kaynak hatası değil, Windows konsol kod sayfası (857) kaynaklı görüntüleme sorunuydu: dosyada doğru `Résumé` (U+00E9) var. Önceki not düzeltildi.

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

**P6 — Testler.** Playwright E2E (eklentisiz, canlı sunucu thread'i + geçici DB), axe-core 4.14.1, mojibake denetimi (`scripts/check_encoding.py`). Gerçek bulgular:
- axe `scrollable-region-focusable` (serious): kaydırılabilir tablo alanı klavyeyle odaklanamıyordu → `.table-wrap` için `role="region"`, `aria-label`, `tabindex="0"`.
- axe `color-contrast`: ihlaller giriş animasyonu (opacity) sürerken ölçülmüştü; `reduced_motion` ile yeniden ölçüldüğünde ihlal kalmadı. Token kontrastları ayrıca hesaplandı (DESIGN_SYSTEM).
- Test varsayımı hatası: "zarf" araması 4 değil 9 sonuç döndürdü — kategori ("Etiket ve Zarflar") eşleşmesi doğru davranış; test, ad eşleşmelerinin önce sıralandığını doğrulayacak şekilde düzeltildi.
- Araç kaynaklı: dosya yazma katmanı `\u` kaçış dizilerini gerçek karaktere çevirdi; kaynakta U+FFFD oluştu ve yeni denetim betiği bunu yakaladı → `chr(0xFFFD)` kullanıldı.
- Tek seferlik E2E teardown hatası: sayfa değişirken iptal edilen istek (`net::ERR_ABORTED`) hata sayılıyordu → iptaller hariç tutuldu; tam paket iki kez daha temiz geçti.
- Coverage: `app/` %95 (dal kapsamı dahil).

**P7 — Görsel denetim.** 5 viewport × 6 sayfa ekran görüntüsü (`docs/screenshots/`). Düzeltilenler: mobilde grafik okunamayacak kadar küçülüyordu (sabit viewBox) → genişlik kapsayıcıdan ölçülüyor, ResizeObserver ile yeniden çiziliyor; 768–1100 px'de tablolar kaydırma gerektiriyordu → ikincil sütunlar (`col-opt`) gizlendi; 1366 px'de panel tablosu 22 px taşıyordu → düzeltildi ve responsive teste "tablo yatay kaydırma yok" kontrolü eklendi; tam sayfa görüntüde `background-attachment: fixed` alt kısmı siyah bırakıyordu → kaldırıldı.

**P8 — Kurulum ve belgeler.** KURULUM/BASLAT/TEST_ET.bat (CRLF, UTF-8, `chcp 65001`, `%~dp0`). Temiz klon (`…\Kurulum Testi Ğüşİ\stok yonetim`) üzerinde: kurulum 21 sn, yeniden kurulumda veri korundu, port çakışmasında 5061'e geçildi, `TEST_ET.bat --hizli` 197 geçti, `TEST_ET.bat` 225 geçti. Gerçek hata: `TEST_ET.bat`'ta parantezli blok içindeki `echo … (--hizli).` satırı bloğu erken kapatıyordu → etiketlerle yeniden yazıldı. Belgeler: README, DESIGN_SYSTEM, API, TEST_REPORT, KNOWN_LIMITATIONS, USER_GUIDE, LEARNING_GUIDE, AI_ASSISTANCE, REQUIREMENTS_TRACEABILITY, UML ve sequence diyagramları. Belgede doğrulanmamış bir iddia ("defterler" araması) elle denendi, yanlış çıktı ve düzeltildi.

**Gizlilik.** İlk commit'lerde kaynak klasör adı (kişi adı içeriyor) ve Windows kullanıcı adı belgelerde geçiyordu. Uzak depoya hiçbir şey gönderilmeden önce dosyalar düzeltildi ve yerel geçmiş `git filter-branch` ile yeniden yazıldı (push öncesi, tek seferlik).

**P9 — GitHub.** Private depo `kirtasiye-stok-yonetim-sistemi` oluşturuldu, `main` gönderildi. GitHub Actions çalışması 45720451545: Unit+Integration (Python 3.11) başarılı, (Python 3.13) başarılı, E2E (Playwright Chromium, Ubuntu) başarılı. Depo public yapılmadı (OPEN_ISSUES kontrol listesi).

## 26.11.2026 — Final kalite denetimi (`release/final-quality-audit`)
**Başlangıç.** `main` 2a5dc4c, 225 test geçiyor. Kullanıcı DB'si salt-okunur denetlendi ve SQLite backup API ile yedeklendi (`instance/yedekler/`). Ayrıntı: `docs/audit/BASELINE_REPORT.md`.
**Kaynak belgeler.** Web önerisinin `.doc`, `.docx`, `.pdf` sürümleri karşılaştırıldı: içerik aynı. Web dersine ait yönerge/şablon/rubrik yok → `docs/ACADEMIC_COMPLIANCE.md` bunları NOT VERIFIED olarak kaydetti.
**Bulgular.** D-01…D-11 (`docs/audit/AUDIT_REPORT.md`). Hepsi önce testle yeniden üretildi, sonra düzeltildi.
**Çıktılar.** 6 diyagram (Mermaid → SVG/PNG), kısa rapor (kapak + 2 sayfa), ayrıntılı rapor (12 sayfa), başlangıç rehberi (4 sayfa), teslim ZIP'i.
**Doğrulama.** 275/275 test; ZIP temiz klasörde Z1–Z10 adımlarının tamamı geçti.

## 26.11.2026 — RC2 (`release/rc2`)
**Başlangıç.** `main` 1ba074a, etiket v1.0.0-rc.1; RC1 ZIP korundu. Kullanıcı DB'si `[6, 49, 967]`, integrity ok. CSV SHA-256 değerleri `docs/audit/csv_sha256_baseline.txt`.
**Excel.** Kullanıcının bildirdiği sorun (Excel'de bozuk Türkçe, tek sütun) Excel'in bölgesel yorumundan kaynaklanıyor; CSV'ler geçerli UTF-8. CSV'ler değiştirilmedi, `Ornek_Isletme_Verileri.xlsx` üretildi (ADR-021). Test yazarken öğrenilen: Excel boş metni `None`, `34.0`'ı `34` olarak saklar.
**Diyagramlar.** `htmlLabels` kapatıldı (0 `foreignObject`), PNG ≥2600 px. Modül diyagramındaki küme kenarı yanlışlıkla `dashboard.py → validators` bağımlılığı gösteriyordu → kenarlar gerçek import satırlarından yeniden yazıldı. Sequence diyagramı ikiye bölündü (yazı ~2 kat büyük). Word PDF dışa aktarımının görselleri 200 dpi'ye indirdiği ölçüldü; `doNotAutoCompressPictures` ve "yüksek kalite" ayarı DOCX'i korudu ama PDF'yi değiştirmedi → diyagram kitapçığı Chromium ile vektörel (ADR-022).
**Gerçek hata (D-12).** Sunum ekran görüntülerinde Ctrl+K arama panelinin arkasındaki sayfa metni sonuçların üzerinde okunuyordu: panel, `backdrop-filter` kullanan üst çubuğun içinde olduğu için bulanıklık uygulanmıyor, %72 saydam zemin kalıyordu. Regresyon testi (alfa ≥ 0,95) önce başarısız oldu, panel opak yapıldı, test geçti.
**Sunum.** 15 slayt, 217 düzenlenebilir metin şekli, 5 ekran görüntüsü, tümünde konuşmacı notu. İlk görsel denetimde 7 taşma/çakışma bulundu ve düzeltildi. Demo rehberindeki adımlar `test_presentation_demo_flow_as_documented` ile otomatik doğrulandı (test beklentisindeki bir yazım hatası düzeltildi: doğru zincir 4 → 14).
**Lisans.** Tableau Public örnek veri sayfası ve bağlı Salesforce site şartları uygulama içi tarayıcıyla okundu: açık lisans yok, izinsiz içerik kullanımı kısıtlı → NOT VERIFIED; public dağıtım yapılmamalı (DATA_SOURCE.md).
**CI (D-16).** GitHub Actions'taki Python 3.10 işi, sabitlenmiş `coverage 7.17.5` 3.10'u desteklemediği için kurulumda düştü. Kullanıcının makinesinde 3.10 varsa `KURULUM.bat` kabul edecek ama `TEST_ET.bat` başarısız olacaktı. En küçük sürüm 3.11 yapıldı; tutarlılık testi eklendi; CI 3.11/3.12/3.13 + E2E yeşil.
**Kararsız test (D-17).** Tam koşuda arama E2E testi bir kez düştü: Enter ile gelinen sayfada betik bağlanmadan `fill` yapılıyordu. Test sayfa yüklenmesini bekliyor; 6 ardışık + tam koşu (307) geçti.
**Paket testi (D-18).** İlk RC2 ZIP'i temiz klasörde denenirken paketteki `TEST_ET.bat` 1 testte düştü: yeni eklenen sürüm tutarlılığı testi pakete girmeyen `.github` iş akışını okuyordu. Depodaki testler bunu yakalayamazdı; temiz klasör testi yakaladı. Test bölündü, ZIP yeniden üretilip baştan denendi. Aynı oturumda arama E2E testi ikinci bir zamanlama varsayımıyla bir kez daha düştü (D-17 genişletildi).
**RC2 ZIP.** 269 dosya, 18,10 MB. Türkçe karakterli ve boşluklu klasörde Z1–Z10 geçti (Z8: 307 geçti + 1 gerekçeli atlama). Etiket `v1.0.0-rc.2`.
