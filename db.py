import json
import sqlite3
from contextlib import closing

from ayarlar import (
    BASLANGIC_ESIK,
    BASLANGIC_KAPILARI,
    BASLANGIC_TOPLAMA_ESLESME_DK,
    BASLANGIC_TUR_SAATLERI,
    DB_YOLU,
)
from zaman import simdi


def baglanti():
    con = sqlite3.connect(DB_YOLU)
    con.row_factory = sqlite3.Row
    # SQLite yabancı anahtar kontrolünü her bağlantıda ayrıca açmak gerekir.
    con.execute("PRAGMA foreign_keys = ON")
    return con


def tablolari_olustur():
    # closing: bağlantıyı kapatır; içteki "with con": commit eder (hata olursa rollback).
    with closing(baglanti()) as con, con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS kutu (
                kutu_id TEXT PRIMARY KEY,
                ad      TEXT NOT NULL,
                tur     TEXT NOT NULL,
                enlem   REAL NOT NULL,
                boylam  REAL NOT NULL,
                gercek  INTEGER NOT NULL CHECK (gercek IN (0, 1))
            )
        """)
        # 9c-3: kutular silinmez, pasif yapılır. Eski veritabanlarına sütunlar eklenir.
        sutunlar = {s[1] for s in con.execute("PRAGMA table_info(kutu)")}
        if "aktif" not in sutunlar:
            con.execute("ALTER TABLE kutu ADD COLUMN aktif INTEGER NOT NULL DEFAULT 1")
        if "pasif_zamani" not in sutunlar:
            con.execute("ALTER TABLE kutu ADD COLUMN pasif_zamani TEXT")
        con.execute("""
            CREATE TABLE IF NOT EXISTS olcum (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                kutu_id  TEXT NOT NULL REFERENCES kutu(kutu_id),
                doluluk  REAL NOT NULL CHECK (doluluk BETWEEN 0 AND 100),
                zaman    TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS kapi (
                kapi_id TEXT PRIMARY KEY,
                ad      TEXT NOT NULL,
                enlem   REAL NOT NULL,
                boylam  REAL NOT NULL
            )
        """)
        # API'nin çalıştığı aralıklar (sistem çalışma süresi): açılışta yeni satır, sonra "son" düzenli güncellenir.
        con.execute("""
            CREATE TABLE IF NOT EXISTS calisma (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                baslangic  TEXT NOT NULL,
                son        TEXT NOT NULL
            )
        """)
        # Sistem ayarları (tek satır). Başlangıç değerleri sadece ilk kurulumda yazılır.
        con.execute("""
            CREATE TABLE IF NOT EXISTS ayar (
                id                  INTEGER PRIMARY KEY CHECK (id = 1),
                esik                INTEGER NOT NULL CHECK (esik BETWEEN 1 AND 100),
                tur_saatleri        TEXT NOT NULL,   -- JSON liste, ör. [8, 16]
                toplama_eslesme_dk  INTEGER NOT NULL CHECK (toplama_eslesme_dk BETWEEN 1 AND 120),
                guncelleme          TEXT,
                guncelleyen         TEXT
            )
        """)
        con.execute(
            "INSERT OR IGNORE INTO ayar (id, esik, tur_saatleri, toplama_eslesme_dk) VALUES (1, ?, ?, ?)",
            (BASLANGIC_ESIK, json.dumps(list(BASLANGIC_TUR_SAATLERI)), BASLANGIC_TOPLAMA_ESLESME_DK),
        )
        # Kullanıcılar (silinmez, pasif yapılır) ve oturumlar (token özeti; token'ın kendisi saklanmaz).
        con.execute("""
            CREATE TABLE IF NOT EXISTS kullanici (
                kullanici_adi  TEXT PRIMARY KEY,
                sifre_ozeti    TEXT NOT NULL,
                rol            TEXT NOT NULL CHECK (rol IN ('yonetici', 'toplayici')),
                aktif          INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1)),
                olusturma      TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS oturum (
                token_ozeti    TEXT PRIMARY KEY,
                kullanici_adi  TEXT NOT NULL REFERENCES kullanici(kullanici_adi),
                olusturma      TEXT NOT NULL,
                bitis          TEXT NOT NULL
            )
        """)
        # "Toplandı" butonu basışları (9c-4). Sensörle eşleştirme sorgu anında yapılır (toplama.py).
        con.execute("""
            CREATE TABLE IF NOT EXISTS toplama_bildirimi (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                kutu_id        TEXT NOT NULL REFERENCES kutu(kutu_id),
                kullanici_adi  TEXT NOT NULL REFERENCES kullanici(kullanici_adi),
                zaman          TEXT NOT NULL
            )
        """)
        # Panel sık soracağı için (son 24 saat): zamana göre ölçüm ve bildirim arama.
        con.execute("CREATE INDEX IF NOT EXISTS olcum_zaman ON olcum (zaman)")
        con.execute("CREATE INDEX IF NOT EXISTS toplama_bildirimi_zaman ON toplama_bildirimi (zaman)")
        # Prototipteki tek gerçek kutu.
        # Koordinat kesin (Oğuz onayladı): kampüs içinde, Yol 23 kenarında. Değişirse PUT /kutular/kutu1.
        con.execute("""
            INSERT OR IGNORE INTO kutu (kutu_id, ad, tur, enlem, boylam, gercek)
            VALUES ('kutu1', 'Kutu 1', 'genel', 40.951911, 29.390627, 1)
        """)
        # Kapılar sadece ilk kurulumda eklenir; sonradan API ile değiştirilen konumun üzerine yazılmaz.
        con.executemany(
            "INSERT OR IGNORE INTO kapi (kapi_id, ad, enlem, boylam) VALUES (?, ?, ?, ?)",
            BASLANGIC_KAPILARI,
        )


def ayarlari_getir():
    # {"esik", "tur_saatleri" (liste), "toplama_eslesme_dk", "guncelleme", "guncelleyen"}
    with closing(baglanti()) as con:
        satir = con.execute(
            "SELECT esik, tur_saatleri, toplama_eslesme_dk, guncelleme, guncelleyen FROM ayar WHERE id = 1"
        ).fetchone()
    ayar = dict(satir)
    ayar["tur_saatleri"] = json.loads(ayar["tur_saatleri"])
    return ayar


def ayarlari_guncelle(degisiklikler, guncelleyen):
    # degisiklikler: esik / tur_saatleri / toplama_eslesme_dk alanlarından gönderilenler (doğrulanmış).
    alanlar = {k: (json.dumps(v) if k == "tur_saatleri" else v) for k, v in degisiklikler.items()}
    alanlar["guncelleme"] = simdi().isoformat(timespec="seconds")
    alanlar["guncelleyen"] = guncelleyen
    with closing(baglanti()) as con, con:
        con.execute(
            "UPDATE ayar SET " + ", ".join(f"{k} = ?" for k in alanlar) + " WHERE id = 1",
            list(alanlar.values()),
        )
    return ayarlari_getir()


def kullanici_getir(kullanici_adi):
    with closing(baglanti()) as con:
        satir = con.execute("SELECT * FROM kullanici WHERE kullanici_adi = ?", (kullanici_adi,)).fetchone()
    return dict(satir) if satir else None


def kullanicilari_getir():
    with closing(baglanti()) as con:
        satirlar = con.execute("SELECT * FROM kullanici ORDER BY rol DESC, kullanici_adi").fetchall()
    return [dict(s) for s in satirlar]


def kullanici_ekle(kullanici_adi, sifre_ozeti, rol, olusturma):
    # Eklenirse True, aynı ad varsa False.
    with closing(baglanti()) as con, con:
        imlec = con.execute(
            "INSERT OR IGNORE INTO kullanici (kullanici_adi, sifre_ozeti, rol, aktif, olusturma) VALUES (?, ?, ?, 1, ?)",
            (kullanici_adi, sifre_ozeti, rol, olusturma),
        )
    return imlec.rowcount == 1


def kullanici_guncelle(kullanici_adi, alanlar):
    # alanlar: sifre_ozeti / rol / aktif
    with closing(baglanti()) as con, con:
        con.execute(
            "UPDATE kullanici SET " + ", ".join(f"{k} = ?" for k in alanlar) + " WHERE kullanici_adi = ?",
            [*alanlar.values(), kullanici_adi],
        )


def aktif_yonetici_sayisi():
    with closing(baglanti()) as con:
        return con.execute("SELECT COUNT(*) FROM kullanici WHERE rol = 'yonetici' AND aktif = 1").fetchone()[0]


def oturum_ekle(token_ozeti, kullanici_adi, olusturma, bitis):
    with closing(baglanti()) as con, con:
        con.execute("INSERT INTO oturum (token_ozeti, kullanici_adi, olusturma, bitis) VALUES (?, ?, ?, ?)",
                    (token_ozeti, kullanici_adi, olusturma, bitis))


def oturum_getir(token_ozeti):
    with closing(baglanti()) as con:
        satir = con.execute("SELECT * FROM oturum WHERE token_ozeti = ?", (token_ozeti,)).fetchone()
    return dict(satir) if satir else None


def oturum_sil(token_ozeti):
    with closing(baglanti()) as con, con:
        con.execute("DELETE FROM oturum WHERE token_ozeti = ?", (token_ozeti,))


def oturumlari_sil(kullanici_adi, haric_token_ozeti=None):
    # Kullanıcının bütün oturumları (istenirse biri hariç).
    with closing(baglanti()) as con, con:
        con.execute("DELETE FROM oturum WHERE kullanici_adi = ? AND token_ozeti != ?",
                    (kullanici_adi, haric_token_ozeti or ""))


def suresi_dolan_oturumlari_sil(simdiki):
    with closing(baglanti()) as con, con:
        con.execute("DELETE FROM oturum WHERE bitis <= ?", (simdiki,))


def kutu_var_mi(kutu_id):
    with closing(baglanti()) as con:
        satir = con.execute("SELECT 1 FROM kutu WHERE kutu_id = ?", (kutu_id,)).fetchone()
    return satir is not None


def kutulari_son_olcumle_getir(pasif_dahil=False):
    # Her kutu, en son ölçümüyle birlikte gelir. Ölçümü olmayan kutuda doluluk ve zaman None olur.
    # Varsayılan: sadece aktif kutular (pasif_dahil=True: hepsi).
    # "En son" önce zamana göre belirlenir, zaman eşitse id'ye bakılır.
    # Sebep: simülatör geçmiş tarihli veri yazabilir, bu durumda id sırası zaman sırasıyla aynı olmaz.
    # zaman ISO formatında (YYYY-MM-DDTHH:MM:SS) tutulduğu için metin sıralaması zaman sıralamasıyla aynıdır.
    with closing(baglanti()) as con:
        satirlar = con.execute("""
            SELECT k.kutu_id, k.ad, k.tur, k.enlem, k.boylam, k.gercek, k.aktif, k.pasif_zamani,
                   o.doluluk, o.zaman
            FROM kutu k
            LEFT JOIN (
                SELECT kutu_id, doluluk, zaman,
                       ROW_NUMBER() OVER (
                           PARTITION BY kutu_id ORDER BY zaman DESC, id DESC
                       ) AS sira
                FROM olcum
            ) o ON o.kutu_id = k.kutu_id AND o.sira = 1
            WHERE k.aktif = 1 OR ?
            -- Önce uzunluk, sonra metin: kutu1, kutu2, ..., kutu10 (numara sırası).
            ORDER BY LENGTH(k.kutu_id), k.kutu_id
        """, (int(pasif_dahil),)).fetchall()
    return [_kutu_sozlugu(s) for s in satirlar]


def olcumleri_getir(baslangic, bitis=None, kutu_id=None):
    # baslangic–bitis (ISO metin, ikisi de dahil) arasındaki ölçümler; kutu_id verilirse sadece o kutu.
    # Sıra: kutu, sonra zaman, eşitlikte id (son ölçüm mantığıyla aynı).
    sorgu = "SELECT id, kutu_id, doluluk, zaman FROM olcum WHERE zaman >= ?"
    parametreler = [baslangic]
    if bitis is not None:
        sorgu += " AND zaman <= ?"
        parametreler.append(bitis)
    if kutu_id is not None:
        sorgu += " AND kutu_id = ?"
        parametreler.append(kutu_id)
    sorgu += " ORDER BY kutu_id, zaman, id"
    with closing(baglanti()) as con:
        satirlar = con.execute(sorgu, parametreler).fetchall()
    return [dict(s) for s in satirlar]


def kutu_getir(kutu_id):
    # Kutunun bilgileri (ölçümsüz); yoksa None.
    with closing(baglanti()) as con:
        satir = con.execute(
            "SELECT kutu_id, ad, tur, enlem, boylam, gercek, aktif, pasif_zamani FROM kutu WHERE kutu_id = ?", (kutu_id,)
        ).fetchone()
    return _kutu_sozlugu(satir) if satir else None


def _kutu_sozlugu(satir):
    kutu = dict(satir)
    kutu["aktif"] = bool(kutu["aktif"])
    return kutu


def kutu_ekle(kutu_id, ad, tur, enlem, boylam, gercek):
    # Kutu yoksa eklenir ve True döner. Varsa hiçbir şey değişmez, False döner
    # (API'den değiştirilmiş konumun üzerine yazılmaz).
    with closing(baglanti()) as con, con:
        imlec = con.execute("""
            INSERT OR IGNORE INTO kutu (kutu_id, ad, tur, enlem, boylam, gercek)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (kutu_id, ad, tur, enlem, boylam, gercek))
    return imlec.rowcount == 1


