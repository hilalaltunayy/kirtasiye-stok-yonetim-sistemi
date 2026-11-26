# Akademik Uyum Matrisi

Tarih: 26.11.2026 (final denetim). Durumlar: **PASS** (kod + otomatik test ile doğrulandı) · **PARTIAL** · **FAIL** · **NOT VERIFIED** (kaynak yok veya doğrulanamadı) · **NOT APPLICABLE**.

## 1. İncelenen belgeler
| Belge | Ders | Not |
|---|---|---|
| `Dosyalar/<öneri klasörü>/Web_Proje_Onerisi.pdf` / `.docx` / `.doc` | **Web Programlama** | Teslim edilmiş öneri. Üç sürüm karşılaştırıldı: `.doc` ve `.docx` Word ile metne çevrildi, birebir aynı (574 kelime, 3 sayfa); PDF ile kelime dizisi benzerliği %98,7 — farklar yalnızca satır sonu/boşluk |
| `Python_Proje_Onerisi.*` | Python Programlama | Ayrı proje ("Satış Analizi ve Kritik Stok Raporlama Programı") |
| `python 1.docx` | Python | Boş öneri şablonu |
| `python 3.docx` | Python | Öneri yazım yönergesi |
| `python 5.pdf`, `proje_teslim_formu.pdf` | Python | Aynı içerik: Python nihai teslim raporu şablonu + rubrik ("Kapak hariç en fazla 2 sayfa") |

**Web Programlama dersine ait nihai teslim yönergesi, rapor şablonu, rubrik, sunum veya grup çalışması kuralı bulunmamaktadır.** Şartlı kabul geri bildiriminin içeriği proje belgelerinde yok. Python belgelerindeki şartlar Web projesine uygulanmamıştır.

## 2. Öneriden doğrulanan temel bilgiler
| Bilgi | Öneri (WÖ) | Uygulama |
|---|---|---|
| Resmî ad | "Küçük İşletmeler İçin Stok Yönetim Sistemi" / "Inventory Management System for Small Businesses" (s.1) | Aynı (README, arayüz başlıkları) |
| Problem | Defter/dağınık tabloyla stok takibi; geç işlenen hareketler; fark edilmeyen kritik seviye (§2) | Aynı problem çözülüyor |
| Amaç | CRUD doğruluğu, doğru miktar güncellemesi, zamanında kritik uyarı, tutarlı veri; mobilde kullanılabilir istemci-sunucu uygulaması (§4) | Bkz. §3 |
| Hedef kullanıcı / senaryo | Kırtasiye gibi küçük işletme (§6.1, Bileşenler tablosu) | Kırtasiye örnek verisi |
| Proje türü (bireysel/grup) | Kapakta işaretlenmemiş | **NOT VERIFIED** |
| Tarih | 30.10.2026 | — |

