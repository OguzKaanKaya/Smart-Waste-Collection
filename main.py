import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, Security
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator

import calisma
import yedek
import kimlik
import toplama
from sim_sunucu import SimulatorHatasi, simulator
from simulator import gecmis_uret
from anahtar import anahtar_hazirla, esp32_basligi
from kimlik import ROLLER, giris_gerekli, yonetici_gerekli
from ayarlar import CORS_IZINLI, KUTU_TURLERI, SIFRE_MIN_UZUNLUK
from analiz import dolum_hizi_ozeti, ortalamalar
from db import (
    aktif_yonetici_sayisi,
    kullanici_ekle,
    kullanici_getir,
    kullanici_guncelle,
    kullanicilari_getir,
    ayarlari_getir,
    ayarlari_guncelle,
    kapi_getir,
    kapi_konum_guncelle,
    kapilari_getir,
    kutu_ekle,
    kutu_getir,
    kutu_aktiflik_degistir,
    kutu_guncelle,
    toplama_bildirimi_ekle,
    kutulari_son_olcumle_getir,
    olcum_ekle,
    olcumleri_getir,
    tablolari_olustur,
)
from durum import TOPLANMALI, kutulari_durumla_getir
from rapor import rapor_hesapla
from rota import rota_hesapla
from yol_agi import ag_ozeti, ag_uyarilari
from konum import (
    KonumVerisiHatasi,
    degisince,
    en_yakin_yol,
    kapi_konum_hatasi,
    konum_uyarilari,
    kutu_konum_hatasi,
    sinir_geojson,
)
from zaman import simdi, yerele_cevir

VARSAYILAN_GECMIS = timedelta(hours=24)
VARSAYILAN_ANALIZ_GUN = 14


logger = logging.getLogger("uvicorn.error")


def konum_uyarilarini_yaz():
    # Açılışta ve sınır/yol dosyası değişince: kayıtlı kutu ve kapı konumları hâlâ uygun mu,
    # yol ağında kopukluk veya bağlanmamış kesişme var mı?
    kapilar = kapilari_getir()
    try:
        uyarilar = konum_uyarilari(kutulari_son_olcumle_getir(), kapilar)
        ag_uyarilar = ag_uyarilari(kapilar)
    except KonumVerisiHatasi as hata:
        logger.warning("Konum kontrolü yapılamadı: %s", hata)
        return
    for uyari in uyarilar:
        logger.warning("Konum uyarısı: %s", uyari)
    for uyari in ag_uyarilar:
        logger.warning("Yol ağı uyarısı: %s", uyari)


@asynccontextmanager
async def lifespan(app: FastAPI):
    tablolari_olustur()
    logger.info("ESP32 anahtarı: %s", anahtar_hazirla())
    konum_uyarilarini_yaz()
    degisince(konum_uyarilarini_yaz)
    calisma.baslat()  # sistem çalışma süresi kaydı
    gorevler = [
        asyncio.create_task(calisma.kayit_dongusu()),
        asyncio.create_task(yedek.yedek_dongusu()),  # günlük veritabanı yedeği
    ]
    yield
    for gorev in gorevler:
        gorev.cancel()
    simulator.durdur()
    calisma.bitir()


app = FastAPI(title="P13 - Akıllı Kampüs Atık Toplama API", lifespan=lifespan)

# CORS: başka adreste çalışan web panelinin tarayıcıdan API'yi çağırabilmesi için.
app.add_middleware(CORSMiddleware, allow_origins=CORS_IZINLI, allow_methods=["*"], allow_headers=["*"])

# Yetkiler: mevcut GET'ler açık. Yazma işlemleri yönetici girişi ister (401 giriş yok, 403 yönetici değil).
# POST /olcum: ESP32 anahtarı (X-API-Key) ya da yönetici. Bkz. kimlik.py.
YONETICI = [Depends(yonetici_gerekli)]


@app.exception_handler(KonumVerisiHatasi)
def konum_verisi_hatasi(request: Request, hata: KonumVerisiHatasi):
    return JSONResponse(status_code=503, content={"detail": f"Konum verisi kullanılamıyor: {hata}"})


