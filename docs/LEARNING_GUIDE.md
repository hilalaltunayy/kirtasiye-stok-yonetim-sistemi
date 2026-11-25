# Öğrenme Rehberi

Amaç: projeyi sunumda açıklayabilmek ve kendi katkını gerçekten yapabilmek. Her bölüm bir dosyayı okutup küçük bir uygulamalı görev verir. Yaptığın her görevi `docs/PROJECT_LOG.md`'ye tarih ve kısa açıklamayla ekle ve commit'le.

## Okuma sırası (yaklaşık 4–6 saat)
| # | Konu | Dosya | Anlaman gereken |
|---|---|---|---|
| 1 | Uygulamanın doğuşu | `app/__init__.py` | Application factory, blueprint kaydı, hata sayfaları |
| 2 | Veritabanı | `app/schema.sql`, `app/database.py` | PK/FK, CHECK, trigger, `PRAGMA foreign_keys`, `BEGIN IMMEDIATE` |
| 3 | Doğrulama | `app/validators/forms.py` | Neden sunucu tarafı doğrulama; kuruş dönüşümü |
| 4 | İş kuralları | `app/services/stock_service.py` | Stok çıkışı neden koşullu UPDATE ile yapılır |
| 5 | Route'lar | `app/routes/products.py` | GET/POST, redirect-after-post, flash, 422 |
| 6 | Şablonlar | `app/templates/base.html`, `products/list.html` | Jinja kalıtımı (`extends`, `block`, `include`, macro) |
| 7 | CSS | `app/static/css/tokens.css`, `app.css` | Custom properties, Grid, Flexbox, media query |
| 8 | JavaScript | `app/static/js/forms.js`, `app.js` | DOM, olaylar, `fetch`, JSON, debounce |
| 9 | Arama | `app/services/search.py` | Normalizasyon, token, skor |
| 10 | Testler | `tests/integration/test_services.py` | Fixture, geçici DB, assert |

## Sunumda sorulabilecek sorular (kendin cevapla)
1. Ürün tablosunda kategori adı neden yok, `kategori_id` neden var? (normalizasyon)
2. Fiyat neden `REAL` değil `INTEGER` kuruş?
3. İki kullanıcı aynı anda son ürünü satarsa ne olur? (`BEGIN IMMEDIATE` + `WHERE stok_miktari >= ?`)
4. Hareket geçmişi olan ürün neden silinmiyor?
5. CSRF nedir, bu projede nasıl engelleniyor?
6. "kagit" araması "Kâğıt" ürününü nasıl buluyor?
7. Kritik stok uyarısı sayfayı yenilemeden nasıl güncelleniyor? (JSON API + DOM)
8. JavaScript kapalıyken uygulama çalışır mı?

## Uygulamalı görevler (kendi katkın için öneriler)
Her görev küçük ve bağımsızdır; önce test yaz/çalıştır, sonra kodu değiştir, sonra `TEST_ET.bat`.
1. **Ürün adlarını gözden geçir:** `data/seed/urun_secimi.csv` içindeki çevirileri kontrol et, gerekirse düzelt, `python scripts/prepare_seed_data.py` çalıştır.
2. **Yeni durum filtresi:** ürünler sayfasına "Fazla stok" (stok > eşik × 5) filtresi ekle (`product_service.STATUS_FILTERS`, şablondaki segment, bir integration testi).
3. **Ürün geçmişi bağlantısı:** ürün düzenleme sayfasına son 5 hareketi gösteren küçük bir tablo ekle.
4. **Yeni test senaryosu:** kritik eşiği 0 olan bir ürünün stok 1'den 0'a düştüğünde panelde "Tükendi" olarak göründüğünü doğrulayan test yaz.
5. **CSV dışa aktarma:** `/urunler.csv` route'u ile ürün listesini UTF-8 (BOM'lu, Excel için) CSV olarak indir.
6. **Tasarım:** `tokens.css`'te vurgu rengini değiştirip kontrastı `docs/DESIGN_SYSTEM.md`'deki yöntemle yeniden hesapla.

## Faydalı komutlar
```powershell
.venv\Scripts\python -m pytest tests\unit -q          # hızlı testler
.venv\Scripts\python -m pytest -k stok -q             # adında "stok" geçen testler
.venv\Scripts\python manage.py check                  # veritabanı bütünlüğü
git log --oneline                                     # geliştirme geçmişi
```