def kutu_guncelle(kutu_id, alanlar):
    # alanlar: ad / tur / enlem / boylam (ölçümler aynı kalır). Kutu varsa True.
    with closing(baglanti()) as con, con:
        imlec = con.execute(
            "UPDATE kutu SET " + ", ".join(f"{k} = ?" for k in alanlar) + " WHERE kutu_id = ?",
            [*alanlar.values(), kutu_id],
        )
    return imlec.rowcount == 1


def kutu_aktiflik_degistir(kutu_id, aktif):
    # Pasif yaparken pasif_zamani yazılır, geri açınca silinir. Durum zaten istenen gibiyse False.
    with closing(baglanti()) as con, con:
        imlec = con.execute(
            "UPDATE kutu SET aktif = ?, pasif_zamani = ? WHERE kutu_id = ? AND aktif != ?",
            (int(aktif), None if aktif else simdi().isoformat(timespec="seconds"), kutu_id, int(aktif)),
        )
    return imlec.rowcount == 1


def ilk_olcum_zamani(kutu_id):
    # Kutunun ilk ölçümünün zamanı (ISO metin); ölçüm yoksa None.
    with closing(baglanti()) as con:
        satir = con.execute("SELECT MIN(zaman) FROM olcum WHERE kutu_id = ?", (kutu_id,)).fetchone()
    return satir[0]