class OlcumGiris(BaseModel):
    # Gövdede başka alan (ör. zaman) gelirse yok sayılır; zamanı sunucu yazar.
    kutu_id: str
    doluluk: float = Field(ge=0, le=100)


class KonumGiris(BaseModel):
    enlem: float = Field(ge=-90, le=90)
    boylam: float = Field(ge=-180, le=180)


class KutuGiris(KonumGiris):
    # kutu_id adreste kullanıldığı için sadece harf, rakam, "_" ve "-" olabilir.
    kutu_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    ad: str = Field(min_length=1, max_length=100)
    tur: Literal[KUTU_TURLERI] = "genel"
    gercek: bool = False


class KutuGuncelle(BaseModel):
    # Hepsi isteğe bağlı; konum değişecekse enlem ve boylam birlikte.
    ad: str | None = Field(None, min_length=1, max_length=100)
    tur: Literal[KUTU_TURLERI] | None = None
    enlem: float | None = Field(None, ge=-90, le=90)
    boylam: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def kontrol(self):
        if (self.enlem is None) != (self.boylam is None):
            raise ValueError("Konum için enlem ve boylam birlikte gönderilmeli")
        if all(v is None for v in (self.ad, self.tur, self.enlem)):
            raise ValueError("En az bir alan gönderilmeli: ad, tur, enlem + boylam")
        return self


class AyarGiris(BaseModel):
    # Hepsi isteğe bağlı; sadece gönderilenler değişir.
    esik: int | None = Field(None, ge=1, le=100)
    tur_saatleri: list[Annotated[int, Field(ge=0, le=23)]] | None = Field(None, min_length=1, max_length=6)
    toplama_eslesme_dk: int | None = Field(None, ge=1, le=120)

    @field_validator("tur_saatleri")
    @classmethod
    def saatler_farkli(cls, saatler):
        if saatler is not None and len(set(saatler)) != len(saatler):
            raise ValueError("Tur saatleri birbirinden farklı olmalı")
        return sorted(saatler) if saatler is not None else None


KULLANICI_ADI_DESENI = r"^[a-z0-9_.-]{3,30}$"


class GirisBilgisi(BaseModel):
    kullanici_adi: str = Field(min_length=1, max_length=100)
    sifre: str = Field(min_length=1, max_length=200)


class SifreDegistir(BaseModel):
    eski_sifre: str = Field(min_length=1, max_length=200)
    yeni_sifre: str = Field(min_length=SIFRE_MIN_UZUNLUK, max_length=200)


class KullaniciGiris(BaseModel):
    kullanici_adi: str = Field(pattern=KULLANICI_ADI_DESENI)
    sifre: str = Field(min_length=SIFRE_MIN_UZUNLUK, max_length=200)
    rol: Literal[ROLLER]


class KullaniciGuncelle(BaseModel):
    rol: Literal[ROLLER] | None = None
    aktif: bool | None = None
    sifre: str | None = Field(None, min_length=SIFRE_MIN_UZUNLUK, max_length=200)


@app.get("/")
def kok():
    return {"durum": "çalışıyor"}


def kutu_kontrol(kutu_id, aktif_olmali=False):
    # Kutu yoksa 404; aktif_olmali ise pasif kutuya 409. Kutuyu döner.
    kutu = kutu_getir(kutu_id)
    if kutu is None:
        raise HTTPException(status_code=404, detail="Kutu bulunamadı")
    if aktif_olmali and not kutu["aktif"]:
        raise HTTPException(status_code=409, detail="Kutu pasif")
    return kutu


def konum_kontrol(hata):
    if hata:
        raise HTTPException(status_code=422, detail=hata)


def konumlu_cevap(kayit):
    # Kutu veya kapı kaydı + en yakın yol bilgisi.
    return {**kayit, "en_yakin_yol": en_yakin_yol(kayit["enlem"], kayit["boylam"])}


