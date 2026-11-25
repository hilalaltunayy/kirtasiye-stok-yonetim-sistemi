# Test Raporu

Tarih: 26.11.2026 · Ortam: Windows 11, Python 3.13.9, Chromium Headless Shell 159 (Playwright 1.65.2).
Tüm sonuçlar gerçekten çalıştırılmış komutların çıktısıdır.

## Özet
| Katman | Dosya | Test | Sonuç |
|---|---|---|---|
| Unit | `tests/unit/test_validators.py` | 65 | Geçti |
| Unit | `tests/unit/test_search.py` | 23 | Geçti |
| Unit | `tests/unit/test_formatting.py` | 9 | Geçti |
| Unit | `tests/unit/test_encoding.py` | 5 | Geçti |
| Integration | `tests/integration/test_schema.py` | 25 | Geçti |
| Integration | `tests/integration/test_services.py` | 24 | Geçti |
| Integration | `tests/integration/test_routes.py` | 34 | Geçti |
| Integration | `tests/integration/test_api.py` | 12 | Geçti |
| E2E | `tests/e2e/test_flows.py` | 14 | Geçti |
| E2E | `tests/e2e/test_visual_a11y.py` | 14 | Geçti |
| **Toplam** | | **225** | **225 geçti, 0 başarısız** |

Komut: `.venv\Scripts\python -m pytest --cov` → `225 passed in 67.95s`; ikinci çalıştırma `225 passed in 66.77s`.
Kod kapsamı (`app/`, dal dahil): **%95** (934 ifade, 42 kapsanmayan). İş mantığı modülleri: `search.py` %100, `category_service.py` %100, `database.py` %100, `security.py` %100, `validators/forms.py` %99, `stock_service.py` %95, `product_service.py` %91.
HTML rapor: `htmlcov/index.html` (git dışı, `TEST_ET.bat` ile yeniden üretilir).

## Sürekli entegrasyon (GitHub Actions)
Çalışma 45720451545 (`.github/workflows/tests.yml`, ubuntu-latest): Unit + Integration Python 3.11 ✅, Python 3.13 ✅, E2E Playwright Chromium ✅. Uygulama Windows dışında (Linux) da testleri geçti.

## Temiz klasörde kurulum doğrulaması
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
- Gerçek "başka bilgisayar" yerine aynı makinede temiz klon kullanıldı; Python kurulu olmayan makine senaryosu elle denenmedi (BAT dosyası bu durumda yönlendirme mesajı verir).
- `<input type="date">` biçimi tarayıcı/işletim sistemi diline bağlı; test tarayıcısı ABD biçimi gösterdi (KNOWN_LIMITATIONS).
