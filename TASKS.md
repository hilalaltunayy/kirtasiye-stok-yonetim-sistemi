# Görevler

Durum: ✅ tamamlandı (doğrulandı) · 🔄 sürüyor · ⏳ bekliyor · ⛔ engelli

| # | Görev | Aşama | Durum | Tamamlanma koşulu / kanıt |
|---|---|---|---|---|
| T01 | Kaynak belgeleri incele, gereksinimleri çıkar | P0 | ✅ | REQUIREMENTS.md, OPEN_ISSUES.md |
| T02 | Ortam denetimi | P0 | ✅ | docs/ENVIRONMENT.md |
| T03 | CLAUDE.md, PLAN, ARCHITECTURE, DECISIONS | P1 | ✅ | Dosyalar mevcut |
| T04 | Git init, .gitignore, ilk commit | P1 | ✅ | `git log` |
| T05 | Superstore indir/analiz, seed CSV üret | P2 | ✅ | data/seed/*.csv, DATA_*.md |
| T06 | Şema + ERD + DB belgeleri | P2 | ✅ | schema.sql, şema testleri geçer |
| T07 | database/validators/services | P3 | ✅ | unit + integration geçer |
| T08 | Routes + JSON API | P3 | ✅ | integration geçer, API.md |
| T09 | Tasarım sistemi + şablonlar | P4 | ✅ | DESIGN_SYSTEM.md, ekranlar |
| T10 | Arama (tablo + global) | P5 | ✅ | search testleri geçer |
| T11 | E2E + axe + coverage | P6 | ✅ | pytest çıktısı TEST_REPORT.md |
| T12 | 5 viewport görsel denetim | P7 | ✅ | docs/screenshots |
| T13 | BAT dosyaları + temiz klasör kurulum testi | P8 | ✅ | TEST_REPORT.md kurulum bölümü |
| T14 | Kullanıcı/öğrenme/AI belgeleri | P8 | ✅ | docs/*.md |
| T15 | GitHub private repo + CI | P9 | ✅ | Actions yeşil |
| T16 | Final denetim: başlangıç kaydı, akademik uyum matrisi | P10 | ✅ | docs/audit/BASELINE_REPORT.md, docs/ACADEMIC_COMPLIANCE.md |
| T17 | Denetim bulguları D-01…D-11 düzelt + regresyon testleri | P10 | ✅ | docs/audit/AUDIT_REPORT.md, 275 test |
| T18 | UML/mimari diyagramlar (SVG/PNG) | P10 | ✅ | docs/diagrams/rendered |
| T19 | Rapor taslakları (kısa + ayrıntılı), başlangıç rehberi | P10 | ✅ | ZIP içinde Raporlar/, BASLANGIC_REHBERI.pdf |
| T20 | Teslim ZIP + temiz klasör testi | P10 | ✅ | TEST_REPORT §Teslim paketi |
| T21 | Öğrenci katkısı, rapor bilgileri, öğretim elemanı şartları | — | ⛔ | Öğrenci/öğretim elemanı girdisi bekliyor (OI-01…03, OI-09…11) |
| T22 | RC2: Excel veri çalışma kitabı + eşdeğerlik testleri (CSV'ler değişmedi) | P11 | ✅ | tests/unit/test_dataset_workbook.py, docs/audit/csv_sha256_baseline.txt |
| T23 | RC2: diyagramlar ≥2600 px, SVG metin etiketli; vektörel diyagram kitapçığı | P11 | ✅ | tests/unit/test_diagrams.py, Teknik_Diyagramlar.pdf |
| T24 | RC2: ayrıntılı rapor (yatay sayfalar, bölünmüş sequence, katkı tablosu) | P11 | ✅ | Ayrıntılı rapor PDF görsel denetimi |
| T25 | RC2: PowerPoint sunumu (15 slayt, notlu) + demo rehberi | P11 | ✅ | Slayt görüntüleri denetimi, test_presentation_demo_flow_as_documented |
| T26 | RC2: veri seti lisansı yeniden incelendi | P11 | ✅ (sonuç NOT VERIFIED) | docs/DATA_SOURCE.md |
| T27 | RC2: ZIP + temiz klasör doğrulaması, rc.2 etiketi | P11 | ✅ | TEST_REPORT §Teslim paketi — RC2 (Z1–Z10) |
