# CLAUDE.md — Proje Çalışma Anayasası

**Proje:** Küçük İşletmeler İçin Stok Yönetim Sistemi (Inventory Management System for Small Businesses)
**Ders:** Web Programlama (YBS 2. sınıf). Senaryo: küçük bir kırtasiye işletmesinin stok yönetimi.

## 1. Oturum başında oku (sırayla)
1. Bu dosya
2. `TASKS.md` — güncel görev durumu
3. `docs/OPEN_ISSUES.md` ve `docs/DECISIONS.md` — açık konular ve alınmış kararlar
4. Gerekirse `REQUIREMENTS.md` / `docs/REQUIREMENTS_TRACEABILITY.md`

Kaynak belgeleri her oturumda baştan okuma; doğrulanmış gereksinimler `REQUIREMENTS.md` içindedir.
`Dosyalar/` içindeki bir belge değişirse (tarih/boyut) orijinali yeniden incele ve kayıtları güncelle.

## 2. Kaynak belgeler ve öncelik sırası
- Birincil: `Dosyalar/<öneri klasörü>/Web_Proje_Onerisi.pdf` (teslim edilmiş Web önerisi — taahhütler bağlayıcıdır). Klasör adı kişi adı içerdiğinden belgelerde `<öneri klasörü>` olarak yazılır.
- Python dersi belgeleri (`python *.docx`, `python 5.pdf`, `proje_teslim_formu.pdf`, `Python_Proje_Onerisi.*`) **ayrı bir projeye** aittir; şartları Web projesine otomatik uygulanmaz.
- Web dersine ait bağımsız yönerge **bulunmamaktadır** (bkz. `docs/OPEN_ISSUES.md`).

Öncelik: (1) Web önerisindeki taahhütler → (2) öğretim elemanının şartlı kabul koşulları (henüz kesinleşmedi) → (3) Master prompt'taki kalite hedefleri → (4) mühendislik iyi uygulamaları.
Belirsiz akademik şart **uydurulmaz**; `docs/OPEN_ISSUES.md`'ye yazılır. `Dosyalar/` içeriği **asla değiştirilmez ve commit edilmez**.

## 3. Teknoloji yığını (sabit)
Python 3.11+ (geliştirme: 3.13; CI 3.11–3.13) · Flask 3.1 · Jinja2 · SQLite (`sqlite3`, ORM yok) · HTML5 · CSS3 (Flexbox/Grid) · Vanilla JS · Waitress (teslim sunucusu) · Pytest · Playwright.
React/Docker/ORM/CSS framework/CDN **eklenmez**. Font, ikon ve tüm statik dosyalar yereldir.

