# Sanal kutular için doluluk simülatörü.
# Bu kutular SİMÜLASYONDUR (gercek = 0); raporda böyle belirtilecek.
#
# Kullanım:
#   python simulator.py gecmis  -> son 14 günün saatlik verisini doğrudan veritabanına yazar
#   python simulator.py canli   -> API çalışırken, ESP32 gibi POST /olcum ile gerçek zamanlı gönderir
#       --aralik SN  gönderme aralığı (varsayılan: ayarlar.OLCUM_ARALIGI_SN; --hiz ile 5 sn)
#       --hiz K      SADECE GÖSTERİM İÇİN dolumu K kat hızlandırır; analizi bozar,
#                    sonra "python simulator.py gecmis" ile sanal veri sıfırlanmalı
#       --api URL    API adresi (varsayılan http://127.0.0.1:8000)
#
# Kurallar:
#   - Kutular farklı hızda dolar; hız saate (öğlen hızlı, gece yavaş) ve güne (hafta sonu yavaş) göre değişir.
#   - Günde iki toplama turu (ayarlar.TOPLAMA_SAATLERI): turda doluluğu ESIK ve üstü olan kutular boşalır.
#   - Turlar arasında hızlı dolan kutu TASMA (%100) değerine ulaşabilir (taşma); doluluk 100'de kalır.

import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

from ayarlar import ESIK, OLCUM_ARALIGI_SN, TASMA, TOPLAMA_SAATLERI
from db import (
    kutu_ekle_veya_guncelle,
    olcumleri_toplu_ekle,
    sanal_olcumleri_sil,
    tablolari_olustur,
)

# GEÇİCİ koordinatlar: depo çevresinde, kutular (kutu1 dahil) birbirinden 100–500 m uzakta.
# Ekip gerçek noktalara karar verince güncellenecek.
# (kutu_id, enlem, boylam, temel dolma hızı: saatte yüzde puan)
SANAL_KUTULAR = [
    ("kutu2", 40.94626, 29.38010, 1.5),
    ("kutu3", 40.94688, 29.37899, 2.0),
    ("kutu4", 40.94741, 29.37797, 2.5),
    ("kutu5", 40.94893, 29.37977, 3.0),
    ("kutu6", 40.94656, 29.38128, 3.5),
    ("kutu7", 40.94648, 29.37694, 4.0),
    ("kutu8", 40.94849, 29.38081, 4.5),
    ("kutu9", 40.94558, 29.37807, 5.0),
    ("kutu10", 40.94863, 29.37822, 6.0),
]

# Saate göre dolma katsayısı: gece yavaş, öğlen en hızlı.
SAAT_KATSAYISI = {
    **{s: 0.1 for s in range(0, 7)},     # 00–06 gece
    7: 0.5,
    **{s: 0.8 for s in range(8, 11)},    # 08–10 sabah
    **{s: 2.0 for s in range(11, 15)},   # 11–14 öğlen
    **{s: 1.2 for s in range(15, 19)},   # 15–18 öğleden sonra
    **{s: 0.5 for s in range(19, 23)},   # 19–22 akşam
    23: 0.2,
}
HAFTA_SONU_KATSAYISI = 0.4   # kampüs hafta sonu daha sakin
RASTGELE_ARALIK = (0.7, 1.3)  # her adımda dolma miktarına küçük rastgele sapma
TOPLAMA_SONRASI = (0, 5)      # toplanan kutunun yeni doluluğu (%)
GECMIS_GUN = 14
TOPLAMA_GECIKMESI = timedelta(minutes=10)  # turdaki boşaltma ölçümü, tur saatinden bu kadar sonra yazılır
VARSAYILAN_API = "http://127.0.0.1:8000"
GOSTERIM_ARALIGI_SN = 5  # --hiz kullanılırken (gösterim) varsayılan gönderme aralığı