@app.post("/olcum", status_code=201)
def olcum_al(
    giris: OlcumGiris,
    anahtar: str | None = Security(esp32_basligi),
    token: HTTPAuthorizationCredentials | None = Security(kimlik._bearer),
):
    # ESP32 anahtarı (X-API-Key) ya da yönetici token'ı.
    kimlik.olcum_yetkisi_kontrol(anahtar, token)
    kutu_kontrol(giris.kutu_id, aktif_olmali=True)
    return olcum_ekle(giris.kutu_id, giris.doluluk)


@app.get("/ayarlar")
def ayarlar_ucu():
    # Eşik, tur saatleri, toplama eşleşme penceresi. Giriş gerekmez.
    return ayarlari_getir()


@app.put("/ayarlar")
def ayarlar_guncelle_ucu(giris: AyarGiris, kullanici: dict = Depends(yonetici_gerekli)):
    # Sadece gönderilen alanlar değişir. Sadece yönetici.
    degisiklikler = giris.model_dump(exclude_none=True)
    if not degisiklikler:
        raise HTTPException(status_code=422, detail="En az bir alan gönderilmeli: esik, tur_saatleri, toplama_eslesme_dk")
    return ayarlari_guncelle(degisiklikler, kullanici["kullanici_adi"])


@app.post("/giris")
def giris(bilgi: GirisBilgisi):
    # Doğruysa 7 gün geçerli token. Hatalı → 401; art arda 5 hatalı → 429 (60 sn).
    token, bitis, kullanici = kimlik.giris_yap(bilgi.kullanici_adi.strip().lower(), bilgi.sifre)
    return {"token": token, "token_turu": "Bearer", "kullanici_adi": kullanici["kullanici_adi"],
            "rol": kullanici["rol"], "bitis": bitis}


@app.post("/cikis", status_code=204)
def cikis(kullanici: dict = Depends(giris_gerekli)):
    kimlik.cikis_yap(kullanici)
    return Response(status_code=204)


@app.get("/ben")
def ben(kullanici: dict = Depends(giris_gerekli)):
    return kimlik.kullanici_bilgisi(kullanici)


@app.put("/ben/sifre", status_code=204)
def ben_sifre(giris: SifreDegistir, kullanici: dict = Depends(giris_gerekli)):
    # Eski şifre doğruysa değişir; bu cihaz dışındaki oturumlar kapanır.
    if not kimlik.sifre_dogru_mu(giris.eski_sifre, kullanici["sifre_ozeti"]):
        raise HTTPException(status_code=401, detail="Eski şifre hatalı")
    kullanici_guncelle(kullanici["kullanici_adi"], {"sifre_ozeti": kimlik.sifre_ozeti(giris.yeni_sifre)})
    kimlik.oturumlari_kapat(kullanici["kullanici_adi"], haric_token_ozeti=kullanici["token_ozeti"])
    return Response(status_code=204)


@app.get("/kullanicilar", dependencies=YONETICI)
def kullanicilar():
    return [kimlik.kullanici_bilgisi(k) for k in kullanicilari_getir()]


@app.post("/kullanicilar", status_code=201, dependencies=YONETICI)
def kullanici_ekle_ucu(giris: KullaniciGiris):
    if not kullanici_ekle(giris.kullanici_adi, kimlik.sifre_ozeti(giris.sifre), giris.rol,
                          simdi().isoformat(timespec="seconds")):
        raise HTTPException(status_code=409, detail="Bu kullanıcı adı zaten var")
    return kimlik.kullanici_bilgisi(kullanici_getir(giris.kullanici_adi))


