# Kutu durumu tek yerde hesaplanır: /kutular, /uyarilar, rota ve rapor bunu kullanır.
# Eşik veritabanındaki ayarlardan gelir (GET/PUT /ayarlar).

from db import ayarlari_getir, kutulari_son_olcumle_getir

TOPLANMALI = "toplanmalı"
NORMAL = "normal"
VERI_YOK = "veri yok"


def durum_hesapla(doluluk, esik):
    if doluluk is None:
        return VERI_YOK
    if doluluk >= esik:
        return TOPLANMALI
    return NORMAL


def kutulari_durumla_getir(pasif_dahil=False):
    # Varsayılan: sadece aktif kutular (uyarılar ve rota pasif kutuları görmez).
    esik = ayarlari_getir()["esik"]
    kutular = kutulari_son_olcumle_getir(pasif_dahil)
    for kutu in kutular:
        kutu["durum"] = durum_hesapla(kutu["doluluk"], esik)
    return kutular
