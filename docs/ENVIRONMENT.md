# Geliştirme Ortamı (gerçek ölçümler — 26.11.2026)

| Bileşen | Sonuç |
|---|---|
| İşletim sistemi | Windows 11 Home Single Language 10.0.26200, x86_64 |
| Python launcher (`py -0p`) | 3.14 (`C:\Python314`, varsayılan), 3.13 (kullanıcı dizini), 3.11 |
| `python` PATH'te | 3.14.0 |
| Proje Python'u | **3.13.9** (`py -3.13 -m venv .venv`) — 3.14 yerine bağımlılık uyumu için seçildi |
| pip | 25.3 (sistem), venv içinde güncel |
| venv | Kullanılabilir |
| SQLite (Python `sqlite3`) | 3.50.4 |
| Git | 2.56.1.windows.1, `user.name` ve `user.email` tanımlı |
| GitHub CLI | 2.97.0, github.com'a giriş yapılmış (keyring), kapsamlar: `repo`, `workflow`, `gist`, `read:org` |
| Node.js / npm | v26.13.1 / 11.20.0 (yalnızca font/ikon/axe paketlerini indirmek için; çalışma zamanı bağımlılığı değil) |
| Playwright (Python) | 1.65.2; Chromium Headless Shell 159 (`ms-playwright/chromium_headless_shell-1255`) indirildi |
| Portlar | 5000, 5050, 8000 boş (netstat LISTENING kaydı yok) |
| Konsol kod sayfası | 857 (Türkçe OEM). `locale.getpreferredencoding()` = cp1254, dosya sistemi = utf-8 |
| Türkçe karakterli yol | Kullanıcı dizini Türkçe karakter (`ş`) içeriyor; bazı araç çıktılarında bu karakter bozuk (U+FFFD) göründü (konsol kod sayfası kaynaklı). Python ve Git yolu doğru işliyor. |

## Sonuçlar ve önlemler
- BAT dosyaları `chcp 65001` ile UTF-8 konsola geçer ve `%~dp0` ile kendi dizinini bulur (boşluk/Türkçe karakter güvenli).
- Python'da açık dosya işlemlerinde her zaman `encoding="utf-8"` verilir (varsayılan cp1254 olduğundan).
- `PYTHONUTF8=1` BAT dosyalarında ayarlanır.

## Sabitlenen bağımlılıklar
`requirements.txt` (çalışma zamanı) ve `requirements-dev.txt` (test/veri hazırlama). Sürümler `pip freeze` çıktısından alınmıştır.
