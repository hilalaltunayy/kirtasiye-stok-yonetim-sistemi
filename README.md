# Küçük İşletmeler İçin Stok Yönetim Sistemi

*Inventory Management System for Small Businesses* — Web Programlama dersi dönem projesi.

Küçük bir kırtasiye işletmesinin ürün, kategori ve stok hareketlerini tek yerden yöneten, Flask + Jinja2 + SQLite tabanlı web uygulaması. Arayüz tamamen Türkçedir, internet bağlantısı olmadan çalışır.

![Gösterge paneli](docs/screenshots/1440x900-panel.jpg)

## Özellikler
- **Gösterge paneli:** toplam stok değeri, ürün çeşidi, stok adedi, kritik/tükenen ürünler, son 30 gün giriş-çıkış grafiği, kategori bazında değer, son hareketler, stok mutabakatı göstergesi — tümü canlı sorgulardan.
- **Ürünler:** ekleme, düzenleme, silme (geçmişi olan ürün arşivlenir), benzersiz ürün kodu, stok durumu, sıralama, sayfalama.
- **Kategoriler:** CRUD, kategori başına ürün sayısı, stok adedi ve değeri; ürünü olan kategori silinemez.
- **Stok hareketleri:** açılış / giriş / çıkış, yetersiz stok uyarısı, işlem sonrası stok önizlemesi, değiştirilemez hareket geçmişi.
- **Arama:** Türkçe karakter duyarsız ("kâğıt" = "kagit"), çok kelimeli, ilgililik sıralı, yazarken güncellenen tablo araması ve `Ctrl+K` global arama.
- **JSON API:** kritik stok uyarısı, panel verisi, global arama, hızlı stok hareketi (`docs/API.md`).

## Kurulum (Windows)
**Ön koşul:** Python 3.11 veya üstü (önerilen 3.13; 3.11–3.13 CI'da test edilir) — [python.org](https://www.python.org/downloads/). Kurarken "Add python.exe to PATH" seçeneğini işaretleyin. İlk kurulumda bağımlılıkları indirmek için internet gerekir.

1. `KURULUM.bat` — sanal ortamı oluşturur, bağımlılıkları kurar, veritabanını hazırlar ve (yalnızca boşsa) örnek veriyi yükler. Tekrar çalıştırmak veriyi silmez.
2. `BASLAT.bat` — uygulamayı `http://127.0.0.1:5050` adresinde başlatır ve tarayıcıyı açar. Port doluysa sıradakini seçer. Durdurmak için pencerede `Ctrl+C`.
3. `TEST_ET.bat` — tüm testleri çalıştırır (`--hizli`: tarayıcı testleri hariç).

Klasör yolunda boşluk ve Türkçe karakter bulunabilir. Ayrıntı: [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

### Diğer sistemler / elle
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\...
python manage.py init-db && python manage.py seed
python run.py
```
Sıfırlama (yedek alır, tüm veriyi siler): `python manage.py reset --onay`

## Teknolojiler
Python 3.13 · Flask 3.1 · Jinja2 · SQLite (`sqlite3`) · Waitress · HTML5 · CSS3 (Grid/Flexbox, custom properties) · Vanilla JavaScript (ES modülleri) · Pytest · Playwright · axe-core. Yazı tipleri (Manrope, JetBrains Mono — OFL) ve ikonlar (Lucide — ISC) yereldir.

## Belgeler
| Konu | Dosya |
|---|---|
| Gereksinimler ve izlenebilirlik | [REQUIREMENTS.md](REQUIREMENTS.md), [docs/REQUIREMENTS_TRACEABILITY.md](docs/REQUIREMENTS_TRACEABILITY.md) |
| Mimari ve kararlar | [ARCHITECTURE.md](ARCHITECTURE.md), [docs/DECISIONS.md](docs/DECISIONS.md) |
| Veritabanı | [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md), [docs/DATABASE_RELATIONS.md](docs/DATABASE_RELATIONS.md), [docs/diagrams/ERD.mmd](docs/diagrams/ERD.mmd) |
| Veri kaynağı | [docs/DATA_SOURCE.md](docs/DATA_SOURCE.md), [docs/DATA_TRANSFORMATION.md](docs/DATA_TRANSFORMATION.md), [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) |
| API | [docs/API.md](docs/API.md) |
| Tasarım sistemi | [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) |
| Testler ve denetim | [docs/TEST_REPORT.md](docs/TEST_REPORT.md), [docs/audit/AUDIT_REPORT.md](docs/audit/AUDIT_REPORT.md), [docs/ACADEMIC_COMPLIANCE.md](docs/ACADEMIC_COMPLIANCE.md) |
| Kullanım / öğrenme / sunum | [docs/USER_GUIDE.md](docs/USER_GUIDE.md), [docs/LEARNING_AND_PRESENTATION_GUIDE.md](docs/LEARNING_AND_PRESENTATION_GUIDE.md), [başlangıç rehberi](docs/guide/baslangic_rehberi.html), [sunum ve demo rehberi](docs/guide/sunum_anlatim_ve_demo_rehberi.html) |
| Sınırlılıklar / açık konular | [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md), [docs/OPEN_ISSUES.md](docs/OPEN_ISSUES.md) |
| Yapay zekâ katkısı | [docs/AI_ASSISTANCE.md](docs/AI_ASSISTANCE.md) |

## Örnek veri
Ürün adları ve kategori eşleştirmesi Tableau "Sample - Superstore" veri setinin *Office Supplies* kategorisinden türetilmiş ve Türkçeleştirilmiştir. **Fiyatlar (₺), stok miktarları, kritik eşikler ve stok hareketleri sentetiktir** (sabit tohumlu, tekrar üretilebilir). Ayrıntı ve lisans notu: [docs/DATA_SOURCE.md](docs/DATA_SOURCE.md).

## Yapay zekâ kullanımı
Bu proje yapay zekâ destekli geliştirilmiştir; kapsamı ve öğrencinin yapması gerekenler [docs/AI_ASSISTANCE.md](docs/AI_ASSISTANCE.md) dosyasında açıkça belirtilmiştir.

## Teslim paketi ve raporlar
```bash
python -m pytest --junitxml=docs/audit/junit.xml --cov --cov-report=json:docs/audit/coverage.json
python scripts/render_diagrams.py <mermaid.min.js>   # diyagramlar (docs/diagrams/rendered)
python scripts/build_release.py                      # dist/Kirtasiye_Stok_Yonetim_Sistemi_v1.0_RC.zip
```
`build_release.py` rapor taslaklarını (DOCX; Word ile PDF) ve başlangıç rehberini üretir, paketi kişisel bilgi ve yasak dosya açısından denetler. Raporlar **taslaktır**: öğrenci bilgileri ve katkısı doldurulmalı, Web dersi şablonu öğretim elemanıyla doğrulanmalıdır.

### Veri dosyalarını Excel'de açmak
`data/seed/*.csv` dosyaları UTF-8 ve virgülle ayrılmıştır; Excel'de çift tıklanınca Türkçe karakterler bozuk ve veriler tek sütunda görünebilir. İnceleme için teslim paketindeki `Raporlar/Veri_Setleri/Ornek_Isletme_Verileri.xlsx` dosyasını (üretim: `python scripts/build_dataset_workbook.py`) kullanın ya da Excel'de **Veri > Metinden/CSV'den > 65001: Unicode (UTF-8) > Virgül** ile içe aktarın.