## 3. Gereksinim matrisi
| ID | Kaynak (WÖ) | Gereksinim | Bileşen / kaynak kod | Test | Sonuç |
|---|---|---|---|---|---|
| AK-01 | §1, §3, §6.2 | HTML5, CSS, JavaScript, Python/Flask, Jinja2, SQLite | `app/` tamamı | Tüm paket | PASS |
| AK-02 | §3, Teknik Özet | Sayfalar: Gösterge Paneli, Ürünler, Kategoriler, Stok Hareketleri | `routes/dashboard.py`, `products.py`, `categories.py`, `movements.py` | `test_pages_render_in_turkish_utf8`, `test_navigation_links` | PASS |
| AK-03a | §3 | Ürün/kategori **ekleme** | `product_service.create_product`, `category_service.create_category` | `test_create_product_success`, `test_category_crud_via_http`, `test_create_update_and_delete_product` (E2E) | PASS |
| AK-03b | §3 | Kayıtları **güncelleme** | `update_product`, `update_category` | `test_edit_product`, `test_edit_changes_category_and_threshold` | PASS |
| AK-03c | §3 | "**gerektiğinde uygun kayıtları silebilecek**" | `delete_or_archive`, `delete_category` | `test_delete_and_archive_flow`, `test_scenario_c_integrity` | PASS — bkz. §4 |
| AK-04 | §3 | Stok giriş-çıkış hareketlerini kaydetme | `stock_service.record_movement` | `test_stock_in_and_out_*`, `test_scenario_a/b` | PASS |
| AK-05 | §3, §6.2 | HTML5 semantik öğeler, etiketli formlar, tablo ve kart bileşenleri | `templates/base.html` (`header/nav/main/aside/section`), `<label for>`, `.card`, `.table` | axe (6 sayfa, serious/critical 0) | PASS |
| AK-06 | §3, §4, §6.2 | CSS kutu modeli, Flexbox, Grid, media query, responsive | `static/css/app.css` | `test_responsive_layout` (6 viewport) | PASS |
| AK-07a | §3, §6.2 | JavaScript ile DOM etkileşimi | `static/js/*.js` | E2E akışları | PASS |
| AK-07b | §3, §6.2 | İstemci tarafı form doğrulama | `forms.js` | `test_client_side_validation_messages` | PASS |
| AK-07c | §6.2 | Silme onayı | `app.js` `initConfirm` + `<dialog>` | `test_create_update_and_delete_product` (vazgeç + onayla) | PASS |
| AK-08 | §3, §6.2 | Python 3 + Flask route yapısı, GET/POST | Blueprint'ler | `test_wrong_method_returns_405`, route testleri | PASS |
| AK-09 | §6.2 | Jinja2 ortak şablon kalıtımı | `base.html` + `{% extends %}`, `_macros.html` | Tüm sayfa testleri | PASS |
| AK-10 | §6.3, Teknik Özet | `kategoriler`, `urunler`, `stok_hareketleri` adlı üç ilişkili tablo | `app/schema.sql` | `test_tables_and_view_exist`, `test_schema.py` (25) | PASS |
| AK-11 | §6.3 | Parametreli SQL ile CRUD | `services/*.py` (`?` yer tutucuları) | `test_sql_injection_in_search_is_harmless` + kod incelemesi | PASS |
| AK-12a | §6.3 | Negatif fiyat engellenir | `parse_price` + `CHECK` | `test_create_product_validation_errors`, `test_negative_values_rejected` | PASS |
| AK-12b | §6.3 | Negatif adet engellenir | `parse_int(minimum=1)` + `CHECK` | `test_invalid_quantities_leave_no_trace` | PASS |
| AK-12c | §6.3 | Mevcut miktarı aşan çıkış engellenir | Koşullu UPDATE + `CHECK` | `test_insufficient_stock_*`, `test_concurrent_stock_outs_never_oversell` | PASS |
| AK-13 | Teknik Özet "Dinamik İşlev" | Kritik stok uyarısı için **JSON API ve DOM güncellemesi** | `GET /api/kritik-stok`; `app.js refreshCriticalChip`, `dashboard.js renderCriticalList` | `test_critical_stock_endpoint`, `test_quick_movement_updates_dashboard_via_api` | PASS |
| AK-14 | Bileşenler tablosu | Girdiler: ürün adı, kategori, fiyat, açılış stoğu, kritik eşik, hareket türü/adedi | Ürün ve hareket formları | `test_product_form_valid`, `test_movement_form_valid` | PASS |
| AK-15 | Bileşenler tablosu | İşlemler: CRUD, doğrulama, miktar güncelleme, eşik kontrolü, geçmiş kayıt | Servisler | `test_services.py`, `test_audit_regressions.py` | PASS |
| AK-16 | Bileşenler tablosu | Çıktılar: güncel ürün listesi, hareket geçmişi, kritik uyarılar, özet panel | Ürünler, hareketler, panel | `test_dashboard_shows_live_metrics`, `test_movement_list_filters` | PASS |
| AK-17 | §6.3 | Test senaryoları: geçerli ürün ekleme-güncelleme, kritik stok uyarısı, hatalı girişlerin reddi | — | `docs/TEST_REPORT.md` tablosu | PASS |
| AK-18 | §6.1 | Panel → ekran → veri girişi → Flask doğrulama → SQLite güncelleme → güncel sonuç | Tüm akış | E2E akışları | PASS |
| AK-19 | §7 | Kaynakça: MDN, Flask, Jinja, sqlite3 dokümantasyonu | Rapor taslakları kaynakçası | Rapor içeriği | PASS (taslakta) |
| AK-20 | §6.1 | Sayfa akışı ve veri alanları kırtasiye senaryosu üzerinden | `data/seed` | `test_seed_is_consistent_and_idempotent` | PASS |
| AK-21 | §8 | Çalışma planı: 05–11.12 testler, rapor, ekran görüntüleri, sunum materyalleri | Raporlar, ekran görüntüleri, `Raporlar/Web_Proje_Sunumu.pptx` (15 slayt, konuşmacı notlu), demo rehberi | `test_presentation_demo_flow_as_documented` (demo adımları) | PASS (materyaller hazır) — canlı sunum performansı ve öğretim elemanı onayı NOT VERIFIED |

