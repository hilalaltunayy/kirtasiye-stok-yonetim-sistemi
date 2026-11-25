# Gereksinimler

Kaynak kısaltmaları:
- **WÖ** = `Dosyalar/<öneri klasörü>/Web_Proje_Onerisi.pdf` (s.1 kapak, s.2–3 öneri planı). Bölüm numaraları belgedeki başlıklardır (ör. WÖ §6.3).
- **MP** = Master Development Prompt (kullanıcı talimatı, bölüm no ile).
- Web dersine ait ayrı bir yönerge **yoktur**; Python dersi belgeleri bu projeye uygulanmaz (bkz. `docs/OPEN_ISSUES.md` OI-01, OI-02).

Durum ve test eşleştirmesi: `docs/REQUIREMENTS_TRACEABILITY.md`.

## 1. Akademik taahhütler (Web önerisinden — bağlayıcı)

| ID | Gereksinim | Kaynak |
|---|---|---|
| AK-01 | Teknolojiler: HTML5, CSS, JavaScript, Python/Flask, Jinja2, SQLite | WÖ §1, §3, §6.2 |
| AK-02 | Sayfalar: Gösterge Paneli, Ürünler, Kategoriler, Stok Hareketleri | WÖ §3, Teknik Özet |
| AK-03 | Ürün ve kategori ekleme, güncelleme, uygun kayıtları silme | WÖ §3 |
| AK-04 | Stok giriş-çıkış hareketlerinin kaydedilmesi | WÖ §3 |
| AK-05 | HTML5 semantik öğeler, etiketli formlar, tablo ve kart bileşenleri | WÖ §3, §6.2 |
| AK-06 | CSS kutu modeli, Flexbox, Grid, media query; responsive (mobilde kullanılabilir) | WÖ §3, §4, §6.2 |
| AK-07 | JavaScript ile DOM etkileşimi, istemci tarafı form doğrulama ve silme onayı | WÖ §3, §6.2 |
| AK-08 | Flask route yapısı ile GET/POST; Python 3 | WÖ §3, §6.2 |
| AK-09 | Jinja2 ortak şablon kalıtımı | WÖ §6.2 |
| AK-10 | SQLite tabloları: `kategoriler`, `urunler`, `stok_hareketleri` (üç ilişkili tablo) | WÖ §6.3, Teknik Özet |
| AK-11 | Parametreli SQL ile CRUD | WÖ §6.3 |
| AK-12 | Negatif fiyat, negatif adet ve mevcut miktarı aşan stok çıkışı engellenmeli | WÖ §6.3 |
| AK-13 | Kritik stok uyarısı için **JSON API ve DOM güncellemesi** | WÖ Teknik Özet (Dinamik İşlev) |
| AK-14 | Girdiler: ürün adı, kategori, fiyat, açılış stoğu, kritik eşik, hareket türü/adedi | WÖ Bileşenler Tablosu |
| AK-15 | İşlemler: CRUD, doğrulama, miktar güncelleme, eşik kontrolü, geçmiş kayıt | WÖ Bileşenler Tablosu |
| AK-16 | Çıktılar: güncel ürün listesi, hareket geçmişi, kritik stok uyarıları, özet panel | WÖ Bileşenler Tablosu |
| AK-17 | Test senaryoları: geçerli ürün ekleme-güncelleme, kritik stok uyarısı, hatalı girişlerin reddi | WÖ §6.3 |
| AK-18 | Akış: panel → ekran → veri girişi → Flask doğrulama → SQLite güncelleme → güncel sonuç | WÖ §6.1 |
| AK-19 | Kaynakça: MDN, Flask, Jinja, sqlite3 dokümantasyonları | WÖ §7 |
| AK-20 | Senaryo: kırtasiye işletmesi | WÖ §6.1, Bileşenler Tablosu |

Çalışma planı (WÖ §8): 14–20.11 ekranlar; 21–27.11 Flask+SQLite; 28.11–04.12 CRUD+JSON API; 05–11.12 test, rapor, ekran görüntüleri, sunum.

## 2. Fonksiyonel gereksinimler (MP — öneriyi genişletir)

| ID | Gereksinim | Kaynak |
|---|---|---|
| FG-01 | Panel: ürün çeşidi, toplam stok adedi, toplam stok değeri (₺), kritik stok sayısı | MP §10A |
| FG-02 | Panel: kritik ürün listesi, son hareketler, kategori dağılımı, giriş/çıkış grafiği; tümü gerçek sorgulardan | MP §10A |
| FG-03 | Ürün CRUD; benzersiz ürün kodu; stok durumu; sıralama; sayfalama | MP §10B |
| FG-04 | Geçmişi olan ürün silinmez, arşivlenir; geri alınabilir | MP §9 |
| FG-05 | Kategori CRUD; kategori başına ürün sayısı ve stok değeri; ürünü olan kategori silinemez | MP §10C |
| FG-06 | Stok giriş/çıkış: ürün, miktar, tarih, açıklama; yetersiz stok uyarısı; hareket geçmişi | MP §10D |
| FG-07 | Açılış stoğu ayrı hareket tipi (`ACILIS`) olarak kaydedilir | MP §9 |
| FG-08 | Birleşik arama: çok alanlı, büyük/küçük harf ve aksan duyarsız, çok kelimeli, ilgililik sıralı, debounce | MP §11 |
| FG-09 | Global arama (üst çubuk): ürün, kategori ve hareketlerde tek kutudan arama | MP §11 |
| FG-10 | Stok miktarı hareketlerden yeniden hesaplanıp doğrulanabilir (mutabakat) | MP §9 |

## 3. Fonksiyonel olmayan gereksinimler

| ID | Gereksinim | Kaynak |
|---|---|---|
| FO-01 | Stok değişimi + hareket kaydı tek transaction; hata → rollback | MP §9 |
| FO-02 | Eş zamanlı çıkışlarda tutarlılık (negatif stok oluşmaz) | MP §9 |
| FO-03 | FK denetimi her bağlantıda açık; UNIQUE/CHECK/NOT NULL kısıtları | MP §9 |
| FO-04 | Para kuruş cinsinden tam sayı | MP §9 |
| FO-05 | Sunucu tarafı doğrulama; CSRF, XSS, SQL injection koruması; doğru HTTP kodları | MP §14 |
| FO-06 | Yalnızca localhost; teslimde debug kapalı | MP §14 |
| FO-07 | Arayüz tamamen Türkçe; UTF-8; TR tarih/para formatı; mojibake denetimi | MP §13 |
| FO-08 | WCAG AA kontrast, klavye erişimi, focus, `prefers-reduced-motion` | MP §12–13 |
| FO-09 | 1920/1440/1366/768/390 px viewport'larda taşma yok | MP §15 |
| FO-10 | İnternet bağlantısı olmadan çalışır (CDN yok) | MP §7 |
| FO-11 | Windows'ta tek tıkla kurulum/başlatma/test; idempotent; veri silmez | MP §16 |
| FO-12 | Veri kalıcıdır; yeniden başlatma/kurulum veriyi korur | MP §9, §16 |
| FO-13 | Örnek veri kaynağı dürüstçe belgelenir; sentetik alanlar ayrılır | MP §8 |

## 4. Kapsam dışı
Ödeme, e-ticaret, yapay zekâ özellikleri, çok kiracılı yapı, kullanıcı girişi/yetkilendirme, canlı hosting (MP §6).
Kullanıcı girişi öneride yer almadığı için eklenmemiştir (bkz. DECISIONS ADR-007).
