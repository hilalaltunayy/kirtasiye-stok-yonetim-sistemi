# Mimari

## 1. Genel bakış
Flask + Jinja2 tabanlı, sunucu tarafında render edilen istemci–sunucu uygulaması (WÖ Teknik Özet).
JavaScript, sayfaları **aşamalı olarak zenginleştirir** (progressive enhancement): JS kapalıyken formlar ve aramalar normal GET/POST ile çalışır; JS açıkken debounce'lu arama, modallar, JSON API ile kritik stok paneli ve hızlı stok hareketi devreye girer.

```
Tarayıcı ──HTTP──► routes/ (Blueprint) ──► services/ (iş kuralı + SQL) ──► database.py ──► SQLite (instance/stok.db)
   ▲                    │                         ▲
   │                    ├─► validators/ (saf doğrulama)
   └── Jinja2 şablon / JSON ◄─┘
```

## 2. Dizin yapısı
```
app/
  __init__.py          create_app(): ayarlar (DB yolu, sayfa boyutu), blueprint kaydı, CSRF, hata sayfaları
  database.py          Bağlantı (FK açık), transaction yardımcıları, şema kurulumu
  schema.sql           DDL: tablolar, kısıtlar, indeksler, trigger'lar
  security.py          CSRF token üretimi/doğrulaması
  formatting.py        Jinja filtreleri: para (₺), tarih (GG.AA.YYYY), sayı
  routes/              dashboard.py, products.py, categories.py, movements.py, api.py
  services/            category_service, product_service, stock_service, dashboard_service, search
  validators/          forms.py — fiyat/miktar/kod/metin/tarih doğrulama, ValidationError
  templates/           base.html + sayfa şablonları + _macros.html + partials
  static/              css/ (tokens.css, app.css), js/ (core, app, list, dashboard, forms), fonts/, icons/
data/seed/             Örnek veri CSV'leri (türetilmiş + sentetik), seçim/çeviri eşleştirmesi
data/raw/              Ham Superstore dosyası (git dışı)
scripts/               prepare_seed_data.py (ham → seed CSV), check_encoding.py (UTF-8/mojibake denetimi)
manage.py              CLI: init-db, seed, check, reset --onay
run.py                 Teslim sunucusu (Waitress), boş port seçimi, tarayıcı açma
tests/                 unit/, integration/, e2e/
```

## 3. Katman sorumlulukları
| Katman | Yapar | Yapmaz |
|---|---|---|
| routes | İstek parametrelerini okur, servisi çağırır, flash mesajı, redirect/render/JSON | SQL, iş kuralı |
| services | İş kuralları, parametreli SQL, transaction | HTTP/Flask `request` erişimi |
| validators | Ham metni tipli değere çevirir, alan bazlı hata üretir | DB erişimi |
| database | Bağlantı ömrü, PRAGMA, `transaction()` bağlam yöneticisi | İş kuralı |

## 4. Önemli akışlar
**Stok çıkışı** (sequence: `docs/diagrams/sequence_stok_cikisi.mmd`)
1. `POST /stok-hareketleri/yeni` → `validators.parse_movement_form`
2. `stock_service.record_movement()` → `BEGIN IMMEDIATE` (yazma kilidi)
3. `UPDATE urunler SET stok_miktari = stok_miktari - ? WHERE id = ? AND aktif = 1 AND stok_miktari >= ?`
4. Etkilenen satır 0 → `InsufficientStockError` → ROLLBACK
5. `INSERT INTO stok_hareketleri (..., onceki_stok, sonraki_stok)` → COMMIT
6. Redirect + flash; panel kritik listesi JSON API ile güncellenir.

**Arama**: `services/search.py` → `normalize()` (Türkçe büyük/küçük + aksan katlama) → token'lara bölme → her token en az bir alanda eşleşmeli (AND) → alan ağırlıklı skor (tam > önek > içerir) → skora göre sıralama; sonuç yoksa yaklaşık (fuzzy) eşleşme denenir.

## 5. Güvenlik
- CSRF: oturum başına token; tüm POST formlarında gizli alan, JSON isteklerinde `X-CSRF-Token` başlığı.
- XSS: Jinja autoescape; JS tarafında yalnızca `textContent` / DOM API (innerHTML'e kullanıcı verisi yazılmaz).
- CSP: `default-src 'self'`; satır içi script yok.
- SQL: yalnızca `?` parametreleri; sıralama sütunları sözlük beyaz listesinden.
- Sunucu `127.0.0.1`'e bağlanır, debug kapalı, `SECRET_KEY` `instance/secret_key` dosyasında üretilir.

## 6. Diyagramlar
- ERD: `docs/diagrams/ERD.mmd` (veritabanı — varlık/ilişki)
- UML modül bağımlılıkları: `docs/diagrams/UML_moduller.mmd`; UML sınıf diyagramı (gerçek sınıflar: hata hiyerarşisi, `Page`): `docs/diagrams/UML_siniflar.mmd`; mimari: `architecture.mmd`; kullanım durumu: `use_case.mmd`; etkinlik: `activity_stok_hareketi.mmd` (kod yapısı — ERD ile karıştırılmamalı). Çizimler: `docs/diagrams/rendered/` (SVG + PNG)
- Sequence: `docs/diagrams/sequence_stok_cikisi.mmd`