@app.put("/kullanicilar/{kullanici_adi}", dependencies=YONETICI)
def kullanici_guncelle_ucu(kullanici_adi: str, giris: KullaniciGuncelle):
    # Rol, aktiflik, şifre (sıfırlama). Değişince o kullanıcının oturumları kapanır.
    hedef = kullanici_getir(kullanici_adi)
    if hedef is None:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı")
    alanlar = {}
    if giris.rol is not None:
        alanlar["rol"] = giris.rol
    if giris.aktif is not None:
        alanlar["aktif"] = int(giris.aktif)
    if giris.sifre is not None:
        alanlar["sifre_ozeti"] = kimlik.sifre_ozeti(giris.sifre)
    if not alanlar:
        raise HTTPException(status_code=422, detail="En az bir alan gönderilmeli: rol, aktif, sifre")
    yonetici_kalmaz = (hedef["rol"] == kimlik.YONETICI and hedef["aktif"]
                       and (alanlar.get("rol", hedef["rol"]) != kimlik.YONETICI or not alanlar.get("aktif", 1)))
    if yonetici_kalmaz and aktif_yonetici_sayisi() <= 1:
        raise HTTPException(status_code=409, detail="Son aktif yönetici pasif yapılamaz ya da toplayıcıya çevrilemez")
    kullanici_guncelle(kullanici_adi, alanlar)
    kimlik.oturumlari_kapat(kullanici_adi)
    return kimlik.kullanici_bilgisi(kullanici_getir(kullanici_adi))


@app.get("/kutular")
def kutular(pasif: bool = False):
    # Varsayılan: aktif kutular. pasif=true: pasifler de.
    # son_toplama: son 24 saatteki en son toplama (zaman, durum), yoksa null. "durum" yine sadece sensörden.
    kutu_listesi = kutulari_durumla_getir(pasif_dahil=pasif)
    an = simdi().replace(microsecond=0)
    son = toplama.toplamalari_getir(an - timedelta(hours=24), an)
    for k in kutu_listesi:
        liste = son.get(k["kutu_id"])
        k["son_toplama"] = {"zaman": liste[-1]["zaman"], "durum": liste[-1]["durum"]} if liste else None
    return kutu_listesi


@app.post("/kutular/{kutu_id}/toplandi", status_code=201)
def toplandi(kutu_id: str, kullanici: dict = Depends(giris_gerekli)):
    # Toplayıcı ya da yönetici. Basış kaydedilir; sensör düşüşüyle eşleşmesi sorgu anında hesaplanır.
    kutu = kutu_kontrol(kutu_id, aktif_olmali=True)
    bildirim = toplama_bildirimi_ekle(kutu_id, kullanici["kullanici_adi"])
    # Sanal kutu ve panelden simülasyon açık: kutu hemen boşaltılır (sensör düşüşü olarak kayda geçer).
    bosaltti = not kutu["gercek"] and simulator.bosalt(kutu_id)
    pencere = ayarlari_getir()["toplama_eslesme_dk"]
    an = datetime.fromisoformat(bildirim["zaman"])
    liste = toplama.toplamalari_getir(an - timedelta(minutes=2 * pencere), simdi(), kutu_id, pencere).get(kutu_id, [])
    bu = next((t for t in liste if any(b["bildirim_id"] == bildirim["bildirim_id"] for b in t["butonlar"])), None)
    return {**bildirim, "simulator_bosaltti": bosaltti,
            "toplama": {"zaman": bu["zaman"], "durum": bu["durum"]} if bu else None}


class SimulatorBaslat(BaseModel):
    hiz: float = Field(1, ge=1, le=120)
    otomatik_tur: bool = True


@app.get("/simulator", dependencies=YONETICI)
def simulator_durumu():
    return simulator.durum()


@app.post("/simulator/baslat", dependencies=YONETICI)
def simulator_baslat(giris: SimulatorBaslat | None = None):
    # hiz > 1 sadece gösterim içindir (2 saat sonra kendiliğinden durur); sonra POST /simulator/gecmis.
    giris = giris or SimulatorBaslat()
    try:
        return simulator.baslat(giris.hiz, giris.otomatik_tur)
    except SimulatorHatasi as hata:
        raise HTTPException(status_code=409, detail=str(hata))


@app.post("/simulator/durdur", dependencies=YONETICI)
def simulator_durdur():
    simulator.durdur()
    return simulator.durum()


