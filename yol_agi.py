# Kampüs yol ağı: kampus_yollari.geojson'dan networkx grafı ve noktalar arası süre/mesafe/çizgi.
#
# Ağın kurulması:
#   - Her yol köşelerinden bölünür; ardışık iki köşe arası bir kenardır.
#     Kenarın uzunluğu metre, süresi uzunluk / ARAC_HIZI_KMSA (saniye). Bütün yollar çift yönlü.
#   - Bir yolun ucu başka bir yola UC_BAGLAMA_ESIGI_M'den yakınsa, o yol en yakın noktasından bölünür
#     ve uç oraya bağlanır (geojson.io'da çizilen uçlar diğer yolun tam üstüne oturmayabiliyor).
#   - Ortak köşesi olmadan, uçlarından uzakta kesişen yollar BAĞLANMAZ (köprü/alt geçit olabilir), uyarı verilir.
#   - Yol dosyası değişince ağ yeniden kurulur (konum.yol_verisi yeni nesne döner).
# Noktalar (kutu, kapı) en yakın yol üzerindeki noktaya bağlanır. Araç o noktada durur; nokta ile yol
# arası (yola_uzaklik_m) araç süresine eklenmez, ayrıca gösterilir.
# Yedek: yol dosyası okunamazsa bütün matris, iki nokta arasında yol yoksa sadece o ayak kuş uçuşu (Haversine).
# Sınırlamalar: kavşakta yavaşlama ve geri dönüş manevrası hesaba katılmaz; hız her yolda aynı.
# Koordinat sırası: çizgiler [enlem, boylam] listesi olarak döner (GeoJSON'daki [boylam, enlem]'in tersi).

import bisect
import math
from collections import defaultdict

import networkx as nx
from shapely.geometry import Point

from ayarlar import ARAC_HIZI_KMSA, UC_BAGLAMA_ESIGI_M
from konum import DUNYA_YARICAPI_M, KonumVerisiHatasi, dereceye, metreye, yol_verisi

HIZ_MS = ARAC_HIZI_KMSA / 3.6
COK_YAKIN_M = 0.01  # bu kadar yakın iki nokta aynı nokta sayılır

_onbellek = (None, None)  # (yol verisi nesnesi, ondan kurulan ağ)


def haversine_m(enlem1, boylam1, enlem2, boylam2):
    f1, f2 = math.radians(enlem1), math.radians(enlem2)
    h = (math.sin((f2 - f1) / 2) ** 2
         + math.cos(f1) * math.cos(f2) * math.sin(math.radians(boylam2 - boylam1) / 2) ** 2)
    return 2 * DUNYA_YARICAPI_M * math.asin(math.sqrt(h))


def _anahtar(x, y):
    # Düğüm kimliği: metre koordinatı, 1 cm'ye yuvarlanmış.
    return (round(x, 2), round(y, 2))


def _kenar_ekle(G, u, v, uzunluk, yol_no):
    if u == v:
        return
    if G.has_edge(u, v) and G[u][v]["uzunluk"] <= uzunluk:
        return
    G.add_edge(u, v, uzunluk=uzunluk, sure=uzunluk / HIZ_MS, yol_no=yol_no)


def _noktalar(geometri):
    # Kesişim sonucundaki noktalar (çakışan çizgi parçaları yok sayılır).
    if geometri.is_empty:
        return []
    if geometri.geom_type == "Point":
        return [geometri]
    if hasattr(geometri, "geoms"):
        return [n for g in geometri.geoms for n in _noktalar(g)]
    return []