def zaman_yazi(an):
    # db.olcum_ekle ile aynı format: YYYY-MM-DDTHH:MM:SS (metin sıralaması = zaman sıralaması)
    return an.isoformat(timespec="seconds")


def dolma_miktari(temel_hiz, an, saat):
    # "an" anındaki saat ve güne göre, "saat" saatlik sürede eklenen doluluk.
    katsayi = SAAT_KATSAYISI[an.hour]
    if an.weekday() >= 5:
        katsayi *= HAFTA_SONU_KATSAYISI
    return temel_hiz * katsayi * saat * random.uniform(*RASTGELE_ARALIK)


def bosaltilmis_doluluk():
    return random.uniform(*TOPLAMA_SONRASI)


def sanal_kutulari_kaydet():
    tablolari_olustur()
    for kutu_id, enlem, boylam, _ in SANAL_KUTULAR:
        numara = kutu_id.removeprefix("kutu")
        kutu_ekle_veya_guncelle(kutu_id, f"Sanal Kutu {numara}", "genel", enlem, boylam, 0)


def gecmis_uret():
    sanal_kutulari_kaydet()
    silinen = sanal_olcumleri_sil()  # tekrar çalışınca veri çoğalmasın

    simdi = datetime.now()
    bitis = simdi.replace(minute=0, second=0, microsecond=0)
    baslangic = bitis - timedelta(days=GECMIS_GUN)

    olcumler = []
    toplama_sayisi = 0
    tasma_sayisi = 0
    for kutu_id, _, _, hiz in SANAL_KUTULAR:
        doluluk = random.uniform(0, 40)
        an = baslangic
        olcumler.append((kutu_id, round(doluluk, 1), zaman_yazi(an)))
        while an < bitis:
            onceki = doluluk
            doluluk = min(TASMA, doluluk + dolma_miktari(hiz, an, 1))
            an += timedelta(hours=1)
            olcumler.append((kutu_id, round(doluluk, 1), zaman_yazi(an)))
            if doluluk >= TASMA and onceki < TASMA:
                tasma_sayisi += 1
            toplama_ani = an + TOPLAMA_GECIKMESI
            if an.hour in TOPLAMA_SAATLERI and doluluk >= ESIK and toplama_ani <= simdi:
                doluluk = bosaltilmis_doluluk()
                olcumler.append((kutu_id, round(doluluk, 1), zaman_yazi(toplama_ani)))
                toplama_sayisi += 1

    olcumleri_toplu_ekle(olcumler)
    print(f"Silinen eski sanal ölçüm: {silinen}")
    print(f"{len(SANAL_KUTULAR)} sanal kutu, {zaman_yazi(baslangic)} – {zaman_yazi(bitis)}")
    print(f"Yazılan ölçüm: {len(olcumler)}, toplama: {toplama_sayisi}, taşma olayı: {tasma_sayisi}")


def tur_gecti_mi(onceki, simdi):
    # (onceki, simdi] aralığında bir toplama turu saati var mı?
    for gun in {onceki.date(), simdi.date()}:
        for saat in TOPLAMA_SAATLERI:
            tur = datetime(gun.year, gun.month, gun.day, saat)
            if onceki < tur <= simdi:
                return True
    return False


def api_istek(api, yol, govde=None):
    # govde verilirse POST (JSON), verilmezse GET. Yanıtı JSON olarak döner.
    veri = json.dumps(govde).encode() if govde is not None else None
    istek = urllib.request.Request(api + yol, data=veri, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=10) as yanit:
        return json.loads(yanit.read())


def olcum_gonder(api, kutu_id, doluluk):
    # ESP32 gibi: sadece kutu_id ve doluluk gönderilir, zamanı sunucu yazar.
    try:
        api_istek(api, "/olcum", {"kutu_id": kutu_id, "doluluk": round(doluluk, 1)})
        return True
    except (urllib.error.URLError, OSError) as hata:
        print(f"  ! {kutu_id} gönderilemedi ({hata}); sonraki adımda tekrar denenecek.")
        return False


