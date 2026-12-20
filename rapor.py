# Rapor (Aşama 8): GET /rapor. Çevresel/ekonomik hesabı diğer mühendisler yapacak; API rakamları sağlar.
#
# Ölçüm sayısı: dönemdeki ölçümler (toplam, gerçek, sanal, kutu başına).
# Toplama: art arda iki ölçüm arasında en az TOPLAMA_DUSUSU puan düşüş.
# Taşma (hedef ≤ TASMA_HEDEFI):
#   - kutu-gün oranı (ana rakam): ölçümü olan (kutu, gün) çiftlerinin yüzde kaçında en az bir ölçüm ≥ TASMA
#   - taşma süresi oranı: kutuların gözlenen sürenin yüzde kaçında taşmış olduğu
#     (art arda iki ölçüm arası, ilk ölçüm ≥ TASMA ise taşma sayılır; MAKS_OLCUM_ARALIGI'ndan uzun boşluklar sayılmaz)
# Turlar: veritabanında tur kaydı yok; dönemdeki planlı tur saatlerinden (ayar tablosu) yeniden kurulur.
#   Eşik ve tur saatleri GÜNCEL ayarlardan alınır (ayar geçmişi tutulmuyor); raporda bu not yazar.
#   - Her tur için kutunun durumu: tur anına kadar (dahil) son ölçüm. O ölçüm tam tur anında yazılmış bir
#     toplama düşüşüyse (simülatör turda önce dolu, sonra boşaltılmış ölçüm gönderir) ondan önceki ölçüm alınır.
#   - Toplanmalı kutu yoksa "boş tur". Ortalama verimlilik sadece dolu turlardan hesaplanır, boş tur sayısı ayrıca verilir.
#   - A (bütün kutular, "veri yok" dahil) ve B (sadece toplanmalı) /rota ile aynı yöntemle (rota.en_iyi_tur),
#     daha kısa arama süresiyle (RAPOR_ARAMA_SURESI_SN). Aynı kutu kümesi bir kez hesaplanır.
#   - Kutuların ve yolların BUGÜNKÜ hâli kullanılır (geçmiş konumlar saklanmıyor).
# Çalışma süresi (hedef ≥ CALISMA_HEDEFI): API çalışma kaydı (calisma.py) ve gerçek kutuların veri sürekliliği
#   (OLCUM_ARALIGI_SN'lik dilimlerin yüzde kaçında en az bir ölçüm var; ilk ölçümden itibaren).

import bisect
import math
from collections import defaultdict
from datetime import datetime, time, timedelta

from analiz import MAKS_OLCUM_ARALIGI
from ayarlar import (
    CALISMA_HEDEFI,
    OLCUM_ARALIGI_SN,
    RAPOR_ARAMA_SURESI_SN,
    ROTA_VERIMLILIK_HEDEFI,
    TASMA,
    TASMA_HEDEFI,
    TOPLAMA_DUSUSU,
)
from calisma import calisma_orani
from db import (
    ayarlari_getir,
    ilk_olcum_zamani,
    kapilari_getir,
    kutulari_son_olcumle_getir,
    olcumleri_getir,
    toplama_bildirimlerini_getir,
)
from durum import TOPLANMALI, durum_hesapla
import toplama
from rota import en_iyi_tur, ozet, tur_toplami, yuvarla, yuzde
from yol_agi import matris
from zaman import simdi


def _iso(an):
    return an.isoformat(timespec="seconds")


def _oran(pay, payda):
    return round(pay / payda * 100, 2) if payda else None


def tur_zamanlari(baslangic, bitis, tur_saatleri):
    # (baslangic, bitis] aralığındaki planlı tur anları
    zamanlar, gun = [], baslangic.date()
    while gun <= bitis.date():
        for saat in tur_saatleri:
            an = datetime.combine(gun, time(saat))
            if baslangic < an <= bitis:
                zamanlar.append(an)
        gun += timedelta(days=1)
    return zamanlar


