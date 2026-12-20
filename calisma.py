# Sistem çalışma süresi (afişteki hedef ≥ %99).
# API açılınca "calisma" tablosuna yeni bir aralık yazılır; açık kaldığı sürece "son" alanı
# CALISMA_KAYIT_ARALIGI_SN'de bir güncellenir, kapanırken de son kez güncellenir.
# API çökerse en fazla bir aralık (60 sn) kayıp sayılır. Ölçüm, ilk kayıttan itibaren başlar.

import asyncio
import logging
import sqlite3
from datetime import datetime

from ayarlar import CALISMA_KAYIT_ARALIGI_SN
from db import calisma_baslat, calisma_guncelle, calisma_kayitlari
from zaman import simdi

logger = logging.getLogger("uvicorn.error")
_aktif_id = None  # bu API sürecinin kaydı


def _simdi():
    return simdi().isoformat(timespec="seconds")


def baslat():
    global _aktif_id
    _aktif_id = calisma_baslat(_simdi())


def bitir():
    if _aktif_id is not None:
        calisma_guncelle(_aktif_id, _simdi())


async def kayit_dongusu():
    while True:
        await asyncio.sleep(CALISMA_KAYIT_ARALIGI_SN)
        try:
            calisma_guncelle(_aktif_id, _simdi())
        except sqlite3.Error as hata:
            # Tek bir güncelleme kaçarsa döngü durmasın (ör. veritabanı anlık kilitli).
            logger.warning("Çalışma kaydı güncellenemedi: %s", hata)


def calisma_orani(baslangic, bitis):
    # [baslangic, bitis] döneminde API'nin açık olduğu sürenin oranı. Kayıt yoksa None.
    # Dönem ilk kayıttan önce başlıyorsa ölçüm ilk kayıttan başlar (öncesi bilinmiyor).
    araliklar = []
    for k in calisma_kayitlari():
        b, s = datetime.fromisoformat(k["baslangic"]), datetime.fromisoformat(k["son"])
        if k["id"] == _aktif_id:
            s = bitis  # rapor şu an bu süreçte hesaplanıyor: API şu ana kadar açık
        araliklar.append((b, s))
    if not araliklar:
        return None
    olcum_bas = max(baslangic, min(b for b, _ in araliklar))
    toplam = (bitis - olcum_bas).total_seconds()
    if toplam <= 0:
        return None

    # Çakışan aralıklar birleştirilir, sonra dönemle kesişen kısım toplanır.
    birlesik = []
    for b, s in sorted(araliklar):
        if birlesik and b <= birlesik[-1][1]:
            birlesik[-1][1] = max(birlesik[-1][1], s)
        else:
            birlesik.append([b, s])
    acik = 0.0
    kesintiler = []
    onceki_son = olcum_bas
    for b, s in birlesik:
        b, s = max(b, olcum_bas), min(s, bitis)
        if s <= b:
            continue
        if b > onceki_son:
            kesintiler.append((b - onceki_son).total_seconds())
        acik += (s - b).total_seconds()
        onceki_son = max(onceki_son, s)
    if onceki_son < bitis:
        kesintiler.append((bitis - onceki_son).total_seconds())
    return {
        "olcum_baslangici": olcum_bas.isoformat(timespec="seconds"),
        "sure_yuzde": round(acik / toplam * 100, 2),
        "kesinti_sayisi": len(kesintiler),
        "en_uzun_kesinti_sn": round(max(kesintiler)) if kesintiler else 0,
    }
