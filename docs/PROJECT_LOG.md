# Proje Günlüğü

Kronolojik kayıt. Her girdi: tarih · aşama · yapılan · bulgu/hata · çözüm.

## 26.11.2026

**P0 — Kaynak belgeler.** `Dosyalar/` altında 10 dosya bulundu. `pdftotext -layout` ve docx XML çıkarımı ile okundu (orijinaller değiştirilmedi).
- `Web_Proje_Onerisi.pdf` (3 sayfa): teknoloji, sayfalar, 3 tablo, JSON API taahhütleri çıkarıldı → REQUIREMENTS.md §1.
- `proje_teslim_formu.pdf` ve `python 5.pdf` metin çıktıları byte-eşit; ikisi de Python dersi nihai rapor şablonu (OI-02).
- `python 1.docx` boş Python öneri şablonu, `python 3.docx` Python öneri yönergesi. Web'e uygulanmadı.
- `Python_Proje_Onerisi.*`: ayrı proje ("Satış Analizi ve Kritik Stok Raporlama Programı", CSV+pandas).

**P0 — Ortam.** Bkz. ENVIRONMENT.md. Bulgu: konsol kod sayfası 857, `locale` cp1254 → Türkçe karakter riski; BAT'larda `chcp 65001` + `PYTHONUTF8=1` kararı.

**P0 — Veri kaynağı.** Tableau Public resmi bağlantısından `sample_-_superstore.xls` indirildi (3.422.208 bayt, SHA-256 `5045ed4f…bbd`). İlk profil: Orders sayfası 10.194 satır × 21 sütun; Office Supplies 6.128 satır / 1.083 benzersiz Product ID; 15 Product ID birden fazla ada, 17 ad birden fazla ID'ye sahip; kaynakta `R�sum�` gibi bozuk karakterler mevcut; yapıştırıcı alt kategorisi yok.

**P1 — Planlama.** CLAUDE.md, REQUIREMENTS, ARCHITECTURE, PLAN, TASKS, DECISIONS (ADR-001…017), OPEN_ISSUES oluşturuldu. `pytest-playwright` eklentisi kaldırıldı (ADR-017).