def calisma_baslat(zaman):
    # API açıldı: yeni çalışma aralığı. Dönüş: satır id.
    with closing(baglanti()) as con, con:
        imlec = con.execute("INSERT INTO calisma (baslangic, son) VALUES (?, ?)", (zaman, zaman))
    return imlec.lastrowid


def calisma_guncelle(kayit_id, zaman):
    with closing(baglanti()) as con, con:
        con.execute("UPDATE calisma SET son = ? WHERE id = ?", (zaman, kayit_id))


def calisma_kayitlari():
    with closing(baglanti()) as con:
        satirlar = con.execute("SELECT id, baslangic, son FROM calisma ORDER BY baslangic, id").fetchall()
    return [dict(s) for s in satirlar]


def kapilari_getir():
    with closing(baglanti()) as con:
        satirlar = con.execute("SELECT kapi_id, ad, enlem, boylam FROM kapi ORDER BY kapi_id").fetchall()
    return [dict(s) for s in satirlar]


def kapi_getir(kapi_id):
    with closing(baglanti()) as con:
        satir = con.execute(
            "SELECT kapi_id, ad, enlem, boylam FROM kapi WHERE kapi_id = ?", (kapi_id,)
        ).fetchone()
    return dict(satir) if satir else None


def kapi_konum_guncelle(kapi_id, enlem, boylam):
    # Kapı varsa konumu güncellenir ve True döner; yoksa False.
    with closing(baglanti()) as con, con:
        imlec = con.execute(
            "UPDATE kapi SET enlem = ?, boylam = ? WHERE kapi_id = ?", (enlem, boylam, kapi_id)
        )
    return imlec.rowcount == 1