## 4. Mimari kurallar (ayrıntı: `ARCHITECTURE.md`)
- `routes/` yalnızca HTTP: girdi al → servis çağır → şablon/JSON döndür. SQL yazmaz.
- `services/` iş kuralları ve SQL; `validators/` saf doğrulama fonksiyonları (DB'ye dokunmaz).
- Tüm SQL parametreli (`?`). String birleştirmeyle SQL kurulmaz (sıralama sütunları beyaz listeden).
- Gereksiz katman/soyutlama eklenmez; kod öğrencinin açıklayabileceği düzeyde kalır.

## 5. Veritabanı bütünlüğü (ayrıntı: `docs/DATABASE_SCHEMA.md`)
- Her bağlantıda `PRAGMA foreign_keys = ON`.
- Para = tam sayı **kuruş** (`birim_fiyat_kurus`). Negatif fiyat/stok yok (CHECK).
- `stok_miktari` doğrudan düzenlenmez; yalnızca stok hareketiyle, **aynı transaction** içinde (`BEGIN IMMEDIATE`) değişir.
- Stok hareketleri değiştirilemez/silinemez (trigger). Geçmişi olan ürün silinmez → arşivlenir.
- Kurulum/başlatma **asla** veri silmez. Sıfırlama yalnızca `manage.py reset --onay` ile.

## 6. UI/UX kuralları (ayrıntı: `docs/DESIGN_SYSTEM.md`)
- Koyu lacivert premium tema; tüm değerler `app/static/css/tokens.css` içindeki CSS değişkenlerinden.
- Arayüz metinleri %100 Türkçe, işlev odaklı; gereksiz slogan/rozet/açıklama yok.
- WCAG AA kontrast, görünür focus, klavye erişimi, `prefers-reduced-motion`.
- 390px genişlikte yatay taşma olmamalı.

## 7. Türkçe ve UTF-8
Tüm dosyalar UTF-8 (BOM'suz). HTML `<meta charset="utf-8">`, JSON `ensure_ascii=False`.
Tarih `GG.AA.YYYY`, para `1.234,50 ₺`. Arama Türkçe-duyarlı normalizasyon kullanır (`app/services/search.py`).
Mojibake denetimi: `tests/unit/test_encoding.py`.

## 8. Test ve doğrulama
- Komut: `.venv\Scripts\python -m pytest` (E2E dahil). Hızlı: `-m "not e2e"`.
- Testler izole geçici veritabanı kullanır; `instance/stok.db` üzerinde test çalışmaz.
- Görev, testleri **gerçekten** geçmeden "tamamlandı" işaretlenmez. Başarısız test gizlenmez.
- Sonuçlar `docs/TEST_REPORT.md`'ye gerçek çıktılarla yazılır.

## 9. Git politikası
Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `style:`, `chore:`, `refactor:`). Her doğrulanmış aşama sonunda commit.
Force push yok, geçmiş yeniden yazılmaz. Repo **private**; public yapmadan önce `docs/OPEN_ISSUES.md` → "Public yayın kontrol listesi" tamamlanmalı.
Commit edilmez: `Dosyalar/`, `.venv/`, `instance/`, `*.db`, `data/raw/`, `.env`.

## 10. Dokümantasyon politikası
Davranışı değiştiren her işte ilgili belge aynı commit'te güncellenir. Önemli karar → `docs/DECISIONS.md` (ADR). Yapılan iş → `docs/PROJECT_LOG.md`.
Belgeler tekrar etmez; birbirine referans verir. Yapay zekâ katkısı `docs/AI_ASSISTANCE.md`'de şeffaf tutulur.

## 11. Token / context yönetimi
Hedefli okuma (Grep, satır aralığı). Büyük veri setini context'e yükleme; script ile analiz et. Uzun çıktıyı filtrele.
Context sıkıştırmadan önce `TASKS.md` ve `docs/PROJECT_LOG.md` güncellenir.

## 11a. Sürüm ve teslim
- Teslim paketi yalnızca `scripts/build_release.py` ile üretilir (git'te izlenen dosyalar + raporlar). Paket kişisel ad, yasak yol ve paket içi kodlama denetiminden geçmeden teslim edilmez.
- Raporlar `scripts/build_reports.py` ile test çıktılarından (`docs/audit/junit.xml`, `coverage.json`) üretilir; sayılar elle yazılmaz. Word'ün yazdığı meta veri temizlenir.
- Test kanıtı dosyaları `PYTHONIOENCODING=utf-8` ile yazılır ve `scripts/sanitize_logs.py` ile yerel yollardan arındırılır.
- Teslim klasörüne giden metin dosyalarında BOM kullanılmaz (paketteki `check_encoding.py` reddeder).
- Araç notu: araç girdilerinde ters eğik çizgi-u kaçışları gerçek karaktere dönüşebilir; kodda `chr(0xFFFD)` gibi biçimler kullanılır.
- `data/seed/*.csv` dosyaları değiştirilmez (BOM/ayırıcı eklenmez); Excel için `scripts/build_dataset_workbook.py` kullanılır.
- Diyagramlar yalnızca `docs/diagrams/*.mmd` kaynaklarından `scripts/render_diagrams.py` ile çizilir (htmlLabels kapalı, PNG ≥2400 px). Diyagram kenarları gerçek koddan türetilir; var olmayan sınıf/bileşen çizilmez.
- Sunum `scripts/build_presentation.py` ile üretilir; görsel denetim PowerPoint slayt görüntüleri üzerinden yapılır.

## 12. Tamamlanma kriterleri
Bir görev: kod + ilgili testler geçti + belge güncel + commit atıldı. Ön sürüm DoD: `PLAN.md` §4.

## 13. Yasaklar
- `Dosyalar/` belgelerini değiştirmek, commit etmek veya yayımlamak
- Kişisel/akademik kimlik bilgisi (öğrenci no, TC no, isim) eklemek
- Repoyu izinsiz public yapmak; ücretli servis kullanmak; force push
- Superstore satış tutarını TL fiyat gibi sunmak; sahte test/öğrenci katkısı/geliştirme geçmişi üretmek
- Teslim sürümünde `debug=True`; `0.0.0.0` üzerinde dinlemek
