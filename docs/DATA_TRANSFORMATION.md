# Veri Dönüşümü

Komut: `python scripts/prepare_seed_data.py` (geliştirici bağımlılığı `xlrd` gerekir).
Aynı girdilerle her çalıştırmada **byte-eşit** çıktı üretir (MD5 ile doğrulandı). Parametreler `data/seed/seed_meta.json` içinde kayıtlıdır.

## Akış
```
data/raw/Sample - Superstore.xls ─┐
data/seed/urun_secimi.csv ────────┼─► prepare_seed_data.py ─► data/seed/urunler.csv
data/seed/kategoriler.csv (elle)  ┘                         ─► data/seed/hareketler.csv
                                                            ─► data/seed/seed_meta.json
                                     manage.py seed ◄──────────┘  (servis katmanı üzerinden DB'ye)
```

## 1. Seçim (elle, belgeli)
`data/seed/urun_secimi.csv`: 48 ürün. Ölçütler: kırtasiye dükkânında satılabilir olması (dolap, raf, dolap kilidi gibi mobilya nitelikli Storage ürünleri ve Appliances hariç), adın ürünü tanımlaması ("Xerox 1908" gibi yalnızca model numarası olan adlar hariç), her alt kategoriden temsil.

## 2. Kategori eşleştirmesi
| Bizim kategori | Superstore alt kategorisi | Ürün |
|---|---|---|
| Kalem ve Yazım Araçları | Art | 9 |
| Defter ve Kâğıt | Paper | 9 |
| Dosyalama Ürünleri | Binders | 7 |
| Arşivleme Ürünleri | Storage | 6 |
| Ofis Gereçleri | Fasteners + Supplies | 9 |
| Etiket ve Zarflar | Labels + Envelopes | 8 |

## 3. Türkçeleştirme
Ürün adları yapay zekâ asistanı tarafından elle çevrildi (otomatik çeviri servisi kullanılmadı). Kurallar: marka/model korunur; ürün türü Türkçe karşılığıyla yazılır; ABD ölçüleri (ör. `5 1/4"X8 1/2"`) çıkarılır; paket bilgisi Türkçe biçimde verilir ("12'li"). Örnek: `Crayola Anti Dust Chalk, 12/Pack` → `Crayola Tozsuz Tebeşir, 12'li`. Çeviriler öğrenci tarafından gözden geçirilmelidir (bkz. LEARNING_AND_PRESENTATION_GUIDE).

## 4. Türetilen alanlar
| Alan | Kural |
|---|---|
| `urun_kodu` | `{alt kategori kodu}-{Product ID son 5 hane}` → `OFF-AR-10003514` → `AR-03514` |
| `kaynak_toplam_adet` | Kaynakta (ID, ad) çiftinin toplam `Quantity` değeri (2023–2026) |
| günlük talep (λ) | `kaynak_toplam_adet / 1460 × 30` — 4 yıllık talep küçük dükkân ölçeğine çekilir |

## 5. Sentetik alanlar (RNG tohumu `20261126`)
| Alan | Kural |
|---|---|
| `birim_fiyat` (₺) | `urun_secimi.csv`'deki ürün türüne göre belirlenen [min, max] TL aralığından düzgün dağılımla, 0,50 ₺ adımına yuvarlanır. Aralıklar 2026 Türkiye kırtasiye raf fiyatlarına dair genel bir tahmindir, piyasa verisi değildir. |
| `kritik_esik` | `max(3, round(λ × 10))` — yaklaşık 10 günlük talep |
| `acilis_stogu` | `round(λ × 30) + U(5, 15)` |
| Hareketler | 60 günlük simülasyon: her gün stok ≤ eşikse %45 (son 12 gün %15) olasılıkla tedarik (`GIRIS`, eşiğin 3 katına tamamlayan 5'in katı); %30 olasılıkla satış (`CIKIS`, Poisson(λ/0,3), stoğu aşamaz). Miktar ≥ eşik ise "Kurumsal sipariş", değilse "Perakende satış". |
| Tarih | `gun_once` (bugünden kaç gün önce) olarak saklanır; yüklemede gerçek tarihe çevrilir (ADR-011). |

Sonuç (seed_meta.json): 48 ürün, 916 hareket + 48 açılış, 8 kritik / 1 tükenmiş ürün beklenir — `manage.py check` ve testler bunu doğrular.

## 6. Veri kaynağını değiştirme
Uygulama ham veriye bağlı değildir. Başka bir katalog için `data/seed/kategoriler.csv`, `urunler.csv`, `hareketler.csv` dosyalarını aynı sütunlarla hazırlamak yeterlidir (`docs/DATA_DICTIONARY.md` §2). Yükleyici önce dosyaları bellekte doğrular (negatif stok, bilinmeyen kategori, tekrarlı kod) ve hata varsa hiçbir şey yazmaz.

## 7. Karşılaşılan hata
İlk sürüm hareketleri `(gün, ürün, tip)` ile sıralıyordu; aynı gün içinde `CIKIS` alfabetik olarak `GIRIS`'ten önce geldi ve yükleme negatif stok kuralına takıldı. Çözüm: yalnızca güne göre kararlı sıralama (PROJECT_LOG 26.11.2026).