def sanal_olcumleri_sil():
    # Sadece sanal kutuların (gercek = 0) ölçümleri silinir; gerçek kutunun verisine dokunulmaz.
    with closing(baglanti()) as con, con:
        imlec = con.execute(
            "DELETE FROM olcum WHERE kutu_id IN (SELECT kutu_id FROM kutu WHERE gercek = 0)"
        )
    return imlec.rowcount


def olcumleri_toplu_ekle(olcumler):
    # olcumler: (kutu_id, doluluk, zaman) listesi. Tek işlemde yazılır (geçmiş veri üretimi için).
    with closing(baglanti()) as con, con:
        con.executemany("INSERT INTO olcum (kutu_id, doluluk, zaman) VALUES (?, ?, ?)", olcumler)


def toplama_bildirimi_ekle(kutu_id, kullanici_adi):
    zaman = simdi().isoformat(timespec="seconds")
    with closing(baglanti()) as con, con:
        imlec = con.execute("INSERT INTO toplama_bildirimi (kutu_id, kullanici_adi, zaman) VALUES (?, ?, ?)",
                            (kutu_id, kullanici_adi, zaman))
    return {"bildirim_id": imlec.lastrowid, "kutu_id": kutu_id, "zaman": zaman, "kullanici_adi": kullanici_adi}


