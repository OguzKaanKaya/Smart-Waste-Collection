import sqlite3
from contextlib import closing

from ayarlar import DB_YOLU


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
        con.execute("""
            CREATE TABLE IF NOT EXISTS olcum (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                kutu_id  TEXT NOT NULL REFERENCES kutu(kutu_id),
                doluluk  REAL NOT NULL CHECK (doluluk BETWEEN 0 AND 100),
                zaman    TEXT NOT NULL
            )
        """)
        # Prototipteki tek gerçek kutu.
        # GEÇİCİ koordinat: kampüsün yaklaşık konumu, ekip karar verince güncellenecek.
        con.execute("""
            INSERT OR IGNORE INTO kutu (kutu_id, ad, tur, enlem, boylam, gercek)
            VALUES ('kutu1', 'Kutu 1', 'genel', 40.9475, 29.3800, 1)
        """)
