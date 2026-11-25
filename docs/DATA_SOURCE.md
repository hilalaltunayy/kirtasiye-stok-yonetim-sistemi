# Veri Kaynağı

## Kaynak
| Özellik | Değer |
|---|---|
| Ad | Tableau "Sample - Superstore" |
| Yayıncı | Tableau (Salesforce) — Tableau Desktop ile gelen ve Tableau Public'te sunulan örnek veri |
| Erişim sayfası | https://public.tableau.com/app/learn/sample-data |
| İndirme adresi | https://public.tableau.com/app/sample-data/sample_-_superstore.xls |
| Erişim tarihi | 26.11.2026 |
| Dosya | `Sample - Superstore.xls`, 3.422.208 bayt, Excel 97-2003 (BIFF) |
| SHA-256 | `5045ed4fec49cae2cc0dfc5ab0d204ba09efa767fe00c996822499e8cc42fbbd` |
| Sürüm | Dosya meta verisi: oluşturma 16.04.2020, son kayıt 09.10.2025. Sipariş tarihleri 03.01.2023 – 30.12.2026 aralığında (eski sürümlerdeki 2014–2017 aralığından farklı, güncellenmiş sürüm) |
| İçerik | Kurgusal bir ABD perakendecisinin sipariş satırları (gerçek şirket verisi değildir) |
| Konum (yerel) | `data/raw/Sample - Superstore.xls` — **git dışı** |

## Lisans durumu
Tableau'nun örnek veri sayfası veri setlerinin indirilip Tableau ile kullanılmasını sunmaktadır; ancak bu dosya için **açık bir yeniden dağıtım lisansı bulunamadı** (bkz. `docs/OPEN_ISSUES.md` OI-05). Bu nedenle:
- Ham dosya repoya eklenmez; kurulum için gerekli değildir.
- Repoda yalnızca seçilen 48 ürünün kaynak kimliği, kaynak adı (izlenebilirlik için) ve bizim ürettiğimiz Türkçe adlar ile sentetik alanlar bulunur.

## Yapı (programatik profil — `scripts/prepare_seed_data.py`)
| Sayfa | Satır | Sütun |
|---|---|---|
| Orders | 10.194 | 21 |
| People | 4 | 2 |
| Returns | 296 | 2 |

Orders sütunları: Row ID, Order ID, Order Date, Ship Date, Ship Mode, Customer ID, Customer Name, Segment, Country/Region, City, State/Province, Postal Code, Region, **Product ID, Category, Sub-Category, Product Name**, Sales, Quantity, Discount, Profit.
Bu projede yalnızca kalın sütunlar ve `Quantity` (talep ağırlığı için) kullanıldı. Müşteri adı gibi kişisel görünümlü alanlar (kurgusal olsa da) kullanılmadı.

Kategoriler: Office Supplies 6.128 satır, Furniture 2.201, Technology 1.865.
Office Supplies alt kategorileri: Binders 1.548, Paper 1.384, Storage 856, Art 821, Appliances 474, Labels 368, Envelopes 256, Fasteners 229, Supplies 192.

## Veri kalitesi bulguları
| Bulgu | Ölçüm | Uygulanan işlem |
|---|---|---|
| Aynı `Product ID` birden fazla ürün adına bağlı | Tüm veri: 15+ ID; seçilen ürünlerden 5'i | Seçim (ID + ad) çiftiyle yapılır (`kaynak_ad_ipucu`) |
| Aynı ürün adı birden fazla ID'de | 17 ad | Seçim ID bazlı olduğundan etkisi yok |
| Ürün adlarında bölünmez boşluk (U+00A0) | 92 karakter | Normal boşluğa çevrildi |
| Eksik değer | 0 | — |
| Tekrarlanan Row ID | 0 | — |
| Yapıştırıcı/tutkal alt kategorisi | Yok | "Yapıştırıcılar" kategorisi oluşturulmadı |
| Ürün adlarında `é`, `”` gibi karakterler | 59 ad | Doğru Unicode; Windows konsolunda bozuk göründü (kaynak hatası değil) |

## Kaynak olmayan (sentetik) alanlar
Fiyat (₺), açılış stoğu, kritik eşik, stok hareketleri — bkz. `docs/DATA_TRANSFORMATION.md`.
Superstore `Sales` değerleri ABD doları cinsinden indirimli satır tutarlarıdır; **TL birim fiyat olarak kullanılmamıştır.**
