-- Küçük İşletmeler İçin Stok Yönetim Sistemi — SQLite şeması
-- Tüm ifadeler IF NOT EXISTS: tekrar çalıştırmak mevcut veriyi SİLMEZ.
-- Açıklamalar: docs/DATABASE_SCHEMA.md

PRAGMA foreign_keys = ON;

-- 1) Kategoriler -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kategoriler (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    ad                TEXT    NOT NULL UNIQUE COLLATE NOCASE
                      CHECK (length(trim(ad)) BETWEEN 2 AND 60),
    aciklama          TEXT    NOT NULL DEFAULT ''
                      CHECK (length(aciklama) <= 200),
    olusturma_zamani  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- 2) Ürünler -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS urunler (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    urun_kodu          TEXT    NOT NULL UNIQUE
                       CHECK (length(urun_kodu) BETWEEN 3 AND 20
                              AND urun_kodu = upper(urun_kodu)
                              AND urun_kodu NOT GLOB '*[^A-Z0-9-]*'),
    ad                 TEXT    NOT NULL
                       CHECK (length(trim(ad)) BETWEEN 2 AND 120),
    kategori_id        INTEGER NOT NULL
                       REFERENCES kategoriler(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    birim_fiyat_kurus  INTEGER NOT NULL
                       CHECK (birim_fiyat_kurus >= 0 AND birim_fiyat_kurus <= 100000000),
    stok_miktari       INTEGER NOT NULL DEFAULT 0
                       CHECK (stok_miktari >= 0),
    kritik_esik        INTEGER NOT NULL DEFAULT 5
                       CHECK (kritik_esik >= 0 AND kritik_esik <= 100000),
    aciklama           TEXT    NOT NULL DEFAULT ''
                       CHECK (length(aciklama) <= 500),
    aktif              INTEGER NOT NULL DEFAULT 1
                       CHECK (aktif IN (0, 1)),
    olusturma_zamani   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    guncelleme_zamani  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS ix_urunler_kategori ON urunler(kategori_id);
CREATE INDEX IF NOT EXISTS ix_urunler_aktif_stok ON urunler(aktif, stok_miktari);

-- 3) Stok hareketleri (değiştirilemez defter) --------------------------------
CREATE TABLE IF NOT EXISTS stok_hareketleri (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    urun_id        INTEGER NOT NULL
                   REFERENCES urunler(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    hareket_tipi   TEXT    NOT NULL
                   CHECK (hareket_tipi IN ('ACILIS', 'GIRIS', 'CIKIS')),
    miktar         INTEGER NOT NULL CHECK (miktar > 0 AND miktar <= 1000000),
    onceki_stok    INTEGER NOT NULL CHECK (onceki_stok >= 0),
    sonraki_stok   INTEGER NOT NULL CHECK (sonraki_stok >= 0),
    islem_tarihi   TEXT    NOT NULL
                   CHECK (islem_tarihi GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    aciklama       TEXT    NOT NULL DEFAULT '' CHECK (length(aciklama) <= 200),
    kayit_zamani   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    -- Aritmetik tutarlılık: giriş/açılış artırır, çıkış azaltır
    CHECK (
        (hareket_tipi IN ('ACILIS', 'GIRIS') AND sonraki_stok = onceki_stok + miktar)
        OR (hareket_tipi = 'CIKIS' AND sonraki_stok = onceki_stok - miktar)
    )
);

CREATE INDEX IF NOT EXISTS ix_hareket_urun_tarih ON stok_hareketleri(urun_id, islem_tarihi);
CREATE INDEX IF NOT EXISTS ix_hareket_tarih ON stok_hareketleri(islem_tarihi);

-- Bir ürünün yalnızca bir açılış hareketi olabilir
CREATE UNIQUE INDEX IF NOT EXISTS ux_hareket_tek_acilis
    ON stok_hareketleri(urun_id) WHERE hareket_tipi = 'ACILIS';

-- Hareket defteri değiştirilemez ve silinemez (düzeltme = ters hareket)
CREATE TRIGGER IF NOT EXISTS trg_hareket_guncellenemez
BEFORE UPDATE ON stok_hareketleri
BEGIN
    SELECT RAISE(ABORT, 'Stok hareketleri değiştirilemez');
END;

CREATE TRIGGER IF NOT EXISTS trg_hareket_silinemez
BEFORE DELETE ON stok_hareketleri
BEGIN
    SELECT RAISE(ABORT, 'Stok hareketleri silinemez');
END;

-- Ürün güncellendiğinde zaman damgası
CREATE TRIGGER IF NOT EXISTS trg_urun_guncelleme_zamani
AFTER UPDATE OF urun_kodu, ad, kategori_id, birim_fiyat_kurus, kritik_esik, aciklama, aktif
ON urunler
BEGIN
    UPDATE urunler SET guncelleme_zamani = datetime('now', 'localtime') WHERE id = NEW.id;
END;

-- Kullanıcıya dönük görünüm: stok durumu tek yerde hesaplanır
CREATE VIEW IF NOT EXISTS v_urun_durum AS
SELECT u.*,
       k.ad AS kategori_adi,
       u.stok_miktari * u.birim_fiyat_kurus AS stok_degeri_kurus,
       CASE
           WHEN u.stok_miktari = 0 THEN 'TUKENDI'
           WHEN u.stok_miktari <= u.kritik_esik THEN 'KRITIK'
           ELSE 'YETERLI'
       END AS stok_durumu
FROM urunler u
JOIN kategoriler k ON k.id = u.kategori_id;
