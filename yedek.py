# Günlük veritabanı yedeği.
# API açıkken saatte bir kontrol edilir: saat YEDEK_SAATI'ni (İstanbul) geçtiyse ve o günün yedeği yoksa
# alınır. API açılışında da aynı kontrol yapılır (03:00'ten sonra açıldıysa o günün yedeği hemen alınır).
# Yedekler veritabanının yanındaki "yedek" klasöründe: atik-YYYY-MM-DD.db. Son YEDEK_SAYISI kopya tutulur.
# SQLite'ın kendi yedekleme yöntemi kullanılır (API yazarken de tutarlı kopya alır).
# Not: Yedekler aynı diskte durur; diskin kendisi kaybolursa onlar da gider. Bilgisayara kopya
# indirmek için README'deki "railway volume files download" komutu kullanılır.

import asyncio
import logging
import sqlite3
from contextlib import closing
from pathlib import Path

from ayarlar import DB_YOLU, YEDEK_SAATI, YEDEK_SAYISI
from db import baglanti
from zaman import simdi

logger = logging.getLogger("uvicorn.error")
KONTROL_ARALIGI_SN = 3600
YEDEK_KLASORU = Path(DB_YOLU).resolve().parent / "yedek"


def yedek_al(gun):
    # "gun" tarihli yedeği yazar (önce geçici dosyaya, bitince adını değiştirir). Dosya yolunu döner.
    YEDEK_KLASORU.mkdir(parents=True, exist_ok=True)
    hedef = YEDEK_KLASORU / f"atik-{gun.isoformat()}.db"
    gecici = hedef.with_suffix(".db.tmp")
    with closing(baglanti()) as kaynak, closing(sqlite3.connect(gecici)) as kopya:
        kaynak.backup(kopya)
    gecici.replace(hedef)
    return hedef


def eski_yedekleri_sil():
    # İsimler tarih içerdiği için ada göre sıralama = tarihe göre sıralama.
    yedekler = sorted(YEDEK_KLASORU.glob("atik-*.db"))
    for dosya in yedekler[:-YEDEK_SAYISI]:
        dosya.unlink()


def gerekirse_yedek_al():
    # Saat YEDEK_SAATI'ni geçtiyse ve bugünün yedeği yoksa alır. Alınan dosyanın yolunu ya da None döner.
    an = simdi()
    if an.hour < YEDEK_SAATI or (YEDEK_KLASORU / f"atik-{an.date().isoformat()}.db").exists():
        return None
    dosya = yedek_al(an.date())
    eski_yedekleri_sil()
    return dosya


async def yedek_dongusu():
    while True:
        try:
            dosya = await asyncio.to_thread(gerekirse_yedek_al)
            if dosya:
                logger.info("Veritabanı yedeği alındı: %s", dosya)
        except (OSError, sqlite3.Error) as hata:
            # Yedek alınamazsa API çalışmaya devam eder, bir sonraki kontrolde tekrar denenir.
            logger.warning("Veritabanı yedeği alınamadı: %s", hata)
        await asyncio.sleep(KONTROL_ARALIGI_SN)
