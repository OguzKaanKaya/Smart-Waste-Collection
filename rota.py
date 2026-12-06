# Toplama rotası (Aşama 7c).
#
# Rota: Araç bir kapıdan girer, "toplanmalı" kutuları toplar, aynı kapıdan çıkar.
#   - Süreler/mesafeler/çizgiler gerçek kampüs yollarından (yol_agi.matris); rota her istekte yeniden hesaplanır.
#   - Her kapı için önce en yakın komşu ile başlangıç turu, sonra OR-Tools (yönlendirilmiş yerel arama,
#     ROTA_ARAMA_SURESI_SN) ile iyileştirme. Optimizasyon SÜREYE göre. Toplam süresi kısa olan kapı seçilir.
#
# Verimlilik (o anki doluluğa göre; 14 günlük ortalama Aşama 8'de):
#   A = bütün kutular ("veri yok" dahil; bugünkü düzende araç her kutuya gider), optimize rota
#   B = sadece toplanmalı kutular, optimize rota (asıl rota)
#   verimlilik = (A - B) / A × 100   (süreye göre; mesafeye göre olanı da verilir). Hedef ≥ ROTA_VERIMLILIK_HEDEFI.
#   Üçüncü bilgi: bütün kutular numara sırasıyla (kutu1 → kutu10).

from datetime import datetime

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from ayarlar import ARAC_HIZI_KMSA, ROTA_ARAMA_SURESI_SN, ROTA_VERIMLILIK_HEDEFI
from db import kapilari_getir
from durum import TOPLANMALI, kutulari_durumla_getir
from yol_agi import matris

OLCEK = 10  # OR-Tools tam sayı ister: süre desisaniye (0,1 sn) olarak verilir


def tur_toplami(tablo, bas, sira):
    # bas -> sira[0] -> ... -> sira[-1] -> bas (tablo: süre veya mesafe matrisi)
    duraklar = [bas] + list(sira) + [bas]
    return sum(tablo[a][b] for a, b in zip(duraklar, duraklar[1:]))


def en_yakin_komsu(sure, bas, duraklar):
    # Her adımda en kısa sürede ulaşılan, henüz gidilmemiş durağa git (eşitlikte küçük sıra numarası).
    sira, kalan, simdi = [], set(duraklar), bas
    while kalan:
        simdi = min(kalan, key=lambda j: (sure[simdi][j], j))
        sira.append(simdi)
        kalan.remove(simdi)
    return sira


def ortools_iyilestir(sure, bas, baslangic, arama_suresi=ROTA_ARAMA_SURESI_SN):
    # baslangic turunu OR-Tools ile iyileştirir. Daha iyisini bulamazsa baslangic'ı döner.
    if len(baslangic) < 3:
        return list(baslangic)  # 0–2 durakta (simetrik süre) bütün turlar eşit
    dugumler = [bas] + list(baslangic)
    maliyet = [[round(sure[a][b] * OLCEK) for b in dugumler] for a in dugumler]
    yonetici = pywrapcp.RoutingIndexManager(len(dugumler), 1, 0)
    model = pywrapcp.RoutingModel(yonetici)

    def gecis(i, j):
        return maliyet[yonetici.IndexToNode(i)][yonetici.IndexToNode(j)]

    model.SetArcCostEvaluatorOfAllVehicles(model.RegisterTransitCallback(gecis))
    ayar = pywrapcp.DefaultRoutingSearchParameters()
    ayar.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    ayar.time_limit.FromMilliseconds(int(arama_suresi * 1000))
    model.CloseModelWithParameters(ayar)
    ilk = model.ReadAssignmentFromRoutes([list(range(1, len(dugumler)))], True)
    cozum = model.SolveFromAssignmentWithParameters(ilk, ayar)
    if cozum is None:
        return list(baslangic)
    sira, indeks = [], model.Start(0)
    while True:
        indeks = cozum.Value(model.NextVar(indeks))
        if model.IsEnd(indeks):
            break
        sira.append(dugumler[yonetici.IndexToNode(indeks)])
    # Yuvarlama yüzünden gerçek süre daha kötü çıkarsa başlangıç turu kalır.
    if tur_toplami(sure, bas, sira) > tur_toplami(sure, bas, baslangic):
        return list(baslangic)
    return sira


