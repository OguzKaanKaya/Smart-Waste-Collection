# Kutu durumu tek yerde hesaplanır: /kutular, /uyarilar ve ileride rota bunu kullanır.

from ayarlar import ESIK
from db import kutulari_son_olcumle_getir

TOPLANMALI = "toplanmalı"
NORMAL = "normal"
VERI_YOK = "veri yok"


def durum_hesapla(doluluk):
    if doluluk is None:
        return VERI_YOK
    if doluluk >= ESIK:
        return TOPLANMALI
    return NORMAL


def kutulari_durumla_getir():
    kutular = kutulari_son_olcumle_getir()
    for kutu in kutular:
        kutu["durum"] = durum_hesapla(kutu["doluluk"])
    return kutular