def tur_oncesi_doluluk(seri, zamanlar, tur_ani):
    # seri: [(zaman, doluluk)] zaman ve id sırasıyla; zamanlar: seri'nin zaman listesi; tur_ani: ISO metin.
    # Tur anına kadar (dahil) son ölçüm. Tam tur anında yazılmış bir toplama düşüşüyse (turun kendi boşaltması)
    # bir önceki ölçüm alınır. Ölçüm yoksa None.
    i = bisect.bisect_right(zamanlar, tur_ani) - 1
    if i < 0:
        return None
    if i >= 1 and seri[i][0] == tur_ani and seri[i - 1][1] - seri[i][1] >= TOPLAMA_DUSUSU:
        i -= 1
    return seri[i][1]


def _kutu_istatistigi(seri):
    gunler = defaultdict(bool)
    for z, d in seri:
        gunler[z[:10]] |= d >= TASMA
    gozlenen = tasma_suresi = 0.0
    for (z0, d0), (z1, _) in zip(seri, seri[1:]):
        sure = (datetime.fromisoformat(z1) - datetime.fromisoformat(z0)).total_seconds()
        if 0 < sure <= MAKS_OLCUM_ARALIGI.total_seconds():
            gozlenen += sure
            if d0 >= TASMA:
                tasma_suresi += sure
    return {"olcum_sayisi": len(seri), "kutu_gun": len(gunler),
            "tasan_kutu_gun": sum(gunler.values()), "gozlenen_sn": gozlenen, "tasma_sn": tasma_suresi}