def toplama_bildirimlerini_getir(baslangic, bitis=None, kutu_id=None):
    # baslangic–bitis (dahil) arasındaki buton basışları, zamana göre.
    sorgu = "SELECT id AS bildirim_id, kutu_id, zaman, kullanici_adi FROM toplama_bildirimi WHERE zaman >= ?"
    parametreler = [baslangic]
    if bitis is not None:
        sorgu += " AND zaman <= ?"
        parametreler.append(bitis)
    if kutu_id is not None:
        sorgu += " AND kutu_id = ?"
        parametreler.append(kutu_id)
    with closing(baglanti()) as con:
        satirlar = con.execute(sorgu + " ORDER BY zaman, id", parametreler).fetchall()
    return [dict(s) for s in satirlar]


def olcum_ekle(kutu_id, doluluk):
    # Zamanı sunucu yazar: İstanbul saati, ISO formatı, saniye hassasiyeti.
    zaman = simdi().isoformat(timespec="seconds")
    with closing(baglanti()) as con, con:
        imlec = con.execute(
            "INSERT INTO olcum (kutu_id, doluluk, zaman) VALUES (?, ?, ?)",
            (kutu_id, doluluk, zaman),
        )
    return {"id": imlec.lastrowid, "kutu_id": kutu_id, "doluluk": doluluk, "zaman": zaman}
