# Veritabanı Şeması

DDL: `app/schema.sql` · Sütun ayrıntıları: `docs/DATA_DICTIONARY.md` · İlişkiler: `docs/DATABASE_RELATIONS.md` · ERD: `docs/diagrams/ERD.mmd`

## Tasarım ilkeleri
1. **Üç tablo** (WÖ §6.3): `kategoriler`, `urunler`, `stok_hareketleri`. Ek tablo gerekmedi; stok durumu ve değer bir **görünüm** (`v_urun_durum`) ile hesaplanır, tabloda saklanmaz.
2. **Normalizasyon (3NF):** kategori adı ürün satırında tekrarlanmaz (FK). Hareket satırı ürün adını değil `urun_id`'yi tutar. `stok_degeri` ve `stok_durumu` türetilmiş olduğu için saklanmaz.
3. **Bilinçli tekrar (denormalizasyon):** `urunler.stok_miktari` hareketlerden hesaplanabilir; yine de her listede toplama yapmamak için saklanır. Tutarlılığı (a) aynı transaction'da güncelleme, (b) hareket satırındaki `onceki_stok/sonraki_stok` + CHECK, (c) `manage.py check` / `product_service.reconcile()` mutabakatı ile korunur.
4. **Para kuruş cinsinden INTEGER** (ADR-004).
5. **Savunma derinliği:** her iş kuralı hem Python'da (anlaşılır hata mesajı) hem DB'de (son savunma) uygulanır.

## Kısıtlar → iş kuralları
| İş kuralı | Python | Veritabanı |
|---|---|---|
| Negatif fiyat yok | `parse_price` | `CHECK (birim_fiyat_kurus >= 0)` |
| Negatif stok yok | koşullu UPDATE | `CHECK (stok_miktari >= 0)` |
| Çıkış stoğu aşamaz | `InsufficientStockError` | `UPDATE … WHERE stok_miktari >= ?` + CHECK |
| Miktar pozitif tam sayı | `parse_int(minimum=1)` | `CHECK (miktar > 0)` |
| Ürün kodu benzersiz | `_check_code_free` | `UNIQUE` + biçim CHECK |
| Geçersiz kategori yok | `_check_category` | `FOREIGN KEY` |
| Geçmişi olan ürün silinmez | `delete_or_archive` | `ON DELETE RESTRICT` |
| Ürünü olan kategori silinmez | `delete_category` | `ON DELETE RESTRICT` |
| Hareket aritmetiği | `insert_movement` | `CHECK (sonraki = onceki ± miktar)` |
| Tek açılış hareketi | `create_product` | kısmi UNIQUE indeks |
| Hareket defteri değiştirilemez | (arayüzde düzenleme yok) | `BEFORE UPDATE/DELETE` trigger |

## İndeksler
| İndeks | Amaç |
|---|---|
| `ix_urunler_kategori` | Kategori sayfası toplamları, FK denetimi |
| `ix_urunler_aktif_stok` | Kritik stok sorgusu |
| `ix_hareket_urun_tarih` | Ürün geçmişi, FK denetimi |
| `ix_hareket_tarih` | Panel günlük akış grafiği |
| `ux_hareket_tek_acilis` | Ürün başına tek ACILIS |

## Transaction ve eş zamanlılık
- Bağlantı `isolation_level=None`; transaction'lar `database.transaction()` ile açıkça yönetilir.
- `BEGIN IMMEDIATE`: yazma kilidi işlemin başında alınır → iki istek aynı anda "stok yeterli" kararı veremez.
- WAL modu: okuma istekleri yazmayı beklemez. `busy_timeout = 10 sn`.
- Test: 20 thread aynı anda 1'er adet çıkış → stok 10 ise tam 10 başarılı, 10 `InsufficientStockError` (`tests/integration/test_stock_service.py`).

## Silme davranışları
| İşlem | Sonuç |
|---|---|
| Hareketi olmayan ürünü sil | Kalıcı silinir |
| Hareketi olan ürünü sil | `aktif = 0` (arşiv); geri alınabilir |
| Ürünü olan kategoriyi sil | Reddedilir (409 / hata mesajı) |
| Hareketi sil/düzenle | DB trigger'ı reddeder; düzeltme ters hareketle yapılır |
| Kategori `id` güncelleme | `ON UPDATE CASCADE` (uygulama id değiştirmez; tutarlılık için) |

## Kalıcılık ve kurulum
Dosya: `instance/stok.db` (git dışı). Şema `CREATE … IF NOT EXISTS` ile her başlatmada güvenle uygulanır. Örnek veri yalnızca veritabanı **boşsa** yüklenir. Sıfırlama sadece `manage.py reset --onay` + "SIFIRLA" onayıyla ve otomatik yedekle yapılır.
