# Test Raporu

Son güncelleme: 26.11.2026 (RC2) · Ortam: Windows 11, Python 3.13.9, Chromium Headless Shell 159 (Playwright 1.65.2).
Tüm sonuçlar gerçekten çalıştırılmış komutların çıktısıdır.

## Özet (RC2)
| Katman | Test | Sonuç |
|---|---|---|
| Unit (önceki + veri çalışma kitabı, diyagram, kurulum sürümü tutarlılığı) | 137 | Geçti |
| Integration | 133 | Geçti |
| E2E (Chromium; + arama paneli opaklığı, demo akışı, SVG görüntüleme) | 38 | Geçti |
| **Toplam** | **308** | **308 geçti, 0 başarısız, 0 uyarı** |

Komut: `pytest --cov --junitxml=docs/audit/junit.xml` → `308 passed in 121.97s`; kapsam **%95** (970 ifade, 38 kapsanmayan). Ham çıktılar `docs/audit/final_pytest.txt`, `junit.xml`, `coverage.json`.
Kullanıcı veritabanı (`instance/stok.db`) test öncesi ve sonrası `[6, 49, 967]`, bütünlük `ok`, SHA-256 değişmedi. `data/seed/*.csv` SHA-256 değerleri taban çizgisiyle aynı (`sha256sum -c docs/audit/csv_sha256_baseline.txt` → 4/4 OK).
RC2 sırasında iki tam koşuda `test_global_search_turkish_and_keyboard` birer kez başarısız oldu (testteki zamanlama varsayımları, D-17): (1) gezinme sonrası URL değişir değişmez yazı yazılıyor, `defer` betiği dinleyiciyi henüz bağlamamış oluyordu; (2) sonuçlar yerleşime bağlı `innerText` ile ve sonuçların gelmesi beklenmeden okunuyordu. Uygulama kodu incelendi: sonuçlar tek adımda çiziliyor, panel gizlenmiyor (ürün hatası yok). Test sayfa yüklenmesini, sonuçların gelmesini bekleyip `textContent` karşılaştıracak şekilde düzeltildi; 8 ardışık tekil koşu ve tam koşu geçti.
Teslim paketinde (`.github` klasörü yok) `TEST_ET.bat`, yeni `test_installer_minimum_python_matches_ci` testinin iş akışı dosyasını okumaya çalışması yüzünden başarısız oldu (D-18). CI denetimi ayrı teste alındı ve iş akışı dosyası yoksa gerekçeyle atlanır; pakette 307 geçer + 1 atlanır.

## Özet (RC1 final denetimi)
| Katman | Dosyalar | Test | Sonuç |
|---|---|---|---|
| Unit | validators, search, formatting, encoding, run (sunucu) | 107 | Geçti |
| Integration | schema, services, routes, api, audit_regressions (senaryolar A–E) | 133 | Geçti |
| E2E (Chromium) | flows, visual_a11y (6 viewport), audit_flows | 35 | Geçti |
| **Toplam** | | **275** | **275 geçti, 0 başarısız, 0 uyarı** |

Komut: `pytest --cov --junitxml=docs/audit/junit.xml` → `275 passed in 96.80s`. Kapsam (`app/`, dal dahil): **%95** (970 ifade, 38 kapsanmayan; `search.py`, `database.py`, `security.py`, `category_service.py` %100).
Ham çıktılar: `docs/audit/final_pytest.txt`, `junit.xml`, `coverage.json` (yerel yollar temizlenmiş). Başlangıç (denetim öncesi): 225 test, `docs/audit/baseline_pytest.txt`.
Denetimde bulunan hatalar ve regresyon testleri: `docs/audit/AUDIT_REPORT.md`.

## Sürekli entegrasyon (GitHub Actions)
RC2: Çalışma 45831276518'de Python 3.10 işi bağımlılık kurulumunda başarısız oldu (`coverage==7.17.5` Python ≥ 3.11 ister, D-16). En küçük desteklenen sürüm 3.11 yapıldı; çalışma 45831967893: Python 3.11 ✅, 3.12 ✅, 3.13 ✅, E2E Playwright Chromium ✅.
RC1: Çalışma 45720451545 (`.github/workflows/tests.yml`, ubuntu-latest): Unit + Integration Python 3.11 ✅, Python 3.13 ✅, E2E Playwright Chromium ✅. Uygulama Windows dışında (Linux) da testleri geçti.