def en_iyi_tur(m, kapilar_idx, duraklar, arama_suresi=ROTA_ARAMA_SURESI_SN):
    # Her kapı için en yakın komşu + OR-Tools; toplam süresi en kısa olan kapı seçilir (eşitlikte ilk kapı).
    # Rapor (Aşama 8) da bunu kullanır.
    sure = m["sure_sn"]
    sonuclar = []
    for g in kapilar_idx:
        nn = en_yakin_komsu(sure, g, duraklar)
        sonuclar.append({"kapi": g, "en_yakin_komsu": nn, "sira": ortools_iyilestir(sure, g, nn, arama_suresi)})
    en_iyi = min(sonuclar, key=lambda s: tur_toplami(sure, s["kapi"], s["sira"]))
    return en_iyi, sonuclar


def yuvarla(x):
    return round(x, 1)


def ozet(m, ids, bas, sira):
    return {
        "kapi_id": ids[bas],
        "kutu_sayisi": len(sira),
        "toplam_sure_sn": yuvarla(tur_toplami(m["sure_sn"], bas, sira)),
        "toplam_mesafe_m": yuvarla(tur_toplami(m["mesafe_m"], bas, sira)),
        "sira": [ids[i] for i in sira],
    }


def yuzde(eski, yeni):
    return round((eski - yeni) / eski * 100, 1) if eski > 0 else None


