# Gereksinim İzlenebilirliği

Gereksinim tanımları ve kaynakları: `REQUIREMENTS.md`. Durum: ✅ karşılandı ve testle doğrulandı · ◐ kısmen · ⏳ bekliyor.

| ID | Uygulama | Test | Durum |
|---|---|---|---|
| AK-01 | Flask 3.1, Jinja2, SQLite, HTML5, CSS3, vanilla JS (`requirements.txt`, `app/`) | Tüm paket | ✅ |
| AK-02 | `routes/dashboard.py`, `products.py`, `categories.py`, `movements.py` | `test_routes::test_pages_render_in_turkish_utf8`, `test_flows::test_navigation_links` | ✅ |
| AK-03 | `product_service`, `category_service` (CRUD, sil/arşivle) | `test_services` (CRUD), `test_flows::test_create_update_and_delete_product`, `test_category_management` | ✅ |
| AK-04 | `stock_service.record_movement` | `test_services::test_stock_in_and_out_*`, `test_flows::test_stock_in_and_out_with_insufficient_warning` | ✅ |
| AK-05 | `<header>/<nav>/<main>/<aside>/<section>`, `<label for>`, tablo + kart | axe denetimi (`test_accessibility_axe`) | ✅ |
| AK-06 | `app.css` Grid/Flexbox, 5 media query aralığı | `test_responsive_layout` (5 viewport) | ✅ |
| AK-07 | `forms.js` (istemci doğrulama), `app.js` (silme onay diyaloğu) | `test_client_side_validation_messages`, `test_create_update_and_delete_product` | ✅ |
| AK-08 | Blueprint'ler, GET liste/form, POST kayıt/silme; 405 | `test_wrong_method_returns_405` | ✅ |
| AK-09 | `base.html` + `{% extends %}`, `_macros.html`, `include` | Tüm sayfa testleri | ✅ |
| AK-10 | `schema.sql`: `kategoriler`, `urunler`, `stok_hareketleri` | `test_schema::test_tables_and_view_exist` | ✅ |
| AK-11 | Tüm SQL `?` parametreli | `test_sql_injection_in_search_is_harmless` | ✅ |
| AK-12 | `parse_price`, `parse_int`, koşullu UPDATE + CHECK | `test_negative_values_rejected`, `test_insufficient_stock_*`, `test_create_product_validation_errors` | ✅ |
| AK-13 | `GET /api/kritik-stok` + `app.js`/`dashboard.js` DOM güncellemesi | `test_api::test_critical_stock_endpoint`, `test_flows::test_quick_movement_updates_dashboard_via_api` | ✅ |
| AK-14 | Ürün formu (ad, kategori, fiyat, açılış, eşik), hareket formu (tip, adet) | `test_validators::test_product_form_valid`, `test_movement_form_valid` | ✅ |
| AK-15 | Servisler: CRUD, doğrulama, stok güncelleme, eşik, hareket kaydı | `test_services` | ✅ |
| AK-16 | Ürün listesi, hareket geçmişi, kritik uyarılar, panel | `test_dashboard_shows_live_metrics`, `test_movement_list_filters` | ✅ |
| AK-17 | Öneride sayılan 3 senaryo | `docs/TEST_REPORT.md` §"Öneride taahhüt edilen test senaryoları" | ✅ |
| AK-18 | Panel → form → Flask doğrulama → SQLite → redirect + flash | `test_flows` | ✅ |
| AK-19 | Kaynakça rapora eklenecek | — | ⏳ (rapor aşaması) |
| AK-20 | Kırtasiye örnek verisi (6 kategori, 48 ürün) | `test_seed_is_consistent_and_idempotent` | ✅ |
| FG-01/02 | `dashboard_service.summary` (canlı sorgular) | `test_dashboard_metrics_match_raw_sql`, `test_daily_flow_fills_gaps_and_sums` | ✅ |
| FG-03 | Benzersiz kod, durum, sıralama, sayfalama | `test_list_products_search_filter_sort_paginate`, `test_duplicate_code_*` | ✅ |
| FG-04 | `delete_or_archive`, `restore_product` | `test_delete_with_history_archives_and_restore`, `test_archive_and_restore_product_with_history` | ✅ |
| FG-05 | Kategori özetleri, ürünlü kategori silinemez | `test_category_summary_counts`, `test_category_with_products_delete_refused` | ✅ |
| FG-06 | Hareket formu, önizleme, yetersiz stok uyarısı | `test_stock_in_and_out_with_insufficient_warning` | ✅ |
| FG-07 | `ACILIS` hareketi, tek açılış indeksi | `test_create_product_records_opening_movement`, `test_only_one_opening_movement_per_product` | ✅ |
| FG-08 | `search.py` + `list.js` (debounce, kısmi HTML) | `test_search.py` (23), `test_turkish_search_variants_return_same_products`, `test_table_search_is_live_and_sortable` | ✅ |
| FG-09 | `GET /api/arama` + Ctrl+K paneli | `test_global_search_endpoint`, `test_global_search_turkish_and_keyboard` | ✅ |
| FG-10 | `product_service.reconcile`, `manage.py check`, panel göstergesi | `test_concurrent_stock_outs_never_oversell`, `test_rollback_when_ledger_insert_fails` | ✅ |
| FO-01 | `database.transaction()` | `test_rollback_when_ledger_insert_fails` | ✅ |
| FO-02 | `BEGIN IMMEDIATE` + koşullu UPDATE | `test_concurrent_stock_outs_never_oversell` | ✅ |
| FO-03 | `PRAGMA foreign_keys`, CHECK/UNIQUE | `test_schema.py` (25) | ✅ |
| FO-04 | `birim_fiyat_kurus INTEGER` | `test_price_has_no_float_rounding_error`, `test_money` | ✅ |
| FO-05 | `security.py` (CSRF, CSP), autoescape, `textContent` | `test_post_without_csrf_rejected`, `test_xss_is_escaped`, `test_api` (400/404/409/422) | ✅ |
| FO-06 | `run.py` 127.0.0.1, Waitress, debug yok | Kod incelemesi; kurulum testi (TEST_REPORT) | ✅ |
| FO-07 | UTF-8, `ensure_ascii=False`, TR biçimleri | `test_encoding.py`, `test_json_keeps_turkish_characters`, `test_formatting.py`, E2E mojibake | ✅ |
| FO-08 | Token kontrastları, focus halkası, klavye, reduced-motion | `test_accessibility_axe`, `test_keyboard_navigation_reaches_main_controls`, `test_modal_escape_returns_focus` | ✅ |
| FO-09 | Duyarlı CSS | `test_responsive_layout` | ✅ |
| FO-10 | Yerel font/ikon | `test_offline_assets_only` | ✅ |
| FO-11 | KURULUM/BASLAT/TEST_ET.bat | Temiz klasör kurulum testi (TEST_REPORT) | ✅ |
| FO-12 | `CREATE … IF NOT EXISTS`, seed yalnızca boşsa | `test_schema_is_idempotent_and_keeps_data`, yeniden kurulum testi, sayfa yenileme kalıcılığı | ✅ |
| FO-13 | DATA_SOURCE/DATA_TRANSFORMATION, `seed_meta.json` | Belirlenimci üretim (MD5 eşitliği, PROJECT_LOG) | ✅ |