@app.post("/simulator/tur", dependencies=YONETICI)
def simulator_tur():
    try:
        return {"toplanan": simulator.tur()}
    except SimulatorHatasi as hata:
        raise HTTPException(status_code=409, detail=str(hata))


@app.post("/simulator/gecmis", dependencies=YONETICI)
def simulator_gecmis():
    # Sanal kutuların verisini silip son 14 günü yeniden üretir; canlı simülasyon açıksa önce durur.
    durdurulan = simulator.durdur()
    return {**gecmis_uret(yazdir=False), "durdurulan_canli": durdurulan}


@app.get("/toplamalar", dependencies=YONETICI)
def toplamalar(
    gun: int = Query(1, ge=1, le=365),
    durum: Literal[toplama.DURUMLAR] | None = None,
    kutu_id: str | None = None,
):
    # Son "gun" gündeki toplamalar (sensör + buton birleşik), en yeni önce. Pasif kutular dahil.
    if kutu_id is not None:
        kutu_kontrol(kutu_id)
    pencere = ayarlari_getir()["toplama_eslesme_dk"]
    an = simdi().replace(microsecond=0)
    hepsi = [t for liste in toplama.toplamalari_getir(an - timedelta(days=gun), an, kutu_id, pencere).values()
             for t in liste]
    hepsi.sort(key=lambda t: t["zaman"], reverse=True)
    secilen = [t for t in hepsi if durum is None or t["durum"] == durum]
    return {"gun": gun, "eslesme_dk": pencere, "ozet": toplama.ozet(secilen), "toplamalar": secilen}


@app.post("/kutular", status_code=201, dependencies=YONETICI)
def kutu_ekle_ucu(giris: KutuGiris):
    # Yeni kutu. Konum kampüs içinde ve yola yakın olmalı (422); kutu_id zaten varsa 409.
    konum_kontrol(kutu_konum_hatasi(giris.enlem, giris.boylam))
    if not kutu_ekle(giris.kutu_id, giris.ad, giris.tur, giris.enlem, giris.boylam, int(giris.gercek)):
        raise HTTPException(status_code=409, detail="Bu kutu_id zaten var")
    return konumlu_cevap(kutu_getir(giris.kutu_id))


@app.put("/kutular/{kutu_id}", dependencies=YONETICI)
def kutu_guncelle_ucu(kutu_id: str, giris: KutuGuncelle):
    # Ad, tür, konum (gönderilenler değişir; ölçümler aynı kalır). Pasif kutu da düzenlenebilir.
    kutu_kontrol(kutu_id)
    if giris.enlem is not None:
        konum_kontrol(kutu_konum_hatasi(giris.enlem, giris.boylam))
    kutu_guncelle(kutu_id, giris.model_dump(exclude_none=True))
    return konumlu_cevap(kutu_getir(kutu_id))


@app.delete("/kutular/{kutu_id}", dependencies=YONETICI)
def kutu_pasif_ucu(kutu_id: str):
    # Silme = pasif yapma. Ölçümleri ve geçmişi kalır.
    kutu_kontrol(kutu_id)
    if not kutu_aktiflik_degistir(kutu_id, False):
        raise HTTPException(status_code=409, detail="Kutu zaten pasif")
    return kutu_getir(kutu_id)


@app.post("/kutular/{kutu_id}/aktif", dependencies=YONETICI)
def kutu_aktif_ucu(kutu_id: str):
    kutu_kontrol(kutu_id)
    if not kutu_aktiflik_degistir(kutu_id, True):
        raise HTTPException(status_code=409, detail="Kutu zaten aktif")
    return kutu_getir(kutu_id)


@app.get("/kapilar")
def kapilar():
    return [konumlu_cevap(k) for k in kapilari_getir()]


@app.put("/kapilar/{kapi_id}", dependencies=YONETICI)
def kapi_konum_ucu(kapi_id: str, giris: KonumGiris):
    # Kapı kampüs sınırı kontrolünden muaf, ama yol ağının üzerinde olmalı (422).
    if kapi_getir(kapi_id) is None:
        raise HTTPException(status_code=404, detail="Kapı bulunamadı")
    konum_kontrol(kapi_konum_hatasi(giris.enlem, giris.boylam))
    kapi_konum_guncelle(kapi_id, giris.enlem, giris.boylam)
    return konumlu_cevap(kapi_getir(kapi_id))