## Teslim paketi (ZIP) gerçek kurulum testi — RC2
`dist/Kirtasiye_Stok_Yonetim_Sistemi_v1.0_RC2.zip` (269 dosya, 18.974.176 bayt, SHA-256 `045baef6ee94ead3093e4fcc6c81012012894dcc86774cee6fceba5a0b4ceaad`) `Expand-Archive` ile boşluk ve Türkçe karakter içeren yeni bir klasöre (`…\RC2 Teslim Doğrulama Ğüşİ\`) çıkarıldı. RC1 ZIP'i korundu.
| # | Adım | Beklenen | Gerçekleşen | Durum |
|---|---|---|---|---|
| Z1 | PATH'te Python yokken `KURULUM.bat` | Anlaşılır yönlendirme, `.venv` oluşmaz | "[HATA] Python 3.11 veya daha yeni bir sürüm bulunamadı.", çıkış 1, `.venv` yok | PASS |
| Z2 | `KURULUM.bat` (ilk) | Kurulum + örnek veri | Çıkış 0, 41 sn, Python 3.13.9; 6/48/964; bütünlük başarılı | PASS |
| Z3 | `BASLAT.bat --port 5091 --no-browser` + tarayıcı akışı | 8 sayfa 200; kategori, ürün, 3 hareket; Kritik geçişi; yalnızca 127.0.0.1 | Tümü beklendiği gibi; konsol/5xx hatası yok; dinleyen adres 127.0.0.1 | PASS |
| Z4 | Kapat → yeniden başlat | Veri korunur | Ürün ve 4 hareket korunmuş, durum Kritik | PASS |
| Z5 | `KURULUM.bat` tekrar | Veri silinmez | `[7, 49, 968]` önce = sonra; ardından tarayıcı denetimi geçti | PASS |
| Z8 | Paketteki `TEST_ET.bat` (tam) | Tüm testler | 307 geçti, 1 atlandı (CI iş akışı yalnızca depoda), %95; kodlama denetimi 168 dosya 0 sorun; kullanıcı DB hash'i değişmedi | PASS |
| Z9 | Office ile açma (salt okunur, COM) | Dosyalar sağlam | Excel: 5 sayfa, Türkçe doğru, Hareketler 916 satır + başlık; PowerPoint: 15 slayt 16:9, 15'inde konuşmacı notu, 217 düzenlenebilir metin şekli; Word: kısa rapor 3, ayrıntılı rapor 16 sayfa. PDF'ler yapısal olarak ayrıştırıldı (3/16/15/10/5/4 sayfa); ayrı bir PDF görüntüleyicide açılmadı | PASS (PDF: yapısal) |
| Z10 | ZIP testten etkilenmedi | Hash aynı | SHA-256 test öncesi = sonrası | PASS |

Bu paketin ilk sürümünde Z8 başarısız oldu (D-18: test, pakette olmayan `.github` iş akışını okuyordu) — düzeltilip ZIP yeniden üretildi ve tüm adımlar yeni paketle baştan tekrarlandı. Z8'in 7.938 sn sürmesinin nedeni bilgisayarın test sırasında Modern Standby'a girmesidir (Windows olay günlüğü: Kernel-Power 506 17:16:52, 507 19:24:06); etkin çalışma süresi yaklaşık 5 dakikadır. Test sürücüsü, yalnızca bu ajan ortamında tanımlı olan `NoDefaultCurrentDirectoryInExePath` değişkenini temizleyerek normal bir Windows kabuğunu taklit etti.

## Teslim paketi (ZIP) gerçek kurulum testi — RC1
`dist/Kirtasiye_Stok_Yonetim_Sistemi_v1.0_RC.zip` boşluk ve Türkçe karakter içeren yeni bir klasöre (`…\Son Teslim Testi Ğüşİ\`) çıkarıldı:
| # | Adım | Beklenen | Gerçekleşen | Durum |
|---|---|---|---|---|
| Z1 | PATH'te Python yokken `KURULUM.bat` | Anlaşılır yönlendirme, `.venv` oluşmaz | "[HATA] Python 3.10 veya daha yeni bir sürüm bulunamadı…", EXIT 1, `.venv` yok | PASS |
| Z2 | `KURULUM.bat` (ilk) | Kurulum + örnek veri | EXIT 0, ~21 sn, 6/48/916, bütünlük başarılı | PASS |
| Z3 | `BASLAT.bat` + tarayıcı akışı | 8 sayfa 200; kategori, ürün, 3 hareket; Kritik geçişi | Tümü beklendiği gibi; konsol/5xx hatası yok | PASS |
| Z4 | Kapat → yeniden başlat | Veri korunur | Ürün ve 4 hareket korunmuş | PASS |
| Z5 | `KURULUM.bat` tekrar | Veri silinmez | `[7, 49, 968]` önce = sonra | PASS |
| Z6 | `waitress` kaldırılıp `BASLAT.bat`, 5070 dolu | Otomatik onarım + sıradaki port | Kurulum tamamlandı, 5071'de 5 sn'de yanıt | PASS |
| Z7 | Kurulu klasör başka yola taşındı | Çalışmaya devam | Yeni yoldan başladı; kod ve DB taşınan klasörden | PASS |
| Z8 | Paketteki `TEST_ET.bat` (tam) | Tüm testler | 275 geçti, %95; kullanıcı DB kayıt sayıları değişmedi | PASS |
| Z9 | Raporlar ve rehber açılıyor | PDF/DOCX geçerli | 3 + 12 + 4 sayfa PDF açıldı; DOCX sağlam, "son değiştiren" boş | PASS |
| Z10 | ZIP testten etkilenmedi | Hash aynı | SHA-256 test öncesi = sonrası | PASS |

İlk paket denemesinde bulunan hata: `ONCE_BENI_OKU.txt` BOM'u paketteki `TEST_ET.bat`'ı başarısız kıldı (D-09) — düzeltilip adımlar yeni paketle baştan tekrarlandı. Z6–Z7 ilk paketle yapıldı (BOM düzeltmesi bu adımları etkilemez).

## Temiz klasörde kurulum doğrulaması (ön sürüm)
Depo, adı boşluk ve Türkçe karakter içeren yeni bir klasöre (`…\Kurulum Testi Ğüşİ\stok yonetim`) klonlandı:
| Adım | Beklenen | Gerçekleşen |
|---|---|---|
| `KURULUM.bat --sessiz` | venv + bağımlılık + DB + örnek veri | Çıkış 0, 21 sn; "6 kategori, 48 ürün, 916 stok hareketi"; bütünlük denetimi başarılı; konsolda Türkçe karakterler doğru |
| Kullanıcı verisi ekle, `KURULUM.bat` tekrar | Veri korunur | Önce `[7, 48, 965]`, sonra `[7, 48, 965]`; "mevcut veri korundu" |
| 5060 portu meşgulken `BASLAT.bat --port 5060` | Sıradaki port | Uygulama 5061'de yanıt verdi (`/api/kritik-stok` → 200) |
| `TEST_ET.bat --hizli` | Unit+integration | 197 geçti, 28 seçilmedi; `instance/stok.db` hash'i değişmedi |
| `TEST_ET.bat` | Tümü | 225 geçti, %95 kapsam |

İlk denemede bulunan hata: `TEST_ET.bat` içinde `if (...)` bloğundaki `echo … (--hizli).` satırının kapanış parantezi bloğu erken kapatıyordu (`. was unexpected at this time`). Dallanma etiketlerle yeniden yazıldı.

## Öneride taahhüt edilen test senaryoları (WÖ §6.3)
| # | Senaryo | Girdi | Beklenen | Gerçekleşen | Test |
|---|---|---|---|---|---|
| 1 | Geçerli ürün ekleme | KLM-100, "Kurşun Kalem HB", 12,50, eşik 5, açılış 30 | Kayıt + açılış hareketi, fiyat 1250 kuruş | Geçti | `test_routes::test_create_product_success` |
| 2 | Ürün güncelleme | fiyat "1.234,50" | 123450 kuruş, stok değişmez | Geçti | `test_routes::test_edit_product` |
| 3 | Kritik stok uyarısı (sınır) | stok = eşik = 5; stok 6, eşik 5; stok 0 eşik 0 | 5/5 kritik, 6/5 değil, 0 en üstte | Geçti | `test_services::test_critical_threshold_boundaries` |
| 4 | Hatalı giriş: negatif fiyat | "-5" | 422, "Birim fiyat negatif olamaz." | Geçti | `test_routes::test_create_product_validation_errors` |
| 5 | Hatalı giriş: negatif adet | miktar -4 | 422, "Miktar negatif olamaz." | Geçti | `test_api::test_post_movement_validation_error` |
| 6 | Stoğu aşan çıkış | stok 2, çıkış 3 | 422/409, stok 2 kalır | Geçti | `test_routes::test_movement_form_insufficient_stock` |
| 7 | JS atlansa da sunucu doğrular | JS kaldırılıp -5 fiyat | Sunucu hatası alanın yanında | Geçti | `test_flows::test_server_side_validation_when_js_bypassed` |

## Veri bütünlüğü testleri (seçme)
- 20 eş zamanlı bağlantı, stok 10, her biri 1 çıkış → **10 başarılı, 10 yetersiz stok**, son stok 0, mutabakat tutarlı.
- Hareket kaydı başarısız olunca stok güncellemesi geri alınır (rollback).
- Doğrudan SQL ile: FK ihlali, negatif değerler, tekrarlı kod, hatalı kod biçimi, hareket aritmetiği, ikinci açılış hareketi, hareket güncelleme/silme → veritabanı reddeder.
- Örnek veri yüklemesi: 6/48/964 kayıt, `reconcile()` boş; panel metrikleri ham SQL ile aynı.

## Güvenlik testleri
CSRF token'sız POST → 400 · XSS (`<script>` ürün adı) kaçışlanır · SQL injection arama metni zararsız (48 ürün korunur) · yanlış HTTP yöntemi → 405 · geçersiz kimlik → 404 · bozuk JSON → 400 · güvenlik başlıkları (CSP, nosniff, X-Frame-Options).

## Tarayıcı, görsel ve erişilebilirlik
- E2E: navigasyon, ürün oluştur/güncelle/sil (onay diyaloğu vazgeç + onayla), arşivle/geri al, kategori CRUD, giriş/çıkış ve yetersiz stok uyarısı, hızlı hareketin JSON API ile paneli güncellemesi (kritik sayısı 8 → 7, DOM'dan ürün kalkar), global arama (kâğıt = KAGIT, klavye ↓/Enter, Esc), canlı tablo araması (sayfa yenilenmeden), sıralama, filtre, Esc ile diyalog kapanıp odağın geri dönmesi, 404, sayfa yenileme sonrası kalıcılık.
- Her E2E testinde konsol hatası, sayfa hatası, başarısız statik dosya ve 5xx yanıtı **yok** (otomatik denetim).
- Responsive: 5 viewport × 6 sayfa; yatay taşma 0, tablo yatay kaydırması 0, mojibake 0. Görüntüler `docs/screenshots/<viewport>-<sayfa>.jpg` (30 adet).
- axe-core 4.14.1: 6 sayfada serious/critical ihlal 0. İlk çalıştırmada bulunan `scrollable-region-focusable` düzeltildi.
- Klavye: Tab sırası "İçeriğe geç" → menü → arama; odak halkası görünür.
- Çevrimdışı: sayfalar yalnızca kendi sunucusundan kaynak yükler (CDN yok).

## Karakter kodlaması
`scripts/check_encoding.py`: 97 metin dosyası; geçersiz UTF-8, BOM, U+FFFD ve mojibake **0**. JSON yanıtlarında `\u` kaçışı yok, Türkçe karakter ham UTF-8.

## Bilinen test sınırları
- E2E yalnızca Chromium ile çalıştı (Firefox/WebKit kurulmadı).
- Gerçek "başka bilgisayar" yerine aynı makinede temiz klasör kullanıldı; Python kurulu olmayan makine PATH kısıtlanarak benzetildi (NOT VERIFIED: gerçek Python'suz makine).
- Tarayıcının otomatik açılması birim testiyle doğrulandı; gerçek masaüstünde görsel olarak doğrulanmadı.
- `<input type="date">` biçimi tarayıcı/işletim sistemi diline bağlı; test tarayıcısı ABD biçimi gösterdi (KNOWN_LIMITATIONS).
