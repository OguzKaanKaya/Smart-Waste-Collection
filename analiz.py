# Atık oluşum örüntülerinin analizi: saatlik/günlük ortalama doluluk ve dolum hızı.
# Aşama 8'deki rapor da bu dosyadaki hesapları kullanacak.
#
# Ortalama doluluk: Önce her kutunun kendi ortalaması, sonra kutular arasında ortalama alınır.
#   Böylece sık ölçüm gönderen kutu (ör. kutu1, dakikada bir) sonucu ezmez.
# Dolum hızı (puan/saat): Art arda iki ölçüm arasındaki artış / geçen süre. Kutu bazında
#   toplam artış / toplam süre olarak hesaplanır (ölçüm sıklığından etkilenmez), sonra kutular arasında
#   ortalama alınır. Bir ölçüm çifti, ilk ölçümün zamanındaki saat/güne yazılır.
#   Hesaba katılmayan çiftler:
#     - toplama: doluluk en az TOPLAMA_DUSUSU puan düşmüşse
#     - taşma: ilk ölçüm TASMA ise (kutu 100'de beklerken artış ölçülemez; hız bu dönemlerde biraz düşük çıkar)
#     - veri kesintisi: iki ölçüm arası MAKS_OLCUM_ARALIGI'ndan uzunsa (artış hangi saate ait belli değil)
#     - süresi sıfır olan çiftler (aynı saniyede iki ölçüm)

from collections import defaultdict
from datetime import datetime, timedelta

from ayarlar import TASMA, TOPLAMA_DUSUSU
from db import kutulari_son_olcumle_getir, olcumleri_getir
from zaman import simdi

GUN_ADLARI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
MAKS_OLCUM_ARALIGI = timedelta(hours=2)

# (dönem, tür) -> ölçüm zamanından grup anahtarı ve çıktıdaki alanlar
GRUPLAMALAR = {
    ("saatlik", "seri"): (lambda t: t.strftime("%Y-%m-%dT%H:00"), lambda k: {"saat": k}),
    ("saatlik", "profil"): (lambda t: t.hour, lambda k: {"saat": k}),
    ("gunluk", "seri"): (lambda t: t.date().isoformat(), lambda k: {"tarih": k}),
    ("gunluk", "profil"): (lambda t: t.weekday(), lambda k: {"gun": k, "gun_adi": GUN_ADLARI[k]}),
}


def baslangic_zamani(gun):
    return (simdi() - timedelta(days=gun)).isoformat(timespec="seconds")


def kutulara_ayir(olcumler):
    # kutu_id -> [(zaman, doluluk), ...] (olcumleri_getir zaten zamana göre sıralı verir)
    seriler = defaultdict(list)
    for o in olcumler:
        seriler[o["kutu_id"]].append((datetime.fromisoformat(o["zaman"]), o["doluluk"]))
    return seriler


def dolum_parcalari(seri):
    # Geçerli art arda ölçüm çiftleri için (ilk_zaman, artış, süre_saat) üretir.
    for (t0, d0), (t1, d1) in zip(seri, seri[1:]):
        sure = t1 - t0
        if sure <= timedelta(0) or sure > MAKS_OLCUM_ARALIGI:
            continue
        if d0 - d1 >= TOPLAMA_DUSUSU or d0 >= TASMA:
            continue
        yield t0, d1 - d0, sure.total_seconds() / 3600


def ortalama(degerler):
    return round(sum(degerler) / len(degerler), 2) if degerler else None


def ortalamalar(donem, tur, gun, kutu_id=None):
    anahtar_bul, alanlar = GRUPLAMALAR[(donem, tur)]
    seriler = kutulara_ayir(olcumleri_getir(baslangic_zamani(gun), kutu_id=kutu_id))

    doluluklar = defaultdict(list)  # grup -> her kutunun o gruptaki ortalama doluluğu
    hizlar = defaultdict(list)      # grup -> her kutunun o gruptaki dolum hızı
    for seri in seriler.values():
        kutu_doluluk = defaultdict(list)
        for t, d in seri:
            kutu_doluluk[anahtar_bul(t)].append(d)
        for grup, degerler in kutu_doluluk.items():
            doluluklar[grup].append(sum(degerler) / len(degerler))

        artis = defaultdict(float)
        sure = defaultdict(float)
        for t0, a, s in dolum_parcalari(seri):
            artis[anahtar_bul(t0)] += a
            sure[anahtar_bul(t0)] += s
        for grup in sure:
            hizlar[grup].append(artis[grup] / sure[grup])

    veriler = []
    for grup in sorted(set(doluluklar) | set(hizlar)):
        veriler.append({
            **alanlar(grup),
            "ortalama_doluluk": ortalama(doluluklar.get(grup, [])),
            "ortalama_dolum_hizi": ortalama(hizlar.get(grup, [])),
            "kutu_sayisi": len(doluluklar.get(grup, [])),
        })
    return {
        "donem": donem,
        "tur": tur,
        "gun": gun,
        "kutu_id": kutu_id,
        "dolum_hizi_birimi": "puan/saat",
        "veriler": veriler,
    }


def dolum_hizi_ozeti(gun):
    # Kutular ortalama dolum hızına göre (en hızlı önce) sıralanır; verisi olmayanlar sonda.
    seriler = kutulara_ayir(olcumleri_getir(baslangic_zamani(gun)))
    sonuc = []
    for kutu in kutulari_son_olcumle_getir(pasif_dahil=True):  # pasiflerin de geçmiş verisi var
        parcalar = list(dolum_parcalari(seriler.get(kutu["kutu_id"], [])))
        toplam_sure = sum(s for _, _, s in parcalar)
        hiz = round(sum(a for _, a, _ in parcalar) / toplam_sure, 2) if toplam_sure else None
        sonuc.append({
            "kutu_id": kutu["kutu_id"],
            "ad": kutu["ad"],
            "gercek": kutu["gercek"],
            "aktif": kutu["aktif"],
            "ortalama_dolum_hizi": hiz,
        })
    sonuc.sort(key=lambda k: (k["ortalama_dolum_hizi"] is None, -(k["ortalama_dolum_hizi"] or 0)))
    for sira, kutu in enumerate(sonuc, start=1):
        kutu["sira"] = sira
    return {"gun": gun, "dolum_hizi_birimi": "puan/saat", "kutular": sonuc}
