# Başlangıç Kaydı (Final Quality Audit öncesi)

Tarih: 26.11.2026 13:23 · Denetim dalı: `release/final-quality-audit`

## Git
| Öğe | Değer |
|---|---|
| Başlangıç dalı | `main` (origin/main ile eşit) |
| Başlangıç commit'i | `2a5dc4c docs: record CI results and project status` |
| Commit edilmemiş değişiklik | Yok (çalışma ağacı temiz), stash yok |
| Uzak depo | `github.com/<kullanıcı>/kirtasiye-stok-yonetim-sistemi` (private) |
| Son CI | Çalışma 45720451545 — 3 iş başarılı |

## Kullanıcı veritabanı (`instance/stok.db`)
Veritabanı **salt-okunur** açılarak denetlendi; değişiklik yapılmadı.
| Kontrol | Sonuç |
|---|---|
| Yedek (SQLite backup API) | `instance/yedekler/stok-denetim-oncesi-20261126-132356.db` (180.224 bayt, git dışı) |
| `PRAGMA integrity_check` | ok |
| `PRAGMA foreign_key_check` | boş |
| Kayıtlar | 6 kategori, 49 ürün (kullanıcının eklediği `KLM-002 Dolma Kalem` dahil), 967 hareket, 0 arşiv |
| Stok = açılış + giriş − çıkış | 49/49 ürün tutarlı; hiçbir üründe birden fazla açılış yok |
| Hareket aritmetiği (önceki ± miktar = sonraki) | 0 ihlal |
| Hareket zinciri (her hareketin önceki stoğu = bir önceki hareketin sonraki stoğu) | 0 kopukluk |
| Kayıt sırasında geri tarihli hareket | 0 |
| Toplam stok değeri (bağımsız SQL) | 13.134.900 kuruş = 131.349,00 ₺ |

## Testler
`pytest --cov` → **225 passed in 74.82s**, kapsam %95 (934 ifade, 42 kapsanmayan). Ham çıktı: `docs/audit/baseline_pytest.txt`.
`scripts/check_encoding.py` → 109 dosya, 0 sorun.

## Çalışan uygulama
Kullanıcı veritabanının **kopyasıyla** başlatıldı (asıl dosyaya yazılmadı). 5 sayfa HTTP 200, konsol hatası yok. Görüntüler: `docs/audit/baseline/1440x900-*.jpg`.

## Sürümler
Python 3.13.9 · Flask 3.1.3 · SQLite 3.50.4 · Playwright 1.65.2 · Microsoft Word 16 (rapor PDF dönüşümü için mevcut).
