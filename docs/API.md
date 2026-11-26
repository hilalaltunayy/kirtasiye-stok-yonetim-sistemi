# JSON API

Taban adres: `http://127.0.0.1:<port>/api` · Yanıtlar UTF-8 JSON (`ensure_ascii=False`; Türkçe karakterler kaçışsız).
Hata gövdesi her zaman: `{"hata": "<Türkçe mesaj>", "alanlar": {"<alan>": "<mesaj>"}?}`.
Yazma isteklerinde `X-CSRF-Token` başlığı zorunludur (değer: sayfadaki `<body data-csrf>`).
Uygulama: `app/routes/api.py` · Testler: `tests/integration/test_api.py`.

## GET `/api/kritik-stok`
Stoğu kritik eşiğe eşit veya altında olan aktif ürünler; tükenenler önce, sonra stok/eşik oranı artan.
Kullanım: kenar çubuğu uyarısı (60 sn'de bir ve sekme görünür olduğunda), panel kritik listesi.
```json
{ "sayi": 8, "tukenen": 1,
  "urunler": [ { "id": 48, "urun_kodu": "EN-03160", "ad": "Pastel Pembe Zarf", "kategori": "Etiket ve Zarflar",
                 "kategori_id": 6, "birim_fiyat_kurus": 9000, "birim_fiyat": "90,00 ₺",
                 "stok_miktari": 0, "kritik_esik": 3, "stok_durumu": "TUKENDI",
                 "stok_durumu_etiket": "Tükendi", "aktif": true, "url": "/urunler/48/duzenle" } ] }
```

## GET `/api/panel`
Panel metrikleri, kategori dağılımı, son 30 günlük giriş/çıkış serisi, mutabakat hata sayısı. Hızlı stok hareketinden sonra paneli yenilemek için kullanılır.
```json
{ "metrikler": { "urun_cesidi": 48, "toplam_stok": 688, "stok_degeri_kurus": 11984900,
                 "stok_degeri": "119.849,00 ₺", "kritik_sayisi": 8, "tukenen_sayisi": 1,
                 "kategori_sayisi": 6, "arsiv_sayisi": 0 },
  "kategori_dagilimi": [ { "id": 4, "ad": "Arşivleme Ürünleri", "stok_degeri_kurus": 4530600, "stok_degeri": "45.306,00 ₺",
                           "toplam_stok": 99, "urun_sayisi": 6, "kritik_urun_sayisi": 1 } ],
  "gunluk_akis": [ { "tarih": "2026-10-28", "giris": 35, "cikis": 38, "etiket": "28 Eki" } ],
  "akis_toplam": { "giris": 995, "cikis": 1032 },
  "mutabakat_hata_sayisi": 0 }
```

## GET `/api/arama?q=<sorgu>`
Global arama (üst çubuk). En fazla 6 ürün, 4 kategori, 5 hareket; ilgililik sırasıyla. Boş sorgu boş listeler döndürür.
```json
{ "sorgu": "zarf", "urunler": [ …ürün nesnesi… ],
  "kategoriler": [ { "id": 6, "ad": "Etiket ve Zarflar", "urun_sayisi": 8, "url": "/urunler?kategori=6" } ],
  "hareketler": [ { "id": 950, "urun_id": 46, "urun_adi": "Redi-Strip Silikon Bantlı Zarf No:10",
                    "hareket_tipi": "CIKIS", "hareket_etiket": "Çıkış", "miktar": 2, "onceki_stok": 24,
                    "sonraki_stok": 22, "islem_tarihi": "2026-11-26", "islem_tarihi_tr": "26.11.2026",
                    "aciklama": "Perakende satış", "url": "/stok-hareketleri?urun=46" } ] }
```

## GET `/api/urunler/<id>`
Tek ürün (ürün nesnesi). Yoksa `404 {"hata": "Ürün bulunamadı."}`.

## POST `/api/stok-hareketleri`
Hızlı stok hareketi. Gövde:
```json
{ "urun_id": 12, "hareket_tipi": "GIRIS", "miktar": 10, "islem_tarihi": "2026-11-26", "aciklama": "Tedarikçi teslimatı" }
```
`hareket_tipi`: `GIRIS` | `CIKIS` · `islem_tarihi` isteğe bağlı (varsayılan bugün; gelecek tarih ve ürünün son hareket tarihinden eski tarih olamaz — ADR-018).

| Durum | Ne zaman | Gövde |
|---|---|---|
| 201 | Kaydedildi | `{"mesaj", "hareket": {…}, "urun": {…güncel ürün…}}` |
| 400 | JSON değil / nesne değil / CSRF eksik | `{"hata"}` |
| 404 | Ürün yok | `{"hata", "alanlar": {"urun_id"}}` |
| 409 | Yetersiz stok, arşivdeki ürün veya son hareketten eski tarih | `{"hata", "alanlar": {"miktar" \| "urun_id" \| "islem_tarihi"}}` |
| 422 | Alan doğrulama hatası | `{"hata", "alanlar": {...}}` |
| 405 | Yanlış HTTP yöntemi | `{"hata"}` |

İşlem atomiktir: stok güncellemesi ve hareket kaydı aynı transaction'da yapılır (bkz. DATABASE_SCHEMA).

## Sayfa uç noktaları (HTML)
| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/` | Gösterge paneli |
| GET | `/urunler?q=&durum=kritik\|tukendi\|yeterli&kategori=&arsiv=1&sirala=&yon=artan\|azalan&sayfa=` | Ürün listesi. `X-Partial: 1` başlığıyla yalnızca tablo parçası |
| GET/POST | `/urunler/yeni`, `/urunler/<id>/duzenle` | Ürün formu (hata: 422) |
| POST | `/urunler/<id>/sil`, `/urunler/<id>/geri-al` | Sil/arşivle, arşivden çıkar |
| GET | `/kategoriler?q=` | Kategori listesi |
| GET/POST | `/kategoriler/yeni`, `/kategoriler/<id>/duzenle` | Kategori formu |
| POST | `/kategoriler/<id>/sil` | Kategori sil (ürünü varsa reddedilir) |
| GET | `/stok-hareketleri?q=&tip=giris\|cikis\|acilis&urun=&sirala=&sayfa=` | Hareket geçmişi |
| GET/POST | `/stok-hareketleri/yeni?urun=&tip=` | Stok giriş/çıkış formu |
