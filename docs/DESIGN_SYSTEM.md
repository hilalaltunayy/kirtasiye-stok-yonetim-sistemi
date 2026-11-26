# Tasarım Sistemi

Kaynak: `app/static/css/tokens.css` (token'lar) ve `app/static/css/app.css` (bileşenler). Bileşenler sabit renk/boşluk değeri kullanmaz; yalnızca token'lara başvurur.

## İlke
"Gece mesaisinde stok sayan dükkân sahibi" için **veri yoğun ama sakin** bir arayüz: koyu lacivert katmanlı yüzeyler, tek bir kontrollü sarı vurgu (eylem ve aktif durum), anlamı olan renkler yalnızca durum bildirmek için. Hazır yönetim paneli şablonu kullanılmadı; düzen işletmenin önceliklerine göre kuruldu: önce **para** (stok değeri), sonra **risk** (kritik stok), sonra **akış** (giriş/çıkış), sonra **ayrıntı**.

## Renk token'ları ve ölçülen kontrast (WCAG 2.1)
Oranlar `#0e1930` (surface-1, kart zemini) üzerinde hesaplandı (göreli parlaklık formülü, PROJECT_LOG P4).

| Token | Değer | Kullanım | Kontrast |
|---|---|---|---|
| `--c-bg` | #08101f | Sayfa zemini | — |
| `--c-surface-1/2/3` | #0e1930 / #13223f / #1a2c50 | Kart / girdi, tablo başlığı / hover | — |
| `--c-text-1` | #e9eef8 | Birincil metin | 15.0:1 |
| `--c-text-2` | #a8b5cc | İkincil metin | 8.5:1 |
| `--c-text-3` | #8794ad | Etiket, yardımcı metin | 5.7:1 (surface-3 üzerinde 4.5:1) |
| `--c-accent` | #f5c84c | Aktif menü, birincil düğme, odak halkası | 11.0:1 |
| `--c-accent-ink` | #1a1405 | Sarı zemin üstü metin | 11.6:1 |
| `--c-success` | #3fd08f | "Yeterli" durum | 8.9:1 |
| `--c-warning` | #f5a524 | "Kritik" durum (amber) | 8.6:1 |
| `--c-danger` | #ff7a7a | "Tükendi", hata | 6.9:1 |
| `--c-blue` / `--c-in` | #6f9bff / #4cc3ff | Bağlantı / grafik: giriş | 6.5:1 / 8.8:1 |
| `--c-out` | #f5c84c | Grafik: çıkış | 11.0:1 |

axe-core denetimi 6 sayfada "serious/critical" ihlal bulmadı (`tests/e2e/test_visual_a11y.py`).

## Tipografi
- **Manrope** (değişken, 200–800): arayüz. Türkçe harfler latin + latin-ext alt kümeleriyle tam desteklenir; `unicode-range` ile yalnızca gereken dosya yüklenir.
- **JetBrains Mono**: ürün kodları (`AR-03514`) — karakterlerin karışmaması için.
- Sayılar `font-variant-numeric: tabular-nums` → tablolarda basamaklar hizalı.
- Ölçek: 12 / 13 / 15 (gövde) / 17 / 22 / 28 px; panel değeri `clamp(2.1rem, …, 3.1rem)`.
- Büyük harf etiketler (`.eyebrow`, tablo başlıkları) 0.08em harf aralığıyla.

## Boşluk, yarıçap, yükselti
- Boşluk 4 px tabanlı: `--sp-1` (4) … `--sp-12` (48).
- Yarıçap: 6 / 10 / 14 / 20 px, hap 999 px.
- Yükselti 3 kademe: `--shadow-1` (iç ince çizgi), `--shadow-2` (kart), `--shadow-3` (diyalog, açılır panel).

## Cam (glassmorphism) — seçici kullanım
Yalnızca **üst üste binen** katmanlarda: üst çubuk, global arama paneli, diyaloglar, bildirimler (`backdrop-filter: blur`). Kartlar ve tablolar okunabilirlik için opak degrade yüzey kullanır.

## Hareket
- Süreler: 120 / 200 / 420 ms; `--ease-out` (cubic-bezier(.22,1,.36,1)).
- Kullanım: sayfa girişi, diyalog açılış/kapanış, bildirim kayması, kritik liste sıralı belirme, grafik çubuklarının büyümesi, stok çubuklarının dolması.
- `prefers-reduced-motion: reduce` → tüm süreler 0.

## Bileşenler
Düğme (birincil/ikincil/hayalet/tehlike/ikon), kart, rozet (Yeterli/Kritik/Tükendi/Arşivde), hareket etiketi (Giriş/Çıkış/Açılış), segment filtre, çip, stok çubuğu, tablo (sıralanabilir başlık, mobilde kart görünümü), sayfalama, form alanı (etiket, ipucu, hata), tip seçici (Giriş/Çıkış), stok önizlemesi, boş durum, diyalog, bildirim, global arama paneli, grafik ipucu.

## Duyarlı kurallar
| Genişlik | Davranış |
|---|---|
| > 1280 | Kenar çubuğu sabit; panel 12 sütun (değer 7 + kritik 5, …) |
| ≤ 1280 | Panel kartları tam genişlik / 6+6 |
| ≤ 1320 ve > 720 | Tablolarda ikincil sütunlar (`col-opt`: eşik, stok değeri, açıklama) gizlenir |
| ≤ 1024 | Kenar çubuğu çekmece menüye dönüşür (☰) |
| ≤ 720 | Tablolar etiketli kartlara dönüşür; düğme metinleri ikona iner |

Doğrulama: 1920×1080, 1440×900, 1366×768, 1280×720, 768×1024, 390×844 — yatay taşma ve tablo kaydırması yok (otomatik test). Görüntüler: `docs/screenshots/`.

## Mikro metin
İşlev odaklı, kısa: "Stok gir", "Kaydet ve yeni ekle", "Yetersiz stok: mevcut 8 adet". Slogan ve dekoratif açıklama kullanılmaz.
