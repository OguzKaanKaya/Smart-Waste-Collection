# Sanal kutular için doluluk simülatörü.
# Bu kutular SİMÜLASYONDUR (gercek = 0); raporda böyle belirtilecek.
#
# Kullanım:
#   python simulator.py gecmis  -> son 14 günün saatlik verisini doğrudan veritabanına yazar
#   python simulator.py canli   -> API çalışırken, ESP32 gibi POST /olcum ile gerçek zamanlı gönderir.
#       Her şeyi API üzerinden yapar (GET /kutular, GET /ayarlar, POST /olcum), bu yüzden --api ile buluttaki
#       API'ye karşı da çalışır. Sanal kutular API'de yoksa önce "gecmis" çalıştırılmalı (kutuları o oluşturur).
#   Bulutta "gecmis": sunucunun içinde çalıştırılır (railway ssh -- python simulator.py gecmis).
#       --aralik SN  gönderme aralığı (varsayılan: ayarlar.OLCUM_ARALIGI_SN; --hiz ile 5 sn)
#       --hiz K      SADECE GÖSTERİM İÇİN: simülasyon saati K kat hızlı akar (60: 1 gerçek dk = 1 sim saati);
#                    dolum ve otomatik turlar bu saate göre işler. Kayıt zamanını yine sunucu yazar,
#                    bu yüzden analizi bozar: sonra "python simulator.py gecmis" ile sanal veri sıfırlanmalı
#       --otomatik-tur acik|kapali  saatli turlar (varsayılan acik)
#       --api URL    API adresi (varsayılan http://127.0.0.1:8000)
#       --anahtar K  API anahtarı (varsayılan: ESP32 anahtarı; ATIK_ESP32_ANAHTARI, yoksa api_anahtari_esp32.txt)
#   Canlı mod çalışırken "t" + Enter: hemen elle toplama turu.
#
# Kurallar:
#   - Kutular farklı hızda dolar; hız saate (öğlen hızlı, gece yavaş) ve güne (hafta sonu yavaş) göre değişir.
#   - Toplama turları (tur saatleri ve eşik veritabanındaki ayarlardan): turda doluluğu eşik ve üstü olan kutular boşalır.
#     gecmis: ayarları veritabanından okur. canli: her adımda GET /ayarlar ile alır.
#   - Turlar arasında hızlı dolan kutu TASMA (%100) değerine ulaşabilir (taşma); doluluk 100'de kalır.

import argparse
import json
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

from anahtar import anahtar_oku
from ayarlar import (
    API_ANAHTARI_BASLIGI,
    ESP32_ANAHTARI_DEGISKENI,
    ESP32_ANAHTARI_DOSYASI,
    BASLANGIC_ESIK,
    BASLANGIC_TUR_SAATLERI,
    OLCUM_ARALIGI_SN,
    TASMA,
)
from zaman import simdi as zaman_simdi
from db import (
    ayarlari_getir,
    kutu_ekle,
    kutu_getir,
    olcumleri_toplu_ekle,
    sanal_olcumleri_sil,
    tablolari_olustur,
)

