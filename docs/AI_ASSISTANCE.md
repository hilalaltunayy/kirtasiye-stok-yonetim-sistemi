# Yapay Zekâ Katkısı Beyanı

Proje teslim belgeleri hazır kod, internet kaynakları, örnek veri setleri ve yapay zekâ araçlarından alınan desteğin açıkça beyan edilmesini beklemektedir. Bu dosya o beyana temel oluşturur.

## Kullanılan araç
Anthropic **Claude** (Claude Code, Claude Opus modeli), 26.11.2026 oturumu. Kullanıcı tarafından verilen ayrıntılı bir "master prompt" ile yönlendirildi.

## Yapay zekânın yaptıkları
| Alan | Katkı |
|---|---|
| Analiz | Kaynak belgelerin (PDF/DOCX) okunması, gereksinimlerin çıkarılması ve kaynaklandırılması |
| Mimari ve veritabanı | Şema, kısıtlar, trigger'lar, transaction ve eş zamanlılık tasarımı |
| Kod | `app/`, `manage.py`, `run.py`, `scripts/` altındaki tüm Python, Jinja, CSS ve JavaScript kodu |
| Veri | Superstore analizi, 48 ürünün seçimi, **Türkçe ürün adlarının çevirisi**, sentetik fiyat/stok/hareket üretim kuralları |
| Tasarım | Renk/tipografi token'ları, bileşenler, duyarlı yerleşim |
| Test | Unit, integration, E2E, erişilebilirlik ve kodlama testleri; test çalıştırma ve hata ayıklama |
| Belgeler | Bu klasördeki tüm `.md` dosyaları, diyagramlar, rapor taslakları (DOCX/PDF), başlangıç rehberi, PowerPoint sunumu ve konuşmacı notları, demo rehberi, Excel veri çalışma kitabı |
| Kurulum | BAT dosyaları, GitHub Actions iş akışı |

## Üçüncü taraf kaynaklar (yapay zekâ üretimi değil)
| Kaynak | Lisans | Konum |
|---|---|---|
| Flask, Jinja2, Werkzeug, Waitress | BSD / ZPL | `requirements.txt` |
| Manrope, JetBrains Mono yazı tipleri (Fontsource paketleri) | SIL OFL 1.1 | `app/static/fonts/` |
| Lucide ikonları (26 adet, SVG yolları) | ISC | `app/templates/_icons.svg`, `app/static/icons/LICENSE-Lucide-ISC.txt` |
| axe-core (yalnızca testlerde) | MPL 2.0 | `tests/e2e/vendor/` |
| Mermaid 11 (yalnızca diyagram çizimi, repoda değil) | MIT | `scripts/render_diagrams.py` |
| python-docx (rapor taslakları) | MIT | `scripts/build_reports.py` |
| python-pptx (sunum) | MIT | `scripts/build_presentation.py` |
| openpyxl (Excel çalışma kitabı) | MIT | `scripts/build_dataset_workbook.py` |
| Microsoft PowerPoint (PPTX → PDF, yerel kurulu) | Ticari, kullanıcının lisansı | `scripts/pptx_to_pdf.ps1` |
| İstanbul Esenyurt Üniversitesi logosu | Kurumun; teslim edilmiş öneri belgesinin kapağından | Rapor kapakları ve sunum kapağı (repoda değil, yalnızca üretilen belgelerde) |
| Microsoft Word (DOCX → PDF, yerel kurulu) | Ticari, kullanıcının lisansı | `scripts/docx_to_pdf.ps1` |
| Tableau Sample - Superstore | Açık lisans bulunamadı (OI-05) | Ham dosya repoda değil |

Kod parçaları başka projelerden kopyalanmadı; kütüphaneler belgelendikleri şekilde kullanıldı.

## Öğrencinin yapması gerekenler (dürüstlük için)
- Kodu satır satır okuyup açıklayabilecek düzeye gelmek (bkz. `docs/LEARNING_AND_PRESENTATION_GUIDE.md`); sözlü savunmada sorulabilir.
- Türkçe ürün adlarını ve sentetik fiyat aralıklarını gözden geçirmek.
- Rapor yazarken **kendi gerçekleştirdiği** çalışmaları ayrı belirtmek. Bu oturumda öğrenci tarafından yazılmış kod yoktur; ileride yapılan değişiklikler `docs/PROJECT_LOG.md`'ye eklenmelidir.
- Yapay zekâ katkısını raporun kaynakça/beyan bölümünde bu dosyaya dayanarak belirtmek.

Bu belge, kodun insan tarafından yazılmış gibi gösterilmesi amacıyla değiştirilmemelidir.
