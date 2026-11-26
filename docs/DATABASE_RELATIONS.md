# Tablo İlişkileri

| İlişki | Kardinalite | FK | Silme | Güncelleme | Açıklama |
|---|---|---|---|---|---|
| kategoriler → urunler | 1 : 0..N | `urunler.kategori_id` (NOT NULL) | RESTRICT | CASCADE | Her ürün tam olarak bir kategoriye aittir; kategori boş olabilir |
| urunler → stok_hareketleri | 1 : 0..N | `stok_hareketleri.urun_id` (NOT NULL) | RESTRICT | CASCADE | Her hareket tam olarak bir ürüne aittir; yeni ürünün hareketi olmayabilir (açılış 0 ise) |
| urunler → stok_hareketleri (ACILIS) | 1 : 0..1 | kısmi UNIQUE indeks | — | — | Ürün başına en fazla bir açılış hareketi |

Katılım: `urunler` her iki ilişkide **zorunlu** taraf (FK NOT NULL); `kategoriler` ve `urunler` "bir" tarafında **isteğe bağlı** (0..N).

## Neden çok-çok (M:N) yok?
Bir ürünün birden çok kategoriye ait olması iş senaryosunda gerekmedi (WÖ §6.3). Gerekirse `urun_kategori(urun_id, kategori_id)` ara tablosu eklenir.

## Türetilen ilişkisel sorgular
- Kategori özeti: `kategoriler LEFT JOIN urunler … GROUP BY k.id` → boş kategoriler de listelenir.
- Mutabakat: `urunler LEFT JOIN stok_hareketleri … HAVING stok_miktari <> SUM(±miktar)`.
- Hareket listesi: `stok_hareketleri JOIN urunler JOIN kategoriler` (üç tablo).

## ERD ve UML ayrımı
- **ERD** (`docs/diagrams/ERD.mmd`) veri modelini gösterir: varlıklar, öznitelikler, PK/FK, kardinalite.
- **UML** (`docs/diagrams/UML_moduller.mmd`, `UML_siniflar.mmd`) kod yapısını gösterir: modül bağımlılıkları ve koddaki gerçek sınıflar. Tablolar sınıf değildir; uygulamada ORM yoktur.