# Koordinatlar kesin (Oğuz onayladı): kampüs sınırı içinde, yol kenarında (en yakın yola ~6 m),
# kutular (kutu1 dahil) birbirinden en az ~107 m uzakta. Değişirse PUT /kutular/{kutu_id} kullanılır.
# Buradaki değerler sadece kutu veritabanında yoksa yazılır;
# API'den değiştirilmiş konumun üzerine yazılmaz.
# (kutu_id, enlem, boylam, temel dolma hızı: saatte yüzde puan)
SANAL_KUTULAR = [
    ("kutu2", 40.953486, 29.394143, 1.5),
    ("kutu3", 40.951534, 29.386647, 2.0),
    ("kutu4", 40.950623, 29.388827, 2.5),
    ("kutu5", 40.951990, 29.392920, 3.0),
    ("kutu6", 40.953426, 29.392003, 3.5),
    ("kutu7", 40.950681, 29.391787, 4.0),
    ("kutu8", 40.951964, 29.388840, 4.5),
    ("kutu9", 40.950698, 29.390299, 5.0),
    ("kutu10", 40.952468, 29.391811, 6.0),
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
GUN_KISALTMALARI = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def zaman_yazi(an):
    # db.olcum_ekle ile aynı format: YYYY-MM-DDTHH:MM:SS (metin sıralaması = zaman sıralaması)
    return an.isoformat(timespec="seconds")


def dolma_miktari(temel_hiz, an, saat):
    # "an" anındaki saat ve güne göre, "saat" saatlik sürede eklenen doluluk.
    katsayi = SAAT_KATSAYISI[an.hour]
    if an.weekday() >= 5:
        katsayi *= HAFTA_SONU_KATSAYISI
    return temel_hiz * katsayi * saat * random.uniform(*RASTGELE_ARALIK)


def donem_dolumu(temel_hiz, bas, bit):
    # bas–bit arasındaki dolum. Saat sınırlarında bölünür: 10:30–11:30 yarım saat sabah,
    # yarım saat öğlen katsayısıyla dolar (geçmiş modun saatlik adımlarıyla tutarlı).
    toplam = 0.0
    an = bas
    while an < bit:
        saat_sonu = an.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        parca_sonu = min(saat_sonu, bit)
        toplam += dolma_miktari(temel_hiz, an, (parca_sonu - an).total_seconds() / 3600)
        an = parca_sonu
    return toplam


def bosaltilmis_doluluk():
    return random.uniform(*TOPLAMA_SONRASI)


def sanal_kutulari_kaydet():
    # Eksik sanal kutuları ekler; aktif olanları döner (pasif kutuya veri üretilmez).
    tablolari_olustur()
    for kutu_id, enlem, boylam, _ in SANAL_KUTULAR:
        numara = kutu_id.removeprefix("kutu")
        kutu_ekle(kutu_id, f"Sanal Kutu {numara}", "genel", enlem, boylam, 0)  # varsa dokunulmaz
    return [k for k in SANAL_KUTULAR if kutu_getir(k[0])["aktif"]]


def gecmis_uret(yazdir=True):
    # Sanal kutuların ölçümlerini silip son GECMIS_GUN günü yeniden üretir. Sonuç sözlüğünü döner
    # (API'deki POST /simulator/gecmis de bunu kullanır).
    aktif_kutular = sanal_kutulari_kaydet()
    pasifler = [k[0] for k in SANAL_KUTULAR if k not in aktif_kutular]
    silinen = sanal_olcumleri_sil()  # tekrar çalışınca veri çoğalmasın

    ayar = ayarlari_getir()
    esik, tur_saatleri = ayar["esik"], ayar["tur_saatleri"]
    simdi = zaman_simdi()
    bitis = simdi.replace(minute=0, second=0, microsecond=0)
    baslangic = bitis - timedelta(days=GECMIS_GUN)

    olcumler = []
    toplama_sayisi = 0
    tasma_sayisi = 0
    for kutu_id, _, _, hiz in aktif_kutular:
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
            if an.hour in tur_saatleri and doluluk >= esik and toplama_ani <= simdi:
                doluluk = bosaltilmis_doluluk()
                olcumler.append((kutu_id, round(doluluk, 1), zaman_yazi(toplama_ani)))
                toplama_sayisi += 1

    olcumleri_toplu_ekle(olcumler)
    sonuc = {"silinen": silinen, "yazilan": len(olcumler), "toplama": toplama_sayisi, "tasma": tasma_sayisi,
             "kutu_sayisi": len(aktif_kutular), "pasif_atlanan": pasifler,
             "baslangic": zaman_yazi(baslangic), "bitis": zaman_yazi(bitis)}
    if yazdir:
        print(f"Silinen eski sanal ölçüm: {silinen}")
        print(f"{len(aktif_kutular)} sanal kutu, {zaman_yazi(baslangic)} – {zaman_yazi(bitis)}")
        if pasifler:
            print(f"Pasif kutulara veri üretilmedi: {', '.join(pasifler)}")
        print(f"Yazılan ölçüm: {len(olcumler)}, toplama: {toplama_sayisi}, taşma olayı: {tasma_sayisi}")
    return sonuc


def tur_gecti_mi(onceki, simdi, tur_saatleri):
    # (onceki, simdi] aralığında bir toplama turu saati var mı? Aradaki tüm günlere bakılır.
    gun = onceki.date()
    while gun <= simdi.date():
        for saat in tur_saatleri:
            tur = datetime(gun.year, gun.month, gun.day, saat)
            if onceki < tur <= simdi:
                return True
        gun += timedelta(days=1)
    return False


class AnahtarHatasi(Exception):
    pass


def api_istek(api, yol, govde=None, anahtar=None):
    # govde verilirse POST (JSON), verilmezse GET. Yanıtı JSON olarak döner.
    veri = json.dumps(govde).encode() if govde is not None else None
    basliklar = {"Content-Type": "application/json"}
    if anahtar:
        basliklar[API_ANAHTARI_BASLIGI] = anahtar
    istek = urllib.request.Request(api + yol, data=veri, headers=basliklar)
    with urllib.request.urlopen(istek, timeout=10) as yanit:
        return json.loads(yanit.read())


def olcum_gonder(api, anahtar, kutu_id, doluluk):
    # ESP32 gibi: sadece kutu_id ve doluluk gönderilir (anahtar başlıkta), zamanı sunucu yazar.
    # Gönderildiyse True, geçici hatada False, kutu pasifse None.
    try:
        api_istek(api, "/olcum", {"kutu_id": kutu_id, "doluluk": round(doluluk, 1)}, anahtar)
        return True
    except urllib.error.HTTPError as hata:
        if hata.code == 401:
            raise AnahtarHatasi from hata
        if hata.code == 409:  # kutu bu arada pasif yapıldı: bundan sonra atlanır
            print(f"  ! {kutu_id} pasif yapılmış, artık atlanıyor.")
            return None
        print(f"  ! {kutu_id} gönderilemedi (HTTP {hata.code}); sonraki adımda tekrar denenecek.")
        return False
    except (urllib.error.URLError, OSError) as hata:
        print(f"  ! {kutu_id} gönderilemedi ({hata}); sonraki adımda tekrar denenecek.")
        return False


def eksik_sanal_kutular(mevcut):
    # canli mod: veritabanında (yerel ya da bulut) olmayan sanal kutular. Kutu eklemek yönetici işi olduğu için
    # simülatör eklemez; kutuları "gecmis" oluşturur.
    return [kutu_id for kutu_id, _, _, _ in SANAL_KUTULAR if kutu_id not in mevcut]


def api_ayarlari(api):
    # Eşik ve tur saatleri API'den (GET /ayarlar). Alınamazsa (ör. eski API) başlangıç değerleri.
    try:
        ayar = api_istek(api, "/ayarlar")
        return ayar["esik"], ayar["tur_saatleri"]
    except (urllib.error.URLError, OSError, KeyError, ValueError):
        return BASLANGIC_ESIK, list(BASLANGIC_TUR_SAATLERI)


def toplama_turu(api, anahtar, doluluklar, etiket, tur_tipi, esik):
    # Doluluğu eşik ve üstü kutular boşaltılır; boşaltılmış ölçüm POST /olcum ile gönderilir.
    # (Dolu ölçüm, turdan hemen önceki adımda zaten gönderilmiştir; böylece düşüş kayda geçer.
    # Aynı saniyeye düşerse "son ölçüm" eşitlikte büyük id'ye baktığı için boşaltılmış değer olur.)
    toplanan = 0
    for kutu_id, d in list(doluluklar.items()):
        if d >= esik:
            yeni = bosaltilmis_doluluk()
            if olcum_gonder(api, anahtar, kutu_id, yeni) is None:
                del doluluklar[kutu_id]
                continue
            print(f"{etiket} TOPLAMA ({tur_tipi}): {kutu_id} %{d:.0f} → %{yeni:.0f}")
            doluluklar[kutu_id] = yeni
            toplanan += 1
    if toplanan == 0:
        print(f"{etiket} TOPLAMA ({tur_tipi}): %{esik} ve üstü kutu yok")


def klavye_dinle(tur_istegi):
    # Arka planda satır okur; "t" + Enter gelince tur isteği verir. Girdi kapanırsa (EOF) sessizce biter.
    try:
        for satir in sys.stdin:
            if satir.strip().lower() == "t":
                tur_istegi.set()
    except (OSError, ValueError):
        pass


def bekle(olay, sure):
    # "sure" saniye ya da olay gelene kadar bekler. Kısa parçalarla beklenir ki Ctrl+C hemen çalışsın.
    bitis = time.monotonic() + sure
    while (kalan := bitis - time.monotonic()) > 0:
        if olay.wait(min(kalan, 0.2)):
            return True
    return False


def canli(aralik, hiz, api, anahtar, otomatik_tur=True):
    # Her "aralik" saniyede (ya da "t" + Enter ile hemen) dolum eklenir ve POST /olcum ile gönderilir.
    # Simülasyon saati: başlangıçta gerçek saatle aynı, "hiz" kat hızlı akar (hiz=1: gerçek saat).
    # Dolumdaki saat/gün etkisi ve otomatik turlar (ayarlardaki tur saatleri) bu saate göre işler.
    # Kayıt zamanını sunucu yazar; hiz > 1 sadece gösterim içindir ve analizi bozar.
    if not anahtar:
        sys.exit(f"API anahtarı yok. --anahtar ile ver ya da API'yi bir kez başlat ({ESP32_ANAHTARI_DOSYASI} oluşur).")
    try:
        hepsi = api_istek(api, "/kutular?pasif=true")
    except (urllib.error.URLError, OSError) as hata:
        sys.exit(f"API'ye ulaşılamadı ({api}): {hata}\nÖnce API'yi başlat: uvicorn main:app")
    son = {k["kutu_id"]: k["doluluk"] for k in hepsi}
    pasif = {k["kutu_id"] for k in hepsi if k.get("aktif") is False}
    eksik = eksik_sanal_kutular(son)
    if eksik:
        sys.exit(f"Bu sanal kutular API'de yok: {', '.join(eksik)}. Önce 'gecmis' çalıştır, kutuları o oluşturur\n"
                 "(yerelde: python simulator.py gecmis, bulutta: railway ssh -- python simulator.py gecmis).")
    kutular = [k for k in SANAL_KUTULAR if k[0] not in pasif]
    if pasif & {k[0] for k in SANAL_KUTULAR}:
        print("Pasif kutular atlanıyor: " + ", ".join(k[0] for k in SANAL_KUTULAR if k[0] in pasif))
    doluluklar = {}
    for kutu_id, _, _, _ in kutular:
        d = son.get(kutu_id)
        doluluklar[kutu_id] = d if d is not None else random.uniform(0, 40)

    esik, tur_saatleri = api_ayarlari(api)
    otomatik_yazi = "açık (" + ", ".join(f"{s:02d}:00" for s in tur_saatleri) + ")" if otomatik_tur else "kapalı"
    print(f"Canlı mod: {api} adresine her {aralik:g} sn'de ölçüm, hız x{hiz:g}, otomatik tur {otomatik_yazi}.")
    print("Elle toplama turu için: t + Enter. Durdurmak için: Ctrl+C.")
    if hiz != 1:
        print("UYARI: --hiz 1'den farklı. Dolum hızlandırılmış; bu veri analizi ve taşma oranını bozar.")
        print("       Gösterimden sonra 'python simulator.py gecmis' ile sanal veriyi sıfırla.")

    tur_istegi = threading.Event()
    threading.Thread(target=klavye_dinle, args=(tur_istegi,), daemon=True).start()

    gercek_baslangic = zaman_simdi()

    def sim_saati(gercek):
        return gercek_baslangic + (gercek - gercek_baslangic) * hiz

    onceki_sim = gercek_baslangic
    try:
        while True:
            elle = bekle(tur_istegi, aralik)
            tur_istegi.clear()
            simdi = zaman_simdi()
            simdi_sim = sim_saati(simdi)
            if hiz != 1:
                etiket = f"[Sim {GUN_KISALTMALARI[simdi_sim.weekday()]} {simdi_sim:%H:%M}]"
            else:
                etiket = zaman_yazi(simdi)

            # Önce dolum ve dolu ölçümlerin gönderimi
            for kutu_id, _, _, temel_hiz in kutular:
                if kutu_id not in doluluklar:
                    continue
                d = min(TASMA, doluluklar[kutu_id] + donem_dolumu(temel_hiz, onceki_sim, simdi_sim))
                if olcum_gonder(api, anahtar, kutu_id, d) is None:
                    del doluluklar[kutu_id]
                else:
                    doluluklar[kutu_id] = d
            print(f"{etiket} " + " ".join(f"{k}:{v:.0f}" for k, v in doluluklar.items()))

            # Sonra tur (elle istenmişse ya da sim saatinde tur saati geçildiyse; ikisi birden ise tek tur).
            # Ayarlar her adımda yeniden alınır (yönetici panelden değiştirmiş olabilir).
            esik, tur_saatleri = api_ayarlari(api)
            otomatik = otomatik_tur and tur_gecti_mi(onceki_sim, simdi_sim, tur_saatleri)
            if elle or otomatik:
                toplama_turu(api, anahtar, doluluklar, etiket, "elle" if elle else "otomatik", esik)
            onceki_sim = simdi_sim
    except KeyboardInterrupt:
        print("Canlı mod durduruldu.")
    except AnahtarHatasi:
        sys.exit(f"API anahtarı kabul edilmedi (401). Simülatörün anahtarı, {api} adresindeki API'nin anahtarıyla aynı olmalı.")


def main():
    ayristirici = argparse.ArgumentParser(description="Sanal kutu doluluk simülatörü")
    alt = ayristirici.add_subparsers(dest="mod", required=True)
    alt.add_parser("gecmis", help=f"Son {GECMIS_GUN} günün saatlik verisini üret")
    c = alt.add_parser("canli", help="API üzerinden gerçek zamanlı ölçüm gönder")
    c.add_argument("--aralik", type=float, default=None,
                   help=f"Gönderimler arası saniye (varsayılan {OLCUM_ARALIGI_SN}; --hiz ile {GOSTERIM_ARALIGI_SN})")
    c.add_argument("--hiz", type=float, default=1,
                   help="SADECE GÖSTERİM: dolum hızlandırma katsayısı (varsayılan 1 = gerçek hız)")
    c.add_argument("--otomatik-tur", choices=["acik", "kapali"], default="acik",
                   help="Saatli toplama turları (varsayılan acik); kapali: tur sadece t + Enter ile")
    c.add_argument("--api", default=VARSAYILAN_API, help=f"API adresi (varsayılan {VARSAYILAN_API})")
    c.add_argument("--anahtar", default=None,
                   help=f"ESP32 anahtarı (varsayılan: {ESP32_ANAHTARI_DEGISKENI} ortam değişkeni ya da {ESP32_ANAHTARI_DOSYASI})")
    arguman = ayristirici.parse_args()

    if arguman.mod == "gecmis":
        gecmis_uret()
    else:
        aralik = arguman.aralik
        if aralik is None:
            aralik = GOSTERIM_ARALIGI_SN if arguman.hiz != 1 else OLCUM_ARALIGI_SN
        anahtar = arguman.anahtar or anahtar_oku()
        canli(aralik, arguman.hiz, arguman.api, anahtar, arguman.otomatik_tur == "acik")


if __name__ == "__main__":
    main()
