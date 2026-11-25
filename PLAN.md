# Geliştirme Planı

## 1. Strateji
Önce veri bütünlüğü (şema + servisler + testler), sonra arayüz. Her aşama sonunda: ilgili testler → `TASKS.md` → `docs/DECISIONS.md` → commit.
Web önerisinin çalışma planı (WÖ §8) ile uyum: 14–20.11 ekranlar · 21–27.11 Flask+SQLite · 28.11–04.12 CRUD+JSON API · 05–11.12 test, rapor, sunum.

## 2. Aşamalar ve bağımlılıklar
| Aşama | İçerik | Bağımlılık | Çıktı |
|---|---|---|---|
| P0 | Kaynak belge incelemesi, ortam denetimi | — | ENVIRONMENT.md, OPEN_ISSUES.md |
| P1 | CLAUDE.md, gereksinimler, mimari, plan, Git | P0 | Kök belgeler, ilk commit |
| P2 | Superstore analizi, seed üretimi, şema, ERD | P1 | data/seed, schema.sql, DB belgeleri |
| P3 | Backend: database, validators, services, routes, API | P2 | Çalışan uç noktalar + unit/integration testleri |
| P4 | Tasarım sistemi, şablonlar, fontlar/ikonlar (yerel) | P3 | Tüm ekranlar |
| P5 | Global/tablo araması, fetch entegrasyonu, grafikler | P3, P4 | search.py + JS |
| P6 | E2E (Playwright), coverage, erişilebilirlik (axe) | P4, P5 | tests/e2e |
| P7 | Görsel denetim (5 viewport), hata düzeltme | P6 | docs/screenshots |
| P8 | BAT dosyaları, temiz klasörde kurulum testi, belgeler | P7 | KURULUM/BASLAT/TEST_ET.bat |
| P9 | GitHub private repo, CI, son rapor | P8 | Uzak repo + Actions |

## 3. Riskler
| Risk | Önlem |
|---|---|
| Web yönergesi yok / şartlı kabul belirsiz | Öneriye sadık kal, OPEN_ISSUES'a kaydet |
| Veri seti lisansı belirsiz | Ham veri git dışı, private repo |
| Türkçe yol / kod sayfası sorunları | `%~dp0`, `chcp 65001`, `PYTHONUTF8=1`, testli |
| Eş zamanlı stok çıkışı | `BEGIN IMMEDIATE` + koşullu UPDATE + CHECK |

## 4. Definition of Done (ön sürüm)
Doğrulanmış gereksinimler karşılanmış · tüm otomatik testler (unit, integration, E2E) gerçekten geçmiş · 5 viewport ekran görüntüsü incelenmiş · başka klasörden kurulum doğrulanmış · yeniden kurulum veriyi korumuş · belgeler güncel · `Dosyalar/` ve kişisel bilgi repoda yok · açık konular kayıtlı.