def _veri_surekliligi(kutu_id, seri, baslangic, bitis):
    ilk = ilk_olcum_zamani(kutu_id)
    if ilk is None:
        return {"kutu_id": kutu_id, "ilk_olcum": None, "sure_yuzde": None, "not": "Henüz ölçüm yok"}
    pencere = max(baslangic, datetime.fromisoformat(ilk))
    dilim_sayisi = math.ceil((bitis - pencere).total_seconds() / OLCUM_ARALIGI_SN)
    if dilim_sayisi <= 0:
        return {"kutu_id": kutu_id, "ilk_olcum": ilk, "sure_yuzde": None, "not": "Süre çok kısa"}
    dolu = set()
    for z, _ in seri:
        an = datetime.fromisoformat(z)
        if an >= pencere:
            dolu.add(int((an - pencere).total_seconds() // OLCUM_ARALIGI_SN))
    dolu = {d for d in dolu if 0 <= d < dilim_sayisi}
    return {"kutu_id": kutu_id, "ilk_olcum": ilk, "beklenen_aralik_sn": OLCUM_ARALIGI_SN,
            "sure_yuzde": _oran(len(dolu), dilim_sayisi)}


def _turlar(kutular, seriler, baslangic, bitis, detay, ayar):
    kapilar = kapilari_getir()
    noktalar = ([(k["kapi_id"], k["enlem"], k["boylam"]) for k in kapilar]
                + [(k["kutu_id"], k["enlem"], k["boylam"]) for k in kutular])
    ids = [n[0] for n in noktalar]
    m = matris(noktalar)
    kapilar_idx = list(range(len(kapilar)))
    kutu_idx = list(range(len(kapilar), len(noktalar)))
    sure, mesafe = m["sure_sn"], m["mesafe_m"]

    # Pasif kutu, pasif yapıldığı andan sonraki turlarda yoktur. A (tüm kutular) ve numara sırası
    # o turda var olan kutulara göre; aynı kutu kümesi için bir kez hesaplanır.
    pasif_zamani = {ids[i]: k["pasif_zamani"] for i, k in zip(kutu_idx, kutular)}
    karsilastirma = {}

    def tum_ve_numara(mevcut):
        if mevcut not in karsilastirma:
            a_tur, _ = en_iyi_tur(m, kapilar_idx, list(mevcut), RAPOR_ARAMA_SURESI_SN)
            numara_kapi = min(kapilar_idx, key=lambda g: tur_toplami(sure, g, list(mevcut)))
            karsilastirma[mevcut] = (ozet(m, ids, a_tur["kapi"], a_tur["sira"]),
                                     ozet(m, ids, numara_kapi, list(mevcut)))
        return karsilastirma[mevcut]

    zaman_listeleri = {k: [z for z, _ in s] for k, s in seriler.items()}
    onbellek = {}
    liste = []
    for an in tur_zamanlari(baslangic, bitis, ayar["tur_saatleri"]):
        tur_ani = _iso(an)
        mevcut = tuple(i for i in kutu_idx if pasif_zamani[ids[i]] is None or tur_ani < pasif_zamani[ids[i]])
        a, numara = tum_ve_numara(mevcut)
        toplanacak = [i for i in mevcut
                      if durum_hesapla(tur_oncesi_doluluk(seriler.get(ids[i], []), zaman_listeleri.get(ids[i], []),
                                                          tur_ani), ayar["esik"]) == TOPLANMALI]
        kayit = {"zaman": tur_ani, "bos_tur": not toplanacak, "toplanmali_kutular": [ids[i] for i in toplanacak],
                 "tum_kutular": {"toplam_sure_sn": a["toplam_sure_sn"], "toplam_mesafe_m": a["toplam_mesafe_m"]},
                 "_numara": numara}
        if toplanacak:
            anahtar = tuple(toplanacak)
            if anahtar not in onbellek:
                b_tur, _ = en_iyi_tur(m, kapilar_idx, toplanacak, RAPOR_ARAMA_SURESI_SN)
                onbellek[anahtar] = ozet(m, ids, b_tur["kapi"], b_tur["sira"])
            b = onbellek[anahtar]
            kayit["sadece_toplanmali"] = {k: b[k] for k in ("kapi_id", "toplam_sure_sn", "toplam_mesafe_m", "sira")}
            kayit["sure_verimliligi_yuzde"] = yuzde(a["toplam_sure_sn"], b["toplam_sure_sn"])
            kayit["mesafe_verimliligi_yuzde"] = yuzde(a["toplam_mesafe_m"], b["toplam_mesafe_m"])
        else:
            kayit["sadece_toplanmali"] = None
            kayit["sure_verimliligi_yuzde"] = kayit["mesafe_verimliligi_yuzde"] = None
        liste.append(kayit)

    numara_toplam = {"sure_sn": sum(t["_numara"]["toplam_sure_sn"] for t in liste),
                     "mesafe_m": sum(t["_numara"]["toplam_mesafe_m"] for t in liste)}
    for t in liste:
        del t["_numara"]
    # Çıktıdaki örnek rotalar: bugünkü (aktif) kutularla.
    a, numara = tum_ve_numara(tuple(i for i in kutu_idx if pasif_zamani[ids[i]] is None))
    dolu = [t for t in liste if not t["bos_tur"]]
    ort_sure = (round(sum(t["sure_verimliligi_yuzde"] for t in dolu) / len(dolu), 1) if dolu else None)
    ort_mesafe = (round(sum(t["mesafe_verimliligi_yuzde"] for t in dolu) / len(dolu), 1) if dolu else None)
    uyarilar = [m["uyari"]] if m["uyari"] else []
    sonuc = {
        "tur_saatleri": ayar["tur_saatleri"],
        "esik": ayar["esik"],
        "yontem": m["yontem"],
        "uyarilar": uyarilar,
        "planli_tur_sayisi": len(liste),
        "dolu_tur_sayisi": len(dolu),
        "bos_tur_sayisi": len(liste) - len(dolu),
        "ortalama_toplanan_kutu": round(sum(len(t["toplanmali_kutular"]) for t in dolu) / len(dolu), 1) if dolu else None,
        "ortalama_sure_verimliligi_yuzde": ort_sure,
        "ortalama_mesafe_verimliligi_yuzde": ort_mesafe,
        "hedef_yuzde": ROTA_VERIMLILIK_HEDEFI,
        "hedefe_ulasildi": None if ort_sure is None else ort_sure >= ROTA_VERIMLILIK_HEDEFI,
        "toplam": {
            "optimize": {"sure_sn": yuvarla(sum(t["sadece_toplanmali"]["toplam_sure_sn"] for t in dolu)),
                         "mesafe_m": yuvarla(sum(t["sadece_toplanmali"]["toplam_mesafe_m"] for t in dolu))},
            "tum_kutular": {"sure_sn": yuvarla(sum(t["tum_kutular"]["toplam_sure_sn"] for t in liste)),
                            "mesafe_m": yuvarla(sum(t["tum_kutular"]["toplam_mesafe_m"] for t in liste))},
            "numara_sirasi": {"sure_sn": yuvarla(numara_toplam["sure_sn"]),
                              "mesafe_m": yuvarla(numara_toplam["mesafe_m"])},
        },
        "tum_kutular_rotasi": a,
        "numara_sirasi_rotasi": numara,
        "not": ("Turlar planlı tur saatlerinden yeniden kurulur; kutuların ve yolların bugünkü hâli kullanılır. "
                "Pasif kutular sadece pasif yapılmadan önceki turlarda sayılır. "
                "Ortalama verimlilik sadece dolu turlardan; boş turlarda araç tura çıkmaz. "
                "Toplamlar: optimize = dolu turların rotaları, tüm kutular ve numara sırası = her planlı tur."),
    }
    if detay:
        sonuc["liste"] = liste
    return sonuc


def _pasife_kadar(bitis, kutu):
    # Pasif kutunun veri sürekliliği pasif yapıldığı ana kadar hesaplanır.
    if kutu["pasif_zamani"] is None:
        return bitis
    return min(bitis, datetime.fromisoformat(kutu["pasif_zamani"]))


def rapor_hesapla(gun, detay=False):
    bitis = simdi().replace(microsecond=0)
    baslangic = bitis - timedelta(days=gun)
    bas = _iso(baslangic)
    kutular = kutulari_son_olcumle_getir(pasif_dahil=True)  # pasifler: verisi ve eski turları kalır
    ayar = ayarlari_getir()

    # Tur öncesi durum için dönemden bir gün öncesinin ölçümleri de alınır; sayımlar sadece dönem içinden.
    seriler = defaultdict(list)
    for o in olcumleri_getir(_iso(baslangic - timedelta(days=1)), _iso(bitis)):
        seriler[o["kutu_id"]].append((o["zaman"], o["doluluk"]))
    donem = {k: [(z, d) for z, d in s if z >= bas] for k, s in seriler.items()}

    # Toplamalar: sensör düşüşleri + "toplandı" butonları, birleşik (toplama.py). Dönem içindekiler sayılır.
    pencere = ayar["toplama_eslesme_dk"]
    butonlar = defaultdict(list)
    for b in toplama_bildirimlerini_getir(_iso(baslangic - timedelta(minutes=pencere)), _iso(bitis)):
        butonlar[b["kutu_id"]].append(b)
    kutu_toplamalari = toplama.kutu_toplamalari(seriler, butonlar, pencere, bas)

    kutu_basina, toplam = [], defaultdict(float)
    for k in kutular:
        ist = _kutu_istatistigi(donem.get(k["kutu_id"], []))
        tur = "gercek" if k["gercek"] else "sanal"
        kt = toplama.ozet(kutu_toplamalari.get(k["kutu_id"], []))
        ist["toplama_sayisi"] = kt["toplam"]
        toplam["olcum_" + tur] += ist["olcum_sayisi"]
        toplam["toplama_" + tur] += kt["toplam"]
        for d in toplama.DURUMLAR:
            toplam["toplama_" + d] += kt[d]
        for alan in ("kutu_gun", "tasan_kutu_gun", "gozlenen_sn", "tasma_sn"):
            toplam[alan] += ist[alan]
        kutu_basina.append({
            "kutu_id": k["kutu_id"], "gercek": k["gercek"], "aktif": k["aktif"],
            "olcum_sayisi": ist["olcum_sayisi"], "toplama_sayisi": ist["toplama_sayisi"],
            "tasan_kutu_gun": ist["tasan_kutu_gun"], "kutu_gun": ist["kutu_gun"],
            "tasma_suresi_orani_yuzde": _oran(ist["tasma_sn"], ist["gozlenen_sn"]),
        })

    kutu_gun_orani = _oran(toplam["tasan_kutu_gun"], toplam["kutu_gun"])
    api = calisma_orani(baslangic, bitis)
    return {
        "donem": {"gun": gun, "baslangic": bas, "bitis": _iso(bitis)},
        "not": "Sanal kutuların (gercek = 0) verileri simülasyondur.",
        "ayarlar": {"esik": ayar["esik"], "tur_saatleri": ayar["tur_saatleri"],
                    "not": "Güncel ayarlarla hesaplandı: eski turlar da bugünkü eşik ve tur saatlerine göre kurulur."},
        "olcumler": {"toplam": int(toplam["olcum_gercek"] + toplam["olcum_sanal"]),
                     "gercek": int(toplam["olcum_gercek"]), "sanal": int(toplam["olcum_sanal"])},
        "toplamalar": {"toplam": int(toplam["toplama_gercek"] + toplam["toplama_sanal"]),
                       "gercek": int(toplam["toplama_gercek"]), "sanal": int(toplam["toplama_sanal"]),
                       **{d: int(toplam["toplama_" + d]) for d in toplama.DURUMLAR},
                       "eslesme_dk": pencere,
                       "tanim": (f"Sensör düşüşü (art arda iki ölçüm arasında en az {TOPLAMA_DUSUSU} puan) ve "
                                 f"'toplandı' butonu, {pencere} dk içindeyse tek toplama. dogrulandi: ikisi de, "
                                 "sensor: sadece düşüş, dogrulanmadi: sadece buton.")},
        "tasma": {
            "kutu_gun_orani_yuzde": kutu_gun_orani,
            "tasan_kutu_gun": int(toplam["tasan_kutu_gun"]), "kutu_gun": int(toplam["kutu_gun"]),
            "tasma_suresi_orani_yuzde": _oran(toplam["tasma_sn"], toplam["gozlenen_sn"]),
            "hedef_yuzde": TASMA_HEDEFI,
            "hedefe_ulasildi": None if kutu_gun_orani is None else kutu_gun_orani <= TASMA_HEDEFI,
            "tanim": (f"Kutu-gün: ölçümü olan (kutu, gün) çiftlerinin yüzde kaçında en az bir ölçüm ≥ %{TASMA}. "
                      "Süre: kutuların gözlenen sürenin yüzde kaçında taşmış olduğu."),
        },
        "kutular": kutu_basina,
        "turlar": _turlar(kutular, seriler, baslangic, bitis, detay, ayar),
        "calisma_suresi": {
            "hedef_yuzde": CALISMA_HEDEFI,
            "api": api,
            "api_hedefe_ulasildi": None if api is None else api["sure_yuzde"] >= CALISMA_HEDEFI,
            "veri_surekliligi": [_veri_surekliligi(k["kutu_id"], donem.get(k["kutu_id"], []), baslangic,
                                                   _pasife_kadar(bitis, k))
                                 for k in kutular if k["gercek"]],
            "not": ("API: açık kaldığı sürenin oranı (ilk çalışma kaydından itibaren). "
                    "Veri sürekliliği: gerçek kutularda beklenen ölçüm aralıklarının yüzde kaçında ölçüm geldi "
                    "(sensör + ağ + API birlikte; ilk ölçümden itibaren)."),
        },
    }