## 4. Silme ile arşivleme ilişkisi (AK-03c)
Öneri "gerektiğinde **uygun** kayıtları silebilecek" der; kayıtsız şartsız silme vaat etmez.
- Hareket geçmişi **olmayan** ürün kalıcı silinir (gerçek `DELETE`).
- Geçmişi **olan** ürün silinirse stok hareketleri sahipsiz kalır (FK ihlali) ve geçmiş kaybolur; bu yüzden **arşivlenir** (`aktif = 0`) ve geri alınabilir.
- Ürünü olmayan kategori silinir; ürünü olan kategori reddedilir.
Değerlendirme: öneri karşılanıyor; veri bütünlüğü için yapılan ayrım raporda açıkça anlatılmalıdır.

## 5. Öneride olmayan ama eklenen özellikler (kapsam denetimi)
| Özellik | Gerekçe | Değerlendirme |
|---|---|---|
| Arşivleme | Silme isteğinin bütünlük korunarak karşılanması | Gerekli |
| Global arama (Ctrl+K), çok alanlı arama | Ürünleri bulma; master prompt kalite hedefi | Bağlam içi |
| Hızlı stok hareketi diyaloğu | JSON API'nin işlevsel kullanımı | Bağlam içi |
| Mutabakat göstergesi | Stok bütünlüğünün kullanıcıya görünmesi | Bağlam içi |
| Giriş/çıkış grafiği | "Özet panel" çıktısının karar desteği | Bağlam içi |
Kullanıcı girişi, e-ticaret, ödeme gibi öneriyle çelişen modül **yoktur**.

## 6. Doğrulanamayan veya uygulanmayan akademik şartlar
| Konu | Durum | Not |
|---|---|---|
| Web nihai rapor formatı / şablonu | NOT VERIFIED | Belge yok. Rapor taslakları öneri belgesinin kurumsal kapak düzeniyle **geçici** olarak hazırlandı |
| Sayfa sınırı | NOT VERIFIED | "Kapak hariç 2 sayfa" Python belgesinden; Web için kullanıcı tercihi olarak uygulandı |
| Teslim biçimi (ZIP, PDF, kaynak kod) | NOT VERIFIED | Python belgesindeki liste Web'e uygulanmadı; ZIP kullanıcı talebiyle hazırlandı |
| Sunum koşulları (süre, format) | NOT VERIFIED | Belge yok; sunum 15 slayt / ~10 dk hedefiyle hazırlandı (OI-12) |
| Grup çalışması / katkı oranı | NOT VERIFIED | Önerinin kapağında proje türü işaretlenmemiş |
| Değerlendirme rubriği | NOT VERIFIED | Yalnızca Python rubriği var |
| Şartlı kabul koşulları | NOT VERIFIED | İçerik bilinmiyor (OI-03) |
| Python şartları (pandas, Matplotlib, CLI menü vb.) | NOT APPLICABLE | Başka ders |

## 7. RC2 notları (26.11.2026)
- Kısa rapor: kapak + 2 sayfa korunmuştur. Ayrıntılı rapor sayfa sınırı olmadan okunabilirlik önceliğiyle düzenlenmiştir; resmî Web rapor şablonu ve sınırı hâlâ doğrulanmamıştır (OI-09).
- Kesin teslim tarihi (OI-13), sunum koşulları (OI-12), grup bilgileri (OI-10) ve veri seti lisansı (OI-05) açık kalmıştır.
