# Kampüs sınırı ve yol dosyalarından konum kontrolleri.
#   - Kutu: kampüs sınırı içinde (sınırın tam üstü içeride sayılır) ve en yakın yola
#     en fazla KUTU_YOL_MAKS_UZAKLIK_M uzakta olmalı.
#   - Kapı: sınır kontrolünden muaf, ama yol ağının üzerinde olmalı (KAPI_YOL_MAKS_UZAKLIK_M).
# Dosyalar her kullanımda kontrol edilir; değişmişse yeniden okunur (API'yi yeniden başlatmaya gerek yok).
# Mesafeler metre cinsinden: koordinatlar kampüs çevresinde düz bir düzleme çevrilir
# (eşdikdörtgen izdüşüm; ~1 km'lik alanda hata santimetre mertebesinde).

import json
import logging
import math
import os

import shapely
from shapely.geometry import Point, shape

from ayarlar import KAPI_YOL_MAKS_UZAKLIK_M, KUTU_YOL_MAKS_UZAKLIK_M, SINIR_DOSYASI, YOL_DOSYASI

logger = logging.getLogger("uvicorn.error")
DUNYA_YARICAPI_M = 6371008.8


class KonumVerisiHatasi(Exception):
    # Sınır veya yol dosyası yok ya da bozuk.
    pass


_onbellek = {}    # dosya yolu -> (değişme zamanı, çözümlenmiş veri)
_degisince = []   # bir dosya yeniden okununca çağrılacak fonksiyonlar


def degisince(fonksiyon):
    _degisince.append(fonksiyon)


def _oku(yol, cozumle):
    try:
        zaman = os.stat(yol).st_mtime_ns
    except OSError:
        raise KonumVerisiHatasi(f"{yol} bulunamadı")
    kayit = _onbellek.get(yol)
    if kayit and kayit[0] == zaman:
        return kayit[1]
    try:
        with open(yol, encoding="utf-8") as f:
            veri = cozumle(json.load(f))
    except Exception as hata:
        raise KonumVerisiHatasi(f"{yol} okunamadı: {hata}") from hata
    _onbellek[yol] = (zaman, veri)
    if kayit:
        logger.info("%s değişti, yeniden okundu.", yol)
        for fonksiyon in _degisince:
            fonksiyon()
    return veri


def _katsayilar(enlem0):
    # 1 derece boylam ve 1 derece enlem kaç metre (enlem0 civarında)
    return (math.radians(1) * DUNYA_YARICAPI_M * math.cos(math.radians(enlem0)),
            math.radians(1) * DUNYA_YARICAPI_M)


def metreye(geometri, enlem0):
    # [boylam, enlem] derece -> [x, y] metre
    kx, ky = _katsayilar(enlem0)
    return shapely.transform(geometri, lambda k: k * [kx, ky])


def dereceye(x, y, enlem0):
    # metreye'nin tersi: [x, y] metre -> (enlem, boylam) derece
    kx, ky = _katsayilar(enlem0)
    return y / ky, x / kx


def _siniri_cozumle(veri):
    parcalar = [shape(f["geometry"]) for f in veri["features"]]
    for p in parcalar:
        if p.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"çokgen olmayan geometri: {p.geom_type}")
    if not parcalar:
        raise ValueError("çokgen yok")
    return {"cokgen": shapely.union_all(parcalar), "geojson": veri}


def _yollari_cozumle(veri):
    yollar = []
    for f in veri["features"]:
        cizgi = shape(f["geometry"])
        if cizgi.geom_type != "LineString":
            raise ValueError(f"her yol tek parça çizgi (LineString) olmalı, gelen: {cizgi.geom_type}")
        no = int(f["properties"]["yol_no"])
        yollar.append({"yol_no": no, "ad": f["properties"].get("ad") or f"Yol {no}", "cizgi": cizgi})
    if not yollar:
        raise ValueError("hiç yol yok")
    numaralar = [y["yol_no"] for y in yollar]
    tekrar = sorted({n for n in numaralar if numaralar.count(n) > 1})
    if tekrar:
        raise ValueError(f"yol_no tekrar ediyor: {tekrar}")
    _, guney, _, kuzey = shapely.union_all([y["cizgi"] for y in yollar]).bounds
    enlem0 = (guney + kuzey) / 2
    for y in yollar:
        y["cizgi_m"] = metreye(y["cizgi"], enlem0)
    return {"yollar": yollar, "enlem0": enlem0}


def _sinir():
    return _oku(SINIR_DOSYASI, _siniri_cozumle)


def _yol_agi():
    return _oku(YOL_DOSYASI, _yollari_cozumle)


def yol_verisi():
    # Okunmuş yol dosyası: {"yollar": [{yol_no, ad, cizgi, cizgi_m}], "enlem0"}. Dosya değişince yeni nesne döner.
    return _yol_agi()


def sinir_geojson():
    return _sinir()["geojson"]


def kampus_icinde(enlem, boylam):
    return _sinir()["cokgen"].covers(Point(boylam, enlem))


def en_yakin_yol(enlem, boylam):
    ag = _yol_agi()
    nokta = metreye(Point(boylam, enlem), ag["enlem0"])
    yol, mesafe = min(((y, y["cizgi_m"].distance(nokta)) for y in ag["yollar"]), key=lambda t: t[1])
    return {"yol_no": yol["yol_no"], "ad": yol["ad"], "mesafe_m": round(mesafe, 1)}


def kutu_konum_hatasi(enlem, boylam):
    # Kutu konumu uygunsa None, değilse hata mesajı.
    if not kampus_icinde(enlem, boylam):
        return "Konum kampüs sınırı dışında"
    yol = en_yakin_yol(enlem, boylam)
    if yol["mesafe_m"] > KUTU_YOL_MAKS_UZAKLIK_M:
        return (f"Konum en yakın yoldan {KUTU_YOL_MAKS_UZAKLIK_M} m'den uzak "
                f"(en yakın: {yol['ad']}, {yol['mesafe_m']} m)")
    return None


def kapi_konum_hatasi(enlem, boylam):
    # Kapı konumu uygunsa None, değilse hata mesajı. Kapılar sınır kontrolünden muaftır.
    yol = en_yakin_yol(enlem, boylam)
    if yol["mesafe_m"] > KAPI_YOL_MAKS_UZAKLIK_M:
        return (f"Kapı yol ağının üzerinde değil (en yakın: {yol['ad']}, {yol['mesafe_m']} m; "
                f"en fazla {KAPI_YOL_MAKS_UZAKLIK_M} m olabilir)")
    return None


def konum_uyarilari(kutular, kapilar):
    # Kayıtlı konumlar dosyalarla uyumlu mu? (Dosya sonradan değişirse dışarıda kalan kutu olabilir.)
    uyarilar = []
    for k in kutular:
        hata = kutu_konum_hatasi(k["enlem"], k["boylam"])
        if hata:
            uyarilar.append(f"{k['kutu_id']}: {hata}")
    for k in kapilar:
        hata = kapi_konum_hatasi(k["enlem"], k["boylam"])
        if hata:
            uyarilar.append(f"{k['kapi_id']}: {hata}")
    return uyarilar
