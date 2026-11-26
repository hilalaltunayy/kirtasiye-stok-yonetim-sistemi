# Bilinen Sınırlılıklar

| # | Sınırlılık | Neden / Etki | Olası geliştirme |
|---|---|---|---|
| 1 | Kullanıcı girişi ve yetkilendirme yok | Öneride yer almıyor; tek kullanıcılı, yalnızca 127.0.0.1 | Flask-Login ile rol bazlı giriş |
| 2 | Arama Python tarafında, tüm kayıtlar okunarak yapılır | SQLite `LOWER()` Türkçe `İ/ı` ve aksanları katlamaz; yüzlerce kayıtta anlık | Binlerce ürün için normalize sütun + FTS5 indeksi |
| 3 | Türkçe ek/kök çözümlemesi sınırlı | Sorgu kelimesi kayıttaki kelimenin başıysa eşleşir ("defte" → "Defter", "kağıt" → "Kâğıdı"); ancak sorgu ek içeriyorsa eşleşmez ("defterler" → sonuç yok, "kağıdı" → "Kâğıt" bulunmaz; elle doğrulandı) | Basit kök bulucu (ör. Zemberek) |
| 4 | Hareket düzeltme ters hareketle yapılır | Hareketler bilinçli olarak değiştirilemez (denetim izi) | "Düzeltme" hareket tipi |
| 5 | Ürünün son hareketinden daha eski tarihli hareket girilemez | Stok geçmişi zincirinin tarih sırasında tutarlı kalması için (ADR-018); unutulan eski kayıt bugünün tarihiyle girilir | Tarih sırasına göre yeniden hesaplanan geçmiş (karmaşık) |
| 6 | Tek birim (adet) | Paket/koli dönüşümü kapsam dışı | Birim tablosu ve çarpan |
| 7 | Tarih alanı biçimi tarayıcı diline bağlı | `<input type="date">` biçimini tarayıcı dil ayarı belirler (test tarayıcısında AA/GG/YYYY göründü; Türkçe ayarlı tarayıcıda GG.AA.YYYY beklenir, doğrulanmadı). Listeler ve tablolar her zaman GG.AA.YYYY gösterir; sunucu `GG.AA.YYYY` metnini de kabul eder | — |
| 8 | Sunucu kodu değişince yeniden başlatma gerekir | Teslim sürümünde debug ve şablon yeniden yükleme kapalı (güvenlik) | Geliştirmede `flask --debug run` |
| 9 | Sentetik fiyat ve hareketler | Superstore'da TL fiyat ve stok yok; gerçek işletme verisi değildir | Gerçek dükkân verisiyle `data/seed` değiştirilebilir |
| 10 | Ürün adları yapay zekâ tarafından çevrildi | Elle gözden geçirilmeli | Öğrenci kontrolü (LEARNING_AND_PRESENTATION_GUIDE görev 1) |
| 11 | Superstore türetilmiş veri için lisans belirsiz | OI-05; repo private | Public öncesi değerlendirme veya tamamen sentetik ürün listesi |
| 12 | E2E yalnızca Chromium | Diğer tarayıcı motorları kurulmadı | `playwright install firefox webkit` |
| 13 | Venv oluşturulurken Windows kısa yol (8.3) uyarısı görülebilir | `%TEMP%` gibi kısa adlı yollarda Python bilgi mesajı basar; işlevi etkilemez | — |
| 14 | Yedekleme otomatik değil | Yalnızca `reset` öncesi yedek alınır | Zamanlanmış yedek / dışa aktarma |
| 15 | Çift gönderim koruması sunucu belleğindedir | Sunucu yeniden başlatılırsa eski bir sekmedeki form tekrar gönderilebilir (ADR-019) | Veritabanında istek kimliği |
| 16 | Word'ün PDF dışa aktarımı rapor içindeki görselleri ~200 dpi'ye indirir | DOCX'te görseller tam çözünürlüktedir; A4 baskıda okunur. Tam ölçekli vektörel diyagramlar `Teknik_Diyagramlar.pdf`'tedir | — |
| 17 | Superstore türetilmiş ürün adlarının yeniden dağıtım izni doğrulanamadı | Resmî sayfalarda lisans yok (OI-05) | Bağımsız sentetik katalog (DATA_SOURCE.md) |