def rota_hesapla():
    kapilar = kapilari_getir()
    kutular = kutulari_durumla_getir()
    noktalar = ([(k["kapi_id"], k["enlem"], k["boylam"]) for k in kapilar]
                + [(k["kutu_id"], k["enlem"], k["boylam"]) for k in kutular])
    ids = [n[0] for n in noktalar]
    m = matris(noktalar)
    sure, mesafe = m["sure_sn"], m["mesafe_m"]
    kapilar_idx = list(range(len(kapilar)))
    kutu_idx = list(range(len(kapilar), len(noktalar)))  # numara sırasıyla (kutu1, kutu2, ...)
    kayit = {ids[i]: k for i, k in zip(kutu_idx, kutular)}
    toplanacak = [i for i in kutu_idx if kayit[ids[i]]["durum"] == TOPLANMALI]

    # B: asıl rota (sadece toplanmalı)
    en_iyi, kapi_sonuclari = en_iyi_tur(m, kapilar_idx, toplanacak)
    bas, sira = en_iyi["kapi"], en_iyi["sira"]
    yol = [bas] + sira + [bas] if sira else []  # toplanacak kutu yoksa ayak da yok

    duraklar, ayaklar, cizgi = [], [], []
    gecen_sure = gecen_mesafe = 0.0
    for a, b in zip(yol, yol[1:]):
        gecen_sure += sure[a][b]
        gecen_mesafe += mesafe[a][b]
        ayaklar.append({"nereden": ids[a], "nereye": ids[b], "sure_sn": yuvarla(sure[a][b]),
                        "mesafe_m": yuvarla(mesafe[a][b]), "kus_ucusu": m["kus_ucusu"][a][b]})
        for nokta in m["cizgi"][a][b]:
            nokta = [round(nokta[0], 7), round(nokta[1], 7)]
            if not cizgi or cizgi[-1] != nokta:
                cizgi.append(nokta)
        if b != bas:
            k = kayit[ids[b]]
            duraklar.append({
                "sira": len(duraklar) + 1, "kutu_id": k["kutu_id"], "ad": k["ad"], "doluluk": k["doluluk"],
                "enlem": k["enlem"], "boylam": k["boylam"],
                "yola_uzaklik_m": (None if m["noktalar"][b]["yola_uzaklik_m"] is None
                                   else yuvarla(m["noktalar"][b]["yola_uzaklik_m"])),
                "varis_sure_sn": yuvarla(gecen_sure), "varis_mesafe_m": yuvarla(gecen_mesafe),
            })

    uyarilar = [m["uyari"]] if m["uyari"] else []
    if m["yontem"] == "yol_agi" and any(a["kus_ucusu"] for a in ayaklar):
        uyarilar.append("Rotadaki bazı ayaklar kuş uçuşu: " + ", ".join(
            f"{a['nereden']} → {a['nereye']}" for a in ayaklar if a["kus_ucusu"]))

    nn_sure = tur_toplami(sure, bas, en_iyi["en_yakin_komsu"])
    b_sure = tur_toplami(sure, bas, sira)

    # A: bütün kutular ("veri yok" dahil), optimize. Numara sırası: üçüncü bilgi.
    tum_en_iyi, _ = en_iyi_tur(m, kapilar_idx, kutu_idx)
    tum = ozet(m, ids, tum_en_iyi["kapi"], tum_en_iyi["sira"])
    numara_kapi = min(kapilar_idx, key=lambda g: tur_toplami(sure, g, kutu_idx))
    numara = ozet(m, ids, numara_kapi, kutu_idx)
    asil = ozet(m, ids, bas, sira)
    # Toplanacak kutu yoksa tur yok: verimlilik hesaplanmaz (rapordaki "boş tur" ile aynı mantık).
    sure_verim = yuzde(tum["toplam_sure_sn"], asil["toplam_sure_sn"]) if toplanacak else None
    mesafe_verim = yuzde(tum["toplam_mesafe_m"], asil["toplam_mesafe_m"]) if toplanacak else None

    kapi = kapilar[bas]
    return {
        "hesaplama_zamani": datetime.now().isoformat(timespec="seconds"),
        "yontem": m["yontem"],
        "uyarilar": uyarilar,
        "mesaj": None if toplanacak else "Toplanacak kutu yok, tur gerekmiyor",
        "arac_hizi_kmsa": ARAC_HIZI_KMSA,
        "kapi": {"kapi_id": kapi["kapi_id"], "ad": kapi["ad"], "enlem": kapi["enlem"], "boylam": kapi["boylam"]},
        "kutu_sayisi": len(sira),
        "toplam_sure_sn": asil["toplam_sure_sn"],
        "toplam_mesafe_m": asil["toplam_mesafe_m"],
        "duraklar": duraklar,
        "ayaklar": ayaklar,
        "cizgi": cizgi,
        "karsilastirma": {
            "kapilar": [{"kapi_id": ids[s["kapi"]],
                         "toplam_sure_sn": yuvarla(tur_toplami(sure, s["kapi"], s["sira"])),
                         "toplam_mesafe_m": yuvarla(tur_toplami(mesafe, s["kapi"], s["sira"])),
                         "secildi": s is en_iyi} for s in kapi_sonuclari],
            "en_yakin_komsu": {**ozet(m, ids, bas, en_iyi["en_yakin_komsu"])},
            "ortools_iyilestirme_yuzde": yuzde(nn_sure, b_sure) if toplanacak else None,
        },
        "verimlilik": {
            "hedef_yuzde": ROTA_VERIMLILIK_HEDEFI,
            "tum_kutular": tum,
            "sadece_toplanmali": asil,
            "numara_sirasi": numara,
            "sure_verimliligi_yuzde": sure_verim,
            "mesafe_verimliligi_yuzde": mesafe_verim,
            "hedefe_ulasildi": None if sure_verim is None else sure_verim >= ROTA_VERIMLILIK_HEDEFI,
            "not": ("O anki doluluğa göre hesaplanır. Tüm kutular rotasına 'veri yok' kutular da dahildir. "
                    "Toplanacak kutu yoksa verimlilik null (tur gerekmiyor)."),
        },
    }
