# Toplamalar (9c-4): sensör düşüşleri ile "toplandı" butonu basışlarının eşleştirilmesi.
# Eşleştirme veritabanına yazılmaz, her sorguda yeniden yapılır (sonradan gelen ölçüm durumu değiştirebilir).
#
# Sensör düşüşü: aynı kutuda art arda iki ölçüm arasında en az TOPLAMA_DUSUSU puan düşüş.
# Buton, aynı kutudaki bir düşüşe pencere (ayarlardaki toplama_eslesme_dk) içinde yakınsa o düşüşe bağlanır.
# Yakınlık: buton düşüşün iki ölçümü arasındaysa 0, değilse en yakın ölçüme olan süre. Birden çok düşüşe
# yakınsa en yakınına bağlanır.
# Durumlar: dogrulandi (düşüş + buton), sensor (sadece düşüş), dogrulanmadi (sadece buton).
# Düşüşe bağlanmayan butonlar gruplanır: ilk butondan sonra pencere içindeki basışlar aynı toplamadır
# (ör. iki toplayıcının aynı kutuya basması). Böylece hiçbir toplama iki kez sayılmaz.

from collections import defaultdict
from datetime import datetime, timedelta

from ayarlar import TOPLAMA_DUSUSU
from db import ayarlari_getir, olcumleri_getir, toplama_bildirimlerini_getir

DOGRULANDI = "dogrulandi"
SENSOR = "sensor"
DOGRULANMADI = "dogrulanmadi"
DURUMLAR = (DOGRULANDI, SENSOR, DOGRULANMADI)

# Pencere başındaki düşüşü yakalamak için ölçümler biraz daha geriden alınır.
ONCEKI_OLCUM_PAYI = timedelta(hours=1)


def _an(zaman):
    return datetime.fromisoformat(zaman)


def sensor_dususleri(seri):
    # seri: zamana göre sıralı (zaman, doluluk) listesi.
    return [{"once": {"doluluk": d0, "zaman": z0}, "sonra": {"doluluk": d1, "zaman": z1}}
            for (z0, d0), (z1, d1) in zip(seri, seri[1:]) if d0 - d1 >= TOPLAMA_DUSUSU]


def _uzaklik_sn(buton_zamani, dusus):
    b, once, sonra = _an(buton_zamani), _an(dusus["once"]["zaman"]), _an(dusus["sonra"]["zaman"])
    if once <= b <= sonra:
        return 0.0
    return min(abs((b - once).total_seconds()), abs((b - sonra).total_seconds()))


def eslestir(seri, butonlar, pencere_dk):
    # Tek kutu: ölçüm serisi ve butonlar (zamana göre sıralı) → toplamalar (zamana göre).
    pencere = pencere_dk * 60
    dususler = sensor_dususleri(seri)
    bagli = defaultdict(list)
    serbest = []
    for b in butonlar:
        en_yakin = min(range(len(dususler)), key=lambda i: _uzaklik_sn(b["zaman"], dususler[i]), default=None)
        if en_yakin is not None and _uzaklik_sn(b["zaman"], dususler[en_yakin]) <= pencere:
            bagli[en_yakin].append(b)
        else:
            serbest.append(b)

    toplamalar = [{"zaman": d["sonra"]["zaman"], "durum": DOGRULANDI if bagli[i] else SENSOR,
                   "sensor": d, "butonlar": bagli[i]} for i, d in enumerate(dususler)]
    grup = None
    for b in serbest:
        if grup and (_an(b["zaman"]) - _an(grup["zaman"])).total_seconds() <= pencere:
            grup["butonlar"].append(b)
        else:
            grup = {"zaman": b["zaman"], "durum": DOGRULANMADI, "sensor": None, "butonlar": [b]}
            toplamalar.append(grup)
    toplamalar.sort(key=lambda t: t["zaman"])
    return toplamalar


def _buton_cikti(b):
    return {"bildirim_id": b["bildirim_id"], "zaman": b["zaman"], "kullanici_adi": b["kullanici_adi"]}


def kutu_toplamalari(seriler, butonlar, pencere_dk, baslangic=None):
    # seriler: kutu_id -> [(zaman, doluluk)], butonlar: kutu_id -> [bildirim]. Zamanı baslangic'tan önce
    # olanlar atılır. Sonuç: kutu_id -> toplamalar.
    sonuc = {}
    for kutu_id in set(seriler) | set(butonlar):
        liste = eslestir(seriler.get(kutu_id, []), butonlar.get(kutu_id, []), pencere_dk)
        sonuc[kutu_id] = [{"kutu_id": kutu_id, **t, "butonlar": [_buton_cikti(b) for b in t["butonlar"]]}
                          for t in liste if baslangic is None or t["zaman"] >= baslangic]
    return sonuc


def toplamalari_getir(baslangic, bitis, kutu_id=None, pencere_dk=None):
    # baslangic–bitis (datetime) arasındaki toplamalar, kutu_id -> liste.
    if pencere_dk is None:
        pencere_dk = ayarlari_getir()["toplama_eslesme_dk"]
    pay = timedelta(minutes=pencere_dk)
    iso = lambda an: an.isoformat(timespec="seconds")
    seriler = defaultdict(list)
    for o in olcumleri_getir(iso(baslangic - pay - ONCEKI_OLCUM_PAYI), iso(bitis), kutu_id):
        seriler[o["kutu_id"]].append((o["zaman"], o["doluluk"]))
    butonlar = defaultdict(list)
    for b in toplama_bildirimlerini_getir(iso(baslangic - pay), iso(bitis), kutu_id):
        butonlar[b["kutu_id"]].append(b)
    return kutu_toplamalari(seriler, butonlar, pencere_dk, iso(baslangic))


def ozet(toplamalar):
    sayim = {d: 0 for d in DURUMLAR}
    for t in toplamalar:
        sayim[t["durum"]] += 1
    return {"toplam": len(toplamalar), **sayim}
