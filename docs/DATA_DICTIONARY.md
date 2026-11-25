# Veri Sözlüğü

## 1. Veritabanı tabloları

### `kategoriler`
| Sütun | Tip | Boş? | Kural | Açıklama |
|---|---|---|---|---|
| id | INTEGER | Hayır | PK, AUTOINCREMENT | Kategori kimliği |
| ad | TEXT | Hayır | UNIQUE (NOCASE), 2–60 karakter | Kategori adı |
| aciklama | TEXT | Hayır | ≤200 karakter, varsayılan '' | Kısa açıklama |
| olusturma_zamani | TEXT | Hayır | Varsayılan yerel zaman | `YYYY-MM-DD HH:MM:SS` |

### `urunler`
| Sütun | Tip | Boş? | Kural | Açıklama |
|---|---|---|---|---|
| id | INTEGER | Hayır | PK | Ürün kimliği |
| urun_kodu | TEXT | Hayır | UNIQUE, 3–20, yalnızca `A–Z 0–9 -`, büyük harf | Stok kodu (ör. `AR-03514`) |
| ad | TEXT | Hayır | 2–120 karakter | Ürün adı |
| kategori_id | INTEGER | Hayır | FK → kategoriler.id, RESTRICT | Kategori |
| birim_fiyat_kurus | INTEGER | Hayır | 0 – 100.000.000 | Birim fiyat (kuruş). 12,50 ₺ = 1250 |
| stok_miktari | INTEGER | Hayır | ≥ 0, varsayılan 0 | Güncel stok (yalnızca hareketlerle değişir) |
| kritik_esik | INTEGER | Hayır | 0 – 100.000, varsayılan 5 | Stok bu değere eşit/altındaysa kritik |
| aciklama | TEXT | Hayır | ≤500 | Not |
| aktif | INTEGER | Hayır | 0/1, varsayılan 1 | 0 = arşivde |
| olusturma_zamani, guncelleme_zamani | TEXT | Hayır | Trigger ile güncellenir | Zaman damgaları |

### `stok_hareketleri`
| Sütun | Tip | Boş? | Kural | Açıklama |
|---|---|---|---|---|
| id | INTEGER | Hayır | PK | Hareket kimliği |
| urun_id | INTEGER | Hayır | FK → urunler.id, RESTRICT | Ürün |
| hareket_tipi | TEXT | Hayır | `ACILIS`, `GIRIS`, `CIKIS` | Açılış / giriş / çıkış |
| miktar | INTEGER | Hayır | 1 – 1.000.000 | Pozitif adet |
| onceki_stok | INTEGER | Hayır | ≥ 0 | Hareketten önceki stok |
| sonraki_stok | INTEGER | Hayır | ≥ 0, `= onceki ± miktar` | Hareketten sonraki stok |
| islem_tarihi | TEXT | Hayır | `YYYY-MM-DD` (GLOB) | İşlemin gerçekleştiği gün |
| aciklama | TEXT | Hayır | ≤200 | Not (tedarikçi, sipariş…) |
| kayit_zamani | TEXT | Hayır | Varsayılan yerel zaman | Kaydın sisteme girildiği an |

### Görünüm `v_urun_durum`
`urunler` + `kategori_adi` + `stok_degeri_kurus` (= stok × fiyat) + `stok_durumu` (`TUKENDI` stok=0, `KRITIK` stok ≤ eşik, `YETERLI`).

## 2. Seed CSV dosyaları (`data/seed/`, UTF-8)
| Dosya | Sütunlar | Kaynak/Sentetik |
|---|---|---|
| kategoriler.csv | ad, aciklama, kaynak_alt_kategoriler | Elle (eşleştirme belgeli) |
| urun_secimi.csv | kaynak_urun_id, kaynak_ad_ipucu, kategori, urun_adi_tr, fiyat_min_tl, fiyat_max_tl | Elle seçim + çeviri |
| urunler.csv | urun_kodu, ad, kategori, birim_fiyat, kritik_esik, acilis_stogu, acilis_gun_once | Türetilmiş + **sentetik** |
| | kaynak_urun_id, kaynak_urun_adi, kaynak_alt_kategori, kaynak_toplam_adet, kaynak_siparis_sayisi | **Kaynaktan** (izlenebilirlik; DB'ye yazılmaz) |
| | son_stok_beklenen | Simülasyon sonucu (test için) |
| hareketler.csv | urun_kodu, hareket_tipi, miktar, gun_once, aciklama | **Sentetik** |
| seed_meta.json | kaynak özeti, parametreler, beklenen sonuçlar | Üretim kaydı |

## 3. Arayüz biçimleri
Para `1.234,50 ₺` · Sayı `1.234` · Tarih `26.11.2026` · Durum etiketleri: Tükendi / Kritik / Yeterli · Hareket: Açılış / Giriş / Çıkış.
