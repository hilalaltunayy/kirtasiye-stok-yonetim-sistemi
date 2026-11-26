# Teknik Kararlar (ADR)

Biçim: Bağlam → Karar → Gerekçe → Sonuç.

### ADR-001 — Teknoloji yığını Web önerisine sabitlendi
Öneri HTML5, CSS, JS, Flask, Jinja2, SQLite taahhüt ediyor (WÖ §1). React/ORM/CSS framework eklenmedi. Tasarım, öğrencinin anlatabileceği vanilla CSS/JS ile yapılır.

### ADR-002 — Python 3.13 ile geliştirme, ≥3.11 destek (RC2'de 3.10'dan yükseltildi)
RC2 CI matrisi Python 3.10'da sabitlenmiş `coverage==7.17.5`'in kurulamadığını gösterdi (≥3.11 gerekir); kurulum betiğinin alt sınırı 3.11'e çekildi ve tutarlılık `tests/unit/test_install_scripts.py` ile denetlenir. Sistemde 3.14 varsayılan; 3.13 hem kararlı hem tüm bağımlılıklarla uyumlu. CI 3.11, 3.12 ve 3.13 ile test eder.

### ADR-003 — ORM yerine `sqlite3` + parametreli SQL
Öneri "Parametreli SQL ile CRUD" diyor (WÖ §6.3). ORM, öğrencinin SQL'i göstermesini engeller.

### ADR-004 — Para tam sayı kuruş
`REAL` ondalık hataları üretir (0.1+0.2). `birim_fiyat_kurus INTEGER`; arayüzde `1.234,50 ₺` biçimine çevrilir.

### ADR-005 — Stok miktarı yalnızca hareketlerle değişir; hareketler değiştirilemez
`urunler.stok_miktari` ürün formunda düzenlenemez. Her hareket `onceki_stok`/`sonraki_stok` saklar; CHECK ile aritmetik tutarlılık zorunlu. `BEFORE UPDATE/DELETE` trigger'ları hareket defterini değiştirilemez kılar. Düzeltme ters hareketle yapılır (muhasebe defteri mantığı).

### ADR-006 — Eş zamanlılık: `BEGIN IMMEDIATE` + koşullu UPDATE
Okuma-kontrol-yazma yarışını önlemek için yazma kilidi işlem başında alınır ve çıkış `... AND stok_miktari >= ?` koşuluyla yapılır. Son savunma: `CHECK (stok_miktari >= 0)`.

### ADR-007 — Kullanıcı girişi yok
Öneride kimlik doğrulama yok; tek kullanıcılı yerel uygulama. Sunucu yalnızca `127.0.0.1` dinler. Gelecek çalışma olarak KNOWN_LIMITATIONS'ta.

### ADR-008 — Ürün silme politikası
Hareket geçmişi olmayan ürün kalıcı silinir. Geçmişi olan ürün **arşivlenir** (`aktif = 0`): listelerde gizlenir, yeni hareket alamaz, geri alınabilir. FK `ON DELETE RESTRICT` yanlışlıkla silmeyi DB düzeyinde de engeller.

### ADR-009 — Kategori silme politikası
Ürünü (arşivli dahil) olan kategori silinemez (`ON DELETE RESTRICT`); arayüz bağlı ürün sayısını gösterir.

### ADR-010 — Örnek veri: Superstore'dan türetilmiş katalog + sentetik stok
Ürün kimliği/adı/alt kategori kaynaktan; Türkçe ad elle çevrildi; fiyat (₺), stok, eşik ve hareketler sabit seed'li (`20261126`) sentetik üretim. Superstore satış tutarı fiyat olarak kullanılmadı. Kaynakta yapıştırıcı alt kategorisi olmadığı için "Yapıştırıcılar" eklenmedi. Ayrıntı: `docs/DATA_TRANSFORMATION.md`.

### ADR-011 — Hareket tarihleri göreli saklanır
Seed hareketleri "bugünden kaç gün önce" olarak tutulur; yükleme anında gerçek tarihe çevrilir. Böylece panel grafikleri her kurulumda güncel aralığı gösterir; sonuç yine deterministiktir.

### ADR-012 — Arama Python tarafında
SQLite `LOWER()` Türkçe `İ/ı` ve aksanları doğru katlamaz. Veri küçük (yüzlerce satır) olduğundan kayıtlar çekilip `search.py` ile normalize edilerek puanlanır. Binlerce ürün için FTS5 + normalize sütun önerilir (KNOWN_LIMITATIONS).

### ADR-013 — Liste aramaları: JSON yerine HTML parçası; kritik stok/hızlı hareket/global arama: JSON API
Tablo satırlarını hem Jinja hem JS'te render etmek kod tekrarı olurdu. Tablo araması aynı route'tan `X-Partial` başlığıyla HTML parçası alır. Öneride taahhüt edilen JSON API (kritik stok) ve global arama, hızlı stok hareketi gerçek JSON uç noktalarıdır.

### ADR-014 — Teslim sunucusu Waitress
Flask geliştirme sunucusu üretim için değildir ve uyarı basar. Waitress saf Python'dur, Windows'ta derleme gerektirmez.

