# Final Kalite Denetimi Raporu

Tarih: 26.11.2026 · Dal: `release/final-quality-audit` · Başlangıç: `docs/audit/BASELINE_REPORT.md`
Durumlar: PASS · FAIL · PARTIAL · NOT VERIFIED

## 1. Bulunan ve düzeltilen hatalar
Her hata önce testle yeniden üretildi (başarısız test), sonra en küçük değişiklikle düzeltildi.

| # | Bulgu | Önem | Yeniden üretim | Düzeltme | Regresyon testi |
|---|---|---|---|---|---|
| D-01 | Aynı stok hareketi formu iki kez gönderilince **iki hareket** kaydediliyordu | Yüksek (stok yanlış) | Aynı form verisiyle iki POST → 2 hareket | Tek kullanımlık `form_token` (sunucu belleği) + gönder düğmesi kilidi (ADR-019) | `test_duplicate_form_submission_records_once`, `test_double_click_records_single_movement` (E2E) |
| D-02 | Ürünün son hareketinden **eski tarihli** hareket kabul ediliyordu; tarih sırasına göre geçmişte önceki/sonraki stok zinciri kopuyordu | Orta (rapor mantıksız) | 50 gün geri tarihli çıkış → kaydedildi | Son hareket tarihinden eski tarih 409; form tarih seçicisi `min` (ADR-018) | `test_backdated_movement_before_last_movement_rejected`, `test_history_is_chronological_and_chained`, `test_backdated_entry_is_blocked_in_form` |
| D-03 | "kritik" araması 7, "Kritik" filtresi 8 ürün veriyordu (tükenen ürün aramada kritik sayılmıyordu) | Orta (iş mantığı tutarsız) | İki sonuç kümesinin karşılaştırması | Tek kritik tanımı tüm göstergelerde (ADR-020) | `test_search_kritik_matches_status_filter`, `test_critical_logic_is_consistent_everywhere` |
| D-04 | "8" araması "181,00" gibi fiyatların içinde eşleşiyordu | Düşük (gürültü) | `list_products(query="8")` | Sayısal token'lar yalnızca tam/önek eşleşir | `test_numeric_query_does_not_match_inside_other_numbers` |
| D-05 | 1280×720'de ürün tablosu 54 px yatay kaydırma gerektiriyordu | Düşük (UI) | Yeni 1280×720 viewport testi | İkincil sütunlar ≤1320 px'de gizlenir | `test_responsive_layout[1280x720]` |
| D-06 | Kritik listede kırpılan uzun ürün adının tamamı görülemiyordu | Düşük (UI) | Görsel inceleme | `title` ipucu | `test_long_names_are_truncated_with_tooltip` |
| D-07 | Word, rapor DOCX'ine "son değiştiren" olarak **geliştiricinin gerçek adını** yazıyordu | Yüksek (gizlilik) | Meta veri okuma | Paketlemede meta veri temizliği + ZIP'te kişisel ad taraması | `build_release.py audit()` |
| D-08 | Test kanıtı dosyasında yerel mutlak yol (kullanıcı adı) vardı; ayrıca konsol kod sayfasıyla (cp1254) kaydedilmişti | Orta (gizlilik/kodlama) | Paket denetimi + `check_encoding.py` | `scripts/sanitize_logs.py`, UTF-8 çıktı | Paket denetimi, kodlama testi |
| D-09 | `ONCE_BENI_OKU.txt` BOM'u, **teslim paketindeki** `TEST_ET.bat`'ı başarısız kılıyordu | Yüksek (teslimde test kırık) | Çıkarılan pakette `TEST_ET.bat --hizli` → EXIT 1 | BOM kaldırıldı; paketleme sırasında paket klasöründe kodlama denetimi | `build_release.py` (paket içi denetim) |
| D-10 | E2E testleri tek oturum veritabanını paylaşıyordu; yeni testler eski testlerin sayımlarını bozdu | Test altyapısı | Tam paket çalıştırması | Canlı sunucu her test dosyası için ayrı veritabanı | Tüm E2E |
| D-11 | Rapor üreticisinde binlik ayırıcı dönüşümü cümledeki tüm virgülleri noktaya çeviriyordu | Rapor içeriği | PDF görsel denetimi | Yalnızca sayılara uygulanan `n()` | PDF metin kontrolü |