def _kur(veri):
    yollar = [dict(y) for y in veri["yollar"]]
    enlem0 = veri["enlem0"]

    # 1) Her yolun köşeleri, yol boyunca mesafeleriyle: [(mesafe, (x, y)), ...]
    for y in yollar:
        koord = list(y["cizgi_m"].coords)
        dizi, d = [(0.0, koord[0])], 0.0
        for a, b in zip(koord, koord[1:]):
            d += math.dist(a, b)
            dizi.append((d, b))
        y["dizi"] = dizi

    # 2) Uç bağlama: uç başka bir yola yakınsa o yol o noktadan bölünür.
    baglantilar = []
    for y in yollar:
        for uc in {y["dizi"][0][1], y["dizi"][-1][1]}:
            for z in yollar:
                if z is y:
                    continue
                m = z["cizgi_m"].distance(Point(uc))
                if m > UC_BAGLAMA_ESIGI_M:
                    continue
                d = z["cizgi_m"].project(Point(uc))
                if m <= COK_YAKIN_M:
                    z["dizi"].append((d, uc))  # uç zaten yolun üstünde: aynı düğüm olsun
                else:
                    yer = z["cizgi_m"].interpolate(d)
                    z["dizi"].append((d, (yer.x, yer.y)))
                    baglantilar.append((uc, (yer.x, yer.y), m, y["yol_no"]))

    # 3) Graf
    G = nx.Graph()
    for y in yollar:
        y["dizi"].sort(key=lambda t: t[0])
        y["dugumler"] = []
        for d, (x, yy) in y["dizi"]:
            k = _anahtar(x, yy)
            if k not in G:
                G.add_node(k, x=x, y=yy)
            if y["dugumler"]:
                d0, k0 = y["dugumler"][-1]
                _kenar_ekle(G, k0, k, d - d0, y["yol_no"])
            y["dugumler"].append((d, k))
    for uc, yer, m, yol_no in baglantilar:
        _kenar_ekle(G, _anahtar(*uc), _anahtar(*yer), m, yol_no)

    # 4) Ortadan (ortak köşe olmadan, uçlardan uzakta) kesişen yollar: bağlanmaz, uyarılır.
    uyarilar = []
    for i, y in enumerate(yollar):
        for z in yollar[i + 1:]:
            for n in _noktalar(y["cizgi_m"].intersection(z["cizgi_m"])):
                uclar = [y["dizi"][0][1], y["dizi"][-1][1], z["dizi"][0][1], z["dizi"][-1][1]]
                if min(math.dist(u, (n.x, n.y)) for u in uclar) <= UC_BAGLAMA_ESIGI_M:
                    continue
                if (min(math.dist(c, (n.x, n.y)) for _, c in y["dizi"]) <= COK_YAKIN_M
                        and min(math.dist(c, (n.x, n.y)) for _, c in z["dizi"]) <= COK_YAKIN_M):
                    continue  # ortak köşe: kavşak
                enlem, boylam = dereceye(n.x, n.y, enlem0)
                uyarilar.append(f"{y['ad']} ve {z['ad']} ortak köşe olmadan kesişiyor "
                                f"({enlem:.6f}, {boylam:.6f}); bağlı sayılmadı")

    return {"G": G, "yollar": yollar, "enlem0": enlem0, "uyarilar": uyarilar}


def ag():
    # Güncel ağ (yol dosyası değişmediyse önceden kurulan). Dosya okunamazsa KonumVerisiHatasi.
    global _onbellek
    veri = yol_verisi()
    if _onbellek[0] is not veri:
        _onbellek = (veri, _kur(veri))
    return _onbellek[1]


def _bagla(a, G, noktalar):
    # Noktaları en yakın yol üzerindeki noktaya bağlar (G bir kopya olmalı, değiştirilir).
    # noktalar: [(id, enlem, boylam)] -> {id: {"dugum", "yol_no", "yol_adi", "yola_uzaklik_m"}}
    sonuc = {}
    bolmeler = defaultdict(list)  # (yol sırası, kenar sırası) -> [(mesafe, düğüm)]
    for nid, enlem, boylam in noktalar:
        p = metreye(Point(boylam, enlem), a["enlem0"])
        i, y = min(enumerate(a["yollar"]), key=lambda t: t[1]["cizgi_m"].distance(p))
        d = y["cizgi_m"].project(p)
        mesafeler = [m for m, _ in y["dugumler"]]
        s = min(max(bisect.bisect_right(mesafeler, d) - 1, 0), len(mesafeler) - 2)
        bilgi = {"yol_no": y["yol_no"], "yol_adi": y["ad"],
                 "yola_uzaklik_m": y["cizgi_m"].distance(p)}
        if abs(d - mesafeler[s]) <= COK_YAKIN_M:
            bilgi["dugum"] = y["dugumler"][s][1]
        elif abs(mesafeler[s + 1] - d) <= COK_YAKIN_M:
            bilgi["dugum"] = y["dugumler"][s + 1][1]
        else:
            yer = y["cizgi_m"].interpolate(d)
            dugum = ("nokta", nid)
            G.add_node(dugum, x=yer.x, y=yer.y)
            bolmeler[(i, s)].append((d, dugum))
            bilgi["dugum"] = dugum
        sonuc[nid] = bilgi
    for (i, s), araya in bolmeler.items():
        y = a["yollar"][i]
        (d0, u), (d1, v) = y["dugumler"][s], y["dugumler"][s + 1]
        if G.has_edge(u, v):
            G.remove_edge(u, v)
        zincir = [(d0, u)] + sorted(araya, key=lambda t: t[0]) + [(d1, v)]
        for (da, ka), (db, kb) in zip(zincir, zincir[1:]):
            G.add_edge(ka, kb, uzunluk=db - da, sure=(db - da) / HIZ_MS, yol_no=y["yol_no"])
    return sonuc


def _kus_ucusu(n1, n2):
    m = haversine_m(n1[1], n1[2], n2[1], n2[2])
    return m / HIZ_MS, m, [[n1[1], n1[2]], [n2[1], n2[2]]]