def canli(aralik, hiz, api):
    # Her "aralik" saniyede bir, geçen gerçek süre kadar dolum eklenir ve POST /olcum ile gönderilir.
    # hiz > 1 sadece gösterim içindir: dolum hızlanır ama zaman gerçek kalır, bu da analizi bozar.
    # Toplama turları gerçek saatte (TOPLAMA_SAATLERI) yapılır.
    sanal_kutulari_kaydet()
    try:
        son = {k["kutu_id"]: k["doluluk"] for k in api_istek(api, "/kutular")}
    except (urllib.error.URLError, OSError) as hata:
        sys.exit(f"API'ye ulaşılamadı ({api}): {hata}\nÖnce API'yi başlat: uvicorn main:app")
    doluluklar = {}
    for kutu_id, _, _, _ in SANAL_KUTULAR:
        d = son.get(kutu_id)
        doluluklar[kutu_id] = d if d is not None else random.uniform(0, 40)

    print(f"Canlı mod: {api} adresine her {aralik:g} sn'de ölçüm, hız x{hiz:g}. Durdurmak için Ctrl+C.")
    if hiz != 1:
        print("UYARI: --hiz 1'den farklı. Dolum hızlandırılmış; bu veri analizi ve taşma oranını bozar.")
        print("       Gösterimden sonra 'python simulator.py gecmis' ile sanal veriyi sıfırla.")
    onceki = datetime.now()
    try:
        while True:
            time.sleep(aralik)
            simdi = datetime.now()
            gecen_saat = (simdi - onceki).total_seconds() * hiz / 3600
            tur = tur_gecti_mi(onceki, simdi)
            for kutu_id, _, _, temel_hiz in SANAL_KUTULAR:
                d = min(TASMA, doluluklar[kutu_id] + dolma_miktari(temel_hiz, simdi, gecen_saat))
                olcum_gonder(api, kutu_id, d)
                if tur and d >= ESIK:
                    # Önce dolu, sonra boşaltılmış ölçüm gönderilir. Aynı saniyeye düşerse
                    # "son ölçüm" eşitlikte büyük id'ye baktığı için boşaltılmış değer olur.
                    d = bosaltilmis_doluluk()
                    olcum_gonder(api, kutu_id, d)
                doluluklar[kutu_id] = d
            ozet = " ".join(f"{k}:{v:.0f}" for k, v in doluluklar.items())
            print(f"{zaman_yazi(simdi)}{' [TUR]' if tur else ''} {ozet}")
            onceki = simdi
    except KeyboardInterrupt:
        print("Canlı mod durduruldu.")


def main():
    ayristirici = argparse.ArgumentParser(description="Sanal kutu doluluk simülatörü")
    alt = ayristirici.add_subparsers(dest="mod", required=True)
    alt.add_parser("gecmis", help=f"Son {GECMIS_GUN} günün saatlik verisini üret")
    c = alt.add_parser("canli", help="API üzerinden gerçek zamanlı ölçüm gönder")
    c.add_argument("--aralik", type=float, default=None,
                   help=f"Gönderimler arası saniye (varsayılan {OLCUM_ARALIGI_SN}; --hiz ile {GOSTERIM_ARALIGI_SN})")
    c.add_argument("--hiz", type=float, default=1,
                   help="SADECE GÖSTERİM: dolum hızlandırma katsayısı (varsayılan 1 = gerçek hız)")
    c.add_argument("--api", default=VARSAYILAN_API, help=f"API adresi (varsayılan {VARSAYILAN_API})")
    arguman = ayristirici.parse_args()

    if arguman.mod == "gecmis":
        gecmis_uret()
    else:
        aralik = arguman.aralik
        if aralik is None:
            aralik = GOSTERIM_ARALIGI_SN if arguman.hiz != 1 else OLCUM_ARALIGI_SN
        canli(aralik, arguman.hiz, arguman.api)


if __name__ == "__main__":
    main()
