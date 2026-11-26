# Açık Konular ve Doğrulanmayı Bekleyenler

| ID | Konu | Durum | Etki / Yapılan |
|---|---|---|---|
| OI-01 | Web Programlama dersine ait bağımsız proje yönergesi/rubriği `Dosyalar/` içinde **yok**. | Açık | Geliştirme Web önerisindeki taahhütlere dayandırıldı. Yönerge gelirse `REQUIREMENTS.md` yeniden değerlendirilecek. |
| OI-02 | `proje_teslim_formu.pdf` ve `python 5.pdf` **birebir aynı içerikte** (pdftotext çıktısı byte-eşit) ve ikisi de **Python dersi** nihai teslim raporu şablonu. Web dersine ait teslim formu yok. | Açık | Python şartları (2 sayfa rapor, ≥3 test senaryosu, rubrik) Web projesine uygulanmadı. Öğretim elemanından Web teslim formu istenmeli. |
| OI-03 | Öğretim elemanının **şartlı kabul** koşullarının ayrıntısı bilinmiyor. | Açık | Koşullar öğrenildiğinde gereksinim olarak eklenecek. Uydurulmadı. |
| OI-04 | Web önerisinin kapak sayfasında öğrenci bilgileri, ders kodu, danışman ve proje türü (bireysel/grup) **boş**. | Bilgi | Repoya kişisel bilgi eklenmedi. Rapor aşamasında öğrenci dolduracak. |
| OI-05 | Tableau "Sample - Superstore" için açık bir **lisans/yeniden dağıtım** metni bulunamadı. RC2'de resmî sayfalar yeniden okundu: örnek veri sayfasında lisans yok; bağlı Salesforce site şartları (bölüm G) izinsiz içerik kullanımını yasaklıyor. | Açık (NOT VERIFIED) | Ham dosya `data/raw/` altında ve **git dışında**. Repoda yalnızca seçilen 48 ürünün kimliği + kaynak adı + Türkçe karşılığı var. Public öncesi değerlendirilmeli. |
| OI-06 | Superstore'da "Yapıştırıcılar" (tutkal, yapıştırıcı) alt kategorisi **yok**. | Karar verildi | Bu kategori kaynağa dayanmadığı için örnek veriye eklenmedi (ADR-010). Kullanıcı arayüzden ekleyebilir. |
| OI-07 | Web önerisi `.docx` ve `.pdf` metin çıkarımları sırası farklı; içerik aynı görünüyor. PDF referans alındı. | Bilgi | — |
| OI-08 | Öneride "Python 3" yazıyor; minimum sürüm belirtilmemiş. | Karar verildi | Python ≥ 3.10 desteklenir, 3.13 ile geliştirildi (ADR-002). |
| OI-09 | Rapor taslaklarının kapağı Web önerisinin kurumsal kapağından alındı; resmî Web nihai rapor şablonu yok. "Kapak hariç 2 sayfa" sınırı Python belgesinden, kullanıcı tercihi olarak uygulandı. | Açık | Öğretim elemanından şablon/sınır teyidi |
| OI-10 | Raporlarda öğrenci bilgileri, öğrenci katkısı ve grup bilgileri sarı işaretli boş alan. | Açık | Öğrenci dolduracak; uydurulmadı |
| OI-11 | Sunum materyali (önerinin çalışma planında var) hazırlanmadı. | Açık | Öğrenci; LEARNING_AND_PRESENTATION_GUIDE §5'te akış önerisi var |

## Public yayın kontrol listesi (tamamlanmadan repo public yapılmaz)
- [ ] Müşterinin (öğrencinin) açık izni
- [ ] OI-05 Superstore türetilmiş ürün adları için lisans değerlendirmesi
- [ ] Repoda kişisel bilgi taraması (isim, öğrenci no, e-posta) — `git grep` ile
- [ ] `Dosyalar/` ve `data/raw/` geçmişte hiç commit edilmediğinin doğrulanması (`git log --all -- Dosyalar data/raw`)
- [ ] Gizli anahtar taraması
| OI-12 | Web Programlama dersine özel sunum koşulları (süre, format, slayt sayısı) bilinmiyor. Sunum 15 slayt / ~10 dk hedefiyle hazırlandı. | Açık | Öğretim elemanından teyit |
| OI-13 | Kesin teslim tarihi bilinmiyor (önerinin çalışma planında 05–11.12.2026 test/rapor/sunum haftası). | Açık | Öğretim elemanından teyit |
