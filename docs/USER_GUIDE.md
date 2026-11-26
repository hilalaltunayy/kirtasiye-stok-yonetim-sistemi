# Kullanım Kılavuzu

## 1. Kurulum ve başlatma
1. Python 3.11+ kurulu olmalı (3.11–3.13 test edildi) (python.org; "Add python.exe to PATH" işaretli). İlk kurulumda internet gerekir.
2. Proje klasöründe **KURULUM.bat** dosyasına çift tıklayın. Bitince "Kurulum tamamlandı" yazar.
3. **BASLAT.bat** ile uygulamayı açın. Tarayıcı kendiliğinden açılır (açılmazsa pencerede yazan adrese gidin, ör. `http://127.0.0.1:5050`).
4. Kapatmak için siyah pencerede `Ctrl+C`. Verileriniz `instance\stok.db` dosyasında saklanır; kurulum veya başlatma bu dosyayı silmez.

Yedek almak için uygulama kapalıyken `instance\stok.db` dosyasını kopyalayın. Tüm veriyi sıfırlamak gerekirse (önce otomatik yedek alır): `.venv\Scripts\python manage.py reset --onay`.

## 2. Ekranlar
### Gösterge Paneli
- **Toplam stok değeri:** aktif ürünlerin stok × birim fiyat toplamı.
- **Kritik stok uyarıları:** stoğu kritik eşiğe eşit veya altında olan ürünler; tükenenler en üstte. **Stok gir** ile sayfadan ayrılmadan giriş yapabilirsiniz; liste ve sayılar hemen güncellenir.
- **Giriş ve çıkış — son 30 gün:** günlük adetler. Çubuğun üzerine gelince değerler görünür.
- **Kategori bazında stok değeri**, **Son stok hareketleri**.
- Sağ üstteki "Stoklar hareket geçmişiyle tutarlı" göstergesi, her ürünün stoğunu hareket geçmişinden yeniden hesaplayarak doğrular.

### Ürünler
- Arama kutusuna ad, kod, kategori, durum ("kritik", "tükendi") veya fiyat yazın; tablo yazarken güncellenir. Türkçe karakter gerekmez: "kagit" = "kâğıt".
- **Tümü / Kritik / Tükenen / Yeterli** ile filtreleyin; sütun başlıklarına tıklayarak sıralayın.
- **Yeni ürün:** kod (harf, rakam, tire; büyük harfe çevrilir), ad, kategori, birim fiyat (ör. `12,50` veya `1.234,50`), kritik eşik, açılış stoğu.
- Mevcut stok ürün formunda değiştirilemez; stok yalnızca stok hareketiyle değişir.
- **Kaldır (çöp kutusu):** hareket geçmişi olmayan ürün silinir; geçmişi olan ürün **arşivlenir**. Arşivdeki ürünleri **Arşiv** düğmesiyle görüp geri alabilirsiniz.
- ⇄ düğmesi: hızlı stok giriş/çıkışı.

### Kategoriler
Ekleme, düzenleme, silme. İçinde ürün (arşivdekiler dahil) olan kategori silinemez; silme düğmesi pasif görünür. Kategori adına tıklayınca o kategorinin ürünleri listelenir.

### Stok Hareketleri
- **Stok girişi / Stok çıkışı:** ürünü seçin; mevcut stok, kritik eşik ve işlem sonrası stok anında gösterilir. Çıkış miktarı stoğu aşarsa kayıt yapılmaz ve uyarı görünür.
- **Kaydet ve yeni ekle:** art arda giriş için formu açık tutar.
- İşlem tarihi, ürünün son hareket tarihinden önce olamaz (tarih seçici bu günleri göstermez). Unutulan eski bir kaydı bugünün tarihiyle, açıklamaya not düşerek girin.
- Kaydet düğmesine iki kez basılsa bile hareket yalnızca bir kez kaydedilir.
- Geçmişte arama: ürün, kod, tarih (`26.11.2026`), "giriş"/"çıkış".
- Hareketler silinemez/düzenlenemez. Hatalı kaydı düzeltmek için ters hareket girin (ör. fazladan girilen 5 adet için 5 adet çıkış, açıklama "Düzeltme").

## 3. Klavye kısayolları
| Kısayol | İşlev |
|---|---|
| `Ctrl+K` | Global arama |
| `↓` `↑` `Enter` | Arama sonuçlarında gezin ve aç |
| `Esc` | Arama panelini / diyaloğu / mobil menüyü kapat |
| `Tab` | İlk basışta "İçeriğe geç" bağlantısı |

## 4. Sık karşılaşılan durumlar
| Durum | Çözüm |
|---|---|
| "Python bulunamadı" | Python'u kurun, PATH seçeneğini işaretleyin, KURULUM.bat'ı tekrar çalıştırın |
| "Port kullanımda" mesajı | Bilgi amaçlı; uygulama sıradaki boş portu kullanır |
| "Oturum doğrulaması başarısız" | Sayfayı yenileyip işlemi tekrarlayın |
| Arayüz eski görünüyor | Tarayıcıda `Ctrl+F5` |
