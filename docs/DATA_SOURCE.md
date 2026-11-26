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

## Lisans durumu (RC2'de resmî sayfalar yeniden incelendi — 26.11.2026)
| Kaynak | Bulgu |
|---|---|
| Tableau Public örnek veri sayfası (`public.tableau.com/app/learn/sample-data`) | Superstore'u "kurgusal bir şirket" verisi olarak sunar; veri setlerinin indirilip Tableau ile kullanılmasını önerir. **Lisans, kullanım şartı veya atıf koşulu belirtilmemiştir.** |
| Sayfanın bağlandığı Salesforce web sitesi kullanım şartları (`salesforce.com/company/legal/sfdc-website-terms-of-service/`), bölüm G | Siteye erişimin içerik üzerinde fikrî mülkiyet hakkı vermediği; sitedeki içeriğin, Salesforce'tan veya içerik sahibinden izin alınmadan ya da yasanın izin verdiği durumlar dışında kullanılamayacağı belirtilir. |
| Açık lisans (CC0, CC-BY, MIT, ODbL vb.) | **Bulunamadı.** Üçüncü taraf kopyalar (ör. Kaggle) lisansı "Unknown" olarak gösterir. |

Sonuç: **NOT VERIFIED** — yeniden dağıtım izni doğrulanamadı.
| Kullanım | Değerlendirme |
|---|---|
| Ham veri dosyası (`.xls`) | Pakete ve repoya **konulmadı**; kullanıcı resmî sayfadan kendisi indirir (`scripts/prepare_seed_data.py`). |
| Seçilen 48 kaydın kaynak kimliği ve İngilizce kaynak adı (`urunler.csv`, `urun_secimi.csv` izlenebilirlik sütunları) | Kaynaktan alınmış küçük bir alıntı; izin durumu NOT VERIFIED. |
| Türkçeleştirilmiş ürün adları ve türetilmiş ürün kodları | Kaynaktan türetilmiş; izin durumu NOT VERIFIED. |
| Sentetik TL fiyatlar, stoklar, eşikler, hareketler | Bu projede üretildi; kaynağa ait değildir. |
| Akademik kullanım ve müşteriye özel (private) ZIP teslimi | Sınırlı, ticari olmayan paylaşım; yine de şartlarda açık izin yoktur — risk düşük ama doğrulanmamıştır. |
| Public GitHub dağıtımı | **Yapılmamalı**: önce Salesforce'tan izin alınmalı ya da aşağıdaki bağımsız sentetik katalog alternatifi uygulanmalıdır. |

**Bağımsız sentetik veri alternatifi (gerekirse):** `data/seed/urun_secimi.csv` dosyasında Superstore kimliği ve kaynak adı yerine elle yazılmış genel kırtasiye ürünleri (ör. "Kurşun Kalem HB, 12'li") ve sabit tohumlu talep ağırlıkları kullanılır; `kaynak_*` sütunları kaldırılır. Uygulama yalnızca `data/seed/*.csv` sütun yapısına bağlı olduğundan kod değişikliği gerekmez (`docs/DATA_TRANSFORMATION.md` §6). Bu alternatif şu an **uygulanmamıştır**; karar kullanıcıya aittir.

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