### ADR-015 — Grafikler kütüphanesiz SVG
Chart.js gibi bir kütüphane yerine iki basit grafik (yatay çubuk, gruplu sütun) vanilla JS ile SVG olarak çizilir: bağımlılık yok, CSP uyumlu, öğrencinin açıklayabileceği ~150 satır.

### ADR-016 — Fontlar ve ikonlar yerel
Manrope (OFL-1.1) ve JetBrains Mono (OFL-1.1) woff2 dosyaları `app/static/fonts`; Lucide ikonları (ISC) tek SVG sprite. Lisanslar ilgili klasörde.

### ADR-017 — E2E testleri pytest + Playwright senkron API, eklentisiz
`pytest-playwright` eklentisi yerine kendi fixture'larımız: canlı sunucu ayrı thread'de, geçici DB ile. Daha az bağımlılık, açık akış.

### ADR-018 — Ürünün son hareketinden eski tarihli hareket kabul edilmez (denetim düzeltmesi)
Önceki sürümde geri tarihli hareket kaydedilebiliyordu. `onceki_stok/sonraki_stok` kayıt anındaki stoğu tuttuğu için, tarih sırasıyla listelenen geçmişte zincir kopuyor ve rapor mantıksız görünüyordu (denetimde 50 gün geri tarihli kayıtla yeniden üretildi). Karar: aynı gün ve sonrası serbest; daha eski tarih `409/422` ile reddedilir, form tarih seçicisi `min` değerini ürünün son hareket tarihine ayarlar. Böylece kayıt sırası = tarih sırası ve zincir her iki sıralamada tutarlı. Geçmiş düzeltmesi bugünün tarihli ters hareketle yapılır.

### ADR-019 — Stok hareketi formunda tek kullanımlık form token'ı
Çift tıklama/yeniden gönderimde aynı hareket iki kez kaydediliyordu. İstemci tarafında gönder düğmeleri kilitlenir; sunucu tarafında her form bir `form_token` taşır ve kullanılmış token'lar bellekte (thread-güvenli, en fazla 5000) tutulur. Çerez tabanlı oturum aynı anda gelen iki istekte yetersiz kalacağı için sunucu belleği seçildi. Doğrulama hatasında token serbest bırakılır. Token göndermeyen istemciler (JSON API) bu kapsamda değildir; API'de düğme kilidi korur.

### ADR-020 — Tek "kritik stok" tanımı
Kritik = aktif ürün ve `stok_miktari <= kritik_esik` (tükenenler dahil). Panel, kenar çubuğu, kategori sayımı, durum filtresi, JSON API ve **arama** aynı tanımı kullanır. Denetimde arama ("kritik") tükenenleri dışarıda bırakıyordu; düzeltildi ve tüm göstergelerin eşitliği testle güvenceye alındı. Arşivdeki ürünler hiçbir metriğe girmez.

### ADR-021 — CSV dosyaları değiştirilmez; inceleme için ayrı Excel çalışma kitabı
Excel (Türkçe bölge ayarı) BOM'suz UTF-8 CSV'yi cp1254 ve noktalı virgül ayırıcıyla yorumladığı için Türkçe karakterler bozuluyor ve veriler tek sütunda görünüyordu. Uygulama CSV biçimine bağlı olduğundan dosyalara BOM eklenmedi ve ayırıcı değiştirilmedi (SHA-256 ile kanıtlandı). Bunun yerine `scripts/build_dataset_workbook.py` CSV'lerden tipli hücreli, sabit başlıklı, filtreli `Ornek_Isletme_Verileri.xlsx` üretir; eşdeğerlik testlerle doğrulanır.

### ADR-022 — Diyagramlar: SVG metin etiketleri, ≥2600 px PNG, vektörel kitapçık
Mermaid `htmlLabels` kapatıldı (etiketler `<foreignObject>` yerine SVG `<text>`): Word/PowerPoint/Inkscape uyumu. PNG'ler en az 2600 px genişlikte. Word'ün PDF dışa aktarımı görselleri ~200 dpi'ye indirdiği (DOCX'te tam çözünürlük korunur) ölçüldüğü için `Teknik_Diyagramlar.pdf` Chromium ile vektörel üretilir. Karmaşık sıralama diyagramı istek ve transaction olarak ikiye ayrıldı; modül diyagramı gerçek import satırlarından türetildi; sınıf diyagramı yalnızca koddaki sınıfları içerir.

### ADR-023 — Sunum python-pptx ile, yerel şekillerle
Sunum tekrar üretilebilir olsun ve sayılar test çıktılarından gelsin diye `scripts/build_presentation.py` ile üretilir. ERD, mimari ve kritik stok akışı düzenlenebilir PowerPoint şekilleridir; yalnızca uygulama ekran görüntüleri resimdir. Yazı tipi Windows'ta yerleşik Segoe UI (Türkçe tam). PDF ve slayt görüntüleri PowerPoint COM ile salt-okunur açılarak üretilir.