## 2. Denetim alanları
| Alan | Sonuç | Kanıt |
|---|---|---|
| Akademik uyum (öneri taahhütleri) | PASS (AK-21 PARTIAL: sunum materyali yok) | `docs/ACADEMIC_COMPLIANCE.md` |
| Web dersi yönergesi / rubrik / şartlı kabul | NOT VERIFIED | Belgeler yok |
| Kullanıcı veritabanı bütünlüğü (salt-okunur) | PASS | `BASELINE_REPORT.md`: integrity ok, FK 0, 49/49 mutabakat |
| Stok = açılış + giriş − çıkış, tek açılış | PASS | `test_seed_is_consistent_and_idempotent`, `test_history_is_chronological_and_chained` |
| Transaction / rollback / eş zamanlılık | PASS | `test_unexpected_db_error_rolls_back`, `test_concurrent_stock_outs_never_oversell`, `test_rapid_sequential_requests_stay_consistent` |
| Kritik stok sınırları ve tutarlılık | PASS | `test_critical_boundaries` (6 durum), `test_critical_logic_is_consistent_everywhere` |
| Finansal hesaplar (bağımsız SQL, kategori toplamı, büyük değer) | PASS | `test_total_value_matches_independent_sql_and_categories`, `test_large_values_do_not_overflow` |
| Veri kaynağı tekrar üretilebilirliği | PASS | `prepare_seed_data.py` yeniden çalıştırıldı, `data/seed` git diff yok |
| Superstore satış tutarı fiyat olarak kullanılmadı | PASS | Betik `Sales` sütununu okumuyor |
| Superstore lisansı | NOT VERIFIED | OI-05 |
| Backend güvenliği (CSRF, XSS, SQLi, HTTP kodları, debug kapalı, localhost) | PASS | `test_routes.py`, `test_api.py`, `test_run.py` |
| Arama (Türkçe, çok kelimeli, filtre+sıralama birlikte, Ctrl+K) | PASS | `test_search.py`, `test_scenario_d_*`, E2E |
| Responsive (6 viewport × 6 sayfa), axe, klavye, azaltılmış hareket | PASS | `test_visual_a11y.py`, `test_reduced_motion_disables_animations` |
| İşletme senaryoları A–E | PASS | `test_scenario_a…e`, E2E senaryo B ve D |
| Temiz klasör / taşınmış klasör / Python yok / eksik bağımlılık / port çakışması | PASS | `docs/TEST_REPORT.md` §Teslim paketi |
| Tarayıcının otomatik açılması | PASS (birim testi) / NOT VERIFIED (gerçek masaüstü) | `test_browser_opens_only_when_server_ready` |
| Python kurulu olmayan **gerçek** bilgisayar | NOT VERIFIED | PATH kısıtlanarak benzetildi |

## 3. Bilinçli olarak yapılmayanlar
- Tasarım dili, renkler ve gezinme değiştirilmedi (onaylı tasarım korundu).
- Kullanıcı girişi, yeni modül veya framework eklenmedi.
- Git geçmişi yeniden yazılmadı. Not: denetim sırasında commit'lenen bir test kanıtı dosyasının ilk sürümünde yerel yol (Windows kullanıcı adı) bulunuyordu; dosya sonraki commit'te temizlendi, geçmişteki sürüm private depoda kalmaktadır (kullanıcı adı zaten commit yazar bilgisinde mevcuttur).

## RC2 eki (26.11.2026)
| # | Bulgu | Önem | Yeniden üretim | Düzeltme | Regresyon testi |
|---|---|---|---|---|---|
| D-12 | Ctrl+K arama paneli saydam; arka plandaki panel metni sonuçların üzerine biniyordu (iç içe `backdrop-filter`) | Orta (okunabilirlik) | Sunum için alınan gerçek ekran görüntüsü; alfa 0,72 ölçüldü | `--c-glass-solid` opak zemin | `test_global_search_panel_is_opaque_enough` |
| D-13 | Modül diyagramı `dashboard.py`'nin doğrulayıcıları kullandığını gösteriyordu (yanlış) | Düşük (belge doğruluğu) | Import satırlarıyla karşılaştırma | Kenarlar gerçek import'lardan | Görsel inceleme |
| D-14 | Word PDF'inde diyagramlar 200 dpi'ye düşüyordu | Düşük (okunabilirlik) | PDF içi görsel boyutu ölçümü | Vektörel diyagram kitapçığı; DOCX tam çözünürlük | `test_png_is_high_resolution`, PDF ölçümü |
| D-15 | Sunum ilk sürümünde 7 metin taşması/çakışması | Düşük | PowerPoint slayt görüntüleri | Yerleşim düzeltmeleri | Slayt görüntüleri yeniden denetlendi |
| D-16 | `KURULUM.bat` Python 3.10'u kabul ediyordu; sabitlenmiş `coverage==7.17.5` 3.10'a kurulamadığı için `TEST_ET.bat` orada başarısız olurdu | Orta (kurulum) | GitHub Actions Python 3.10 işi: "No matching distribution found for coverage==7.17.5" | En küçük sürüm 3.11 (KURULUM.bat, belgeler, CI matrisi) | `test_installer_minimum_python_matches_ci`, `test_user_facing_docs_state_same_minimum` |
| D-17 | E2E arama testi seyrek başarısız: gezinme sonrası betik yüklenmeden yazı yazılıyor; sonuçlar gelmeden ve `innerText` ile okunuyordu | Düşük (test kararlılığı; ürün kodu etkilenmiyor) | İki tam koşuda birer kez | Test yüklenmeyi ve sonuçları bekliyor, `textContent` karşılaştırıyor | Aynı test 8 ardışık koşu + tam koşu |
| D-18 | Teslim paketindeki `TEST_ET.bat` başarısız: yeni sürüm tutarlılığı testi pakette olmayan `.github/workflows/tests.yml` dosyasını okuyordu | Orta (teslim) | RC2 ZIP temiz klasör testi, Z8: 1 başarısız / 306 geçti | CI denetimi ayrı test, dosya yoksa gerekçeli atlama | Paket benzeri klasörde 2 geçti + 1 atlandı; ZIP yeniden test edildi |