def matris(noktalar):
    # noktalar: [(id, enlem, boylam)]. Her çift için en kısa süreli yol.
    # Dönüş: sure_sn / mesafe_m / cizgi ([enlem, boylam] listesi) / kus_ucusu matrisleri (noktalar sırasıyla).
    n = len(noktalar)
    sure = [[0.0] * n for _ in range(n)]
    mesafe = [[0.0] * n for _ in range(n)]
    cizgi = [[[] for _ in range(n)] for _ in range(n)]
    kus = [[False] * n for _ in range(n)]
    try:
        a = ag()
    except KonumVerisiHatasi as hata:
        for i in range(n):
            for j in range(n):
                if i != j:
                    sure[i][j], mesafe[i][j], cizgi[i][j] = _kus_ucusu(noktalar[i], noktalar[j])
                    kus[i][j] = True
        return {"yontem": "kus_ucusu", "uyari": f"Yol ağı kullanılamadı, kuş uçuşu kullanıldı: {hata}",
                "noktalar": [{"id": nid, "yol_no": None, "yol_adi": None, "yola_uzaklik_m": None}
                             for nid, _, _ in noktalar],
                "sure_sn": sure, "mesafe_m": mesafe, "cizgi": cizgi, "kus_ucusu": kus}

    G = a["G"].copy()
    bag = _bagla(a, G, noktalar)
    for i, (nid, _, _) in enumerate(noktalar):
        sureler, yollar = nx.single_source_dijkstra(G, bag[nid]["dugum"], weight="sure")
        for j, (hid, _, _) in enumerate(noktalar):
            if i == j:
                continue
            hedef = bag[hid]["dugum"]
            if hedef not in sureler:
                sure[i][j], mesafe[i][j], cizgi[i][j] = _kus_ucusu(noktalar[i], noktalar[j])
                kus[i][j] = True
                continue
            yol = yollar[hedef]
            sure[i][j] = sureler[hedef]
            mesafe[i][j] = sum(G[u][v]["uzunluk"] for u, v in zip(yol, yol[1:]))
            cizgi[i][j] = [list(dereceye(G.nodes[k]["x"], G.nodes[k]["y"], a["enlem0"])) for k in yol]
    kus_var = any(any(satir) for satir in kus)
    return {"yontem": "yol_agi",
            "uyari": "Bazı noktalar arasında yol bulunamadı, o ayaklar kuş uçuşu" if kus_var else None,
            "noktalar": [{"id": nid, "yol_no": bag[nid]["yol_no"], "yol_adi": bag[nid]["yol_adi"],
                          "yola_uzaklik_m": bag[nid]["yola_uzaklik_m"]} for nid, _, _ in noktalar],
            "sure_sn": sure, "mesafe_m": mesafe, "cizgi": cizgi, "kus_ucusu": kus}


def ulasilamayan_yollar(kapilar):
    # Her kapı için o kapıdan ulaşılamayan yol numaraları. kapilar: [{kapi_id, enlem, boylam}]
    a = ag()
    G = a["G"].copy()
    bag = _bagla(a, G, [(k["kapi_id"], k["enlem"], k["boylam"]) for k in kapilar])
    sonuc = {}
    for k in kapilar:
        erisilen = nx.node_connected_component(G, bag[k["kapi_id"]]["dugum"])
        sonuc[k["kapi_id"]] = [y["yol_no"] for y in a["yollar"]
                               if not any(d in erisilen for _, d in y["dugumler"])]
    return sonuc


def ag_uyarilari(kapilar):
    # Açılışta ve yol dosyası değişince terminale yazılacak uyarılar (yollar numarasıyla).
    a = ag()
    adlar = {y["yol_no"]: y["ad"] for y in a["yollar"]}
    uyarilar = list(a["uyarilar"])
    ulasilamayan = ulasilamayan_yollar(kapilar)
    for k in kapilar:
        for yol_no in ulasilamayan[k["kapi_id"]]:
            uyarilar.append(f"{adlar[yol_no]} ulaşılamıyor (başlangıç: {k['ad']})")
    return uyarilar


def ag_ozeti(kapilar):
    # GET /yol-agi: panelin yolları çizmesi için yollar ([enlem, boylam] çizgileri) ve özet.
    a = ag()
    return {
        "yol_sayisi": len(a["yollar"]),
        "toplam_uzunluk_m": round(sum(y["cizgi_m"].length for y in a["yollar"]), 1),
        "arac_hizi_kmsa": ARAC_HIZI_KMSA,
        "bagli_parca_sayisi": nx.number_connected_components(a["G"]),
        "ulasilamayan_yollar": ulasilamayan_yollar(kapilar),
        "uyarilar": a["uyarilar"],
        "yollar": [{"yol_no": y["yol_no"], "ad": y["ad"], "uzunluk_m": round(y["cizgi_m"].length, 1),
                    "cizgi": [[e, b] for b, e in y["cizgi"].coords]} for y in a["yollar"]],
    }