@app.get("/kampus-siniri")
def kampus_siniri():
    # Sınır dosyası olduğu gibi (GeoJSON; koordinat sırası [boylam, enlem]).
    return sinir_geojson()


@app.get("/yol-agi")
def yol_agi_ucu():
    # Yollar ([enlem, boylam] çizgileri) ve ağ özeti: bağlı parça sayısı, kapılardan ulaşılamayan yollar, uyarılar.
    return ag_ozeti(kapilari_getir())


@app.get("/rota")
def rota():
    # Toplanmalı kutular için en kısa süreli rota (kapıdan gir, aynı kapıdan çık) ve verimlilik karşılaştırması.
    # Her istekte yeniden hesaplanır. Yol dosyası okunamazsa kuş uçuşu kullanılır ve "uyarilar"da yazar.
    return rota_hesapla()


@app.get("/rapor")
def rapor(gun: int = Query(VARSAYILAN_ANALIZ_GUN, ge=1, le=365), detay: bool = False):
    # Ölçüm, toplama, taşma, tur verimliliği (planlı tur saatlerinden) ve çalışma süresi.
    # detay=true: her turun listesi de döner.
    return rapor_hesapla(gun, detay)


@app.get("/uyarilar")
def uyarilar():
    return [k for k in kutulari_durumla_getir() if k["durum"] == TOPLANMALI]


@app.get("/kutular/{kutu_id}/gecmis")
def kutu_gecmisi(kutu_id: str, baslangic: datetime | None = None, bitis: datetime | None = None):
    # Varsayılan: son 24 saat. Ölçümler zaman sırasıyla (eşitlikte id) döner.
    kutu_kontrol(kutu_id)
    bitis = yerele_cevir(bitis) if bitis else simdi()
    baslangic = yerele_cevir(baslangic) if baslangic else bitis - VARSAYILAN_GECMIS
    if baslangic > bitis:
        raise HTTPException(status_code=422, detail="baslangic, bitis'ten sonra olamaz")
    bas = baslangic.isoformat(timespec="seconds")
    bit = bitis.isoformat(timespec="seconds")
    olcumler = olcumleri_getir(bas, bit, kutu_id)
    return {
        "kutu_id": kutu_id,
        "baslangic": bas,
        "bitis": bit,
        "olcum_sayisi": len(olcumler),
        "olcumler": [{"id": o["id"], "doluluk": o["doluluk"], "zaman": o["zaman"]} for o in olcumler],
    }


@app.get("/analiz/saatlik")
def analiz_saatlik(
    tur: Literal["seri", "profil"] = "profil",
    kutu_id: str | None = None,
    gun: int = Query(VARSAYILAN_ANALIZ_GUN, ge=1, le=365),
):
    # profil: günün her saati (0–23) için ortalama; seri: her takvim saati için ortalama.
    if kutu_id is not None:
        kutu_kontrol(kutu_id)
    return ortalamalar("saatlik", tur, gun, kutu_id)


@app.get("/analiz/gunluk")
def analiz_gunluk(
    tur: Literal["seri", "profil"] = "profil",
    kutu_id: str | None = None,
    gun: int = Query(VARSAYILAN_ANALIZ_GUN, ge=1, le=365),
):
    # profil: haftanın her günü (Pzt–Paz) için ortalama; seri: her tarih için ortalama.
    if kutu_id is not None:
        kutu_kontrol(kutu_id)
    return ortalamalar("gunluk", tur, gun, kutu_id)


@app.get("/analiz/dolum-hizi")
def analiz_dolum_hizi(gun: int = Query(VARSAYILAN_ANALIZ_GUN, ge=1, le=365)):
    # Kutular ortalama dolum hızına göre, en hızlı dolan önce.
    return dolum_hizi_ozeti(gun)
