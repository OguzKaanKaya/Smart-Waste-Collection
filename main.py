from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from analiz import dolum_hizi_ozeti, ortalamalar
from db import kutu_var_mi, olcum_ekle, olcumleri_getir, tablolari_olustur
from durum import TOPLANMALI, kutulari_durumla_getir

VARSAYILAN_GECMIS = timedelta(hours=24)
VARSAYILAN_ANALIZ_GUN = 14


@asynccontextmanager
async def lifespan(app: FastAPI):
    tablolari_olustur()
    yield


app = FastAPI(title="P13 - Akıllı Kampüs Atık Toplama API", lifespan=lifespan)


class OlcumGiris(BaseModel):
    # Gövdede başka alan (ör. zaman) gelirse yok sayılır; zamanı sunucu yazar.
    kutu_id: str
    doluluk: float = Field(ge=0, le=100)


@app.get("/")
def kok():
    return {"durum": "çalışıyor"}


def kutu_kontrol(kutu_id):
    if not kutu_var_mi(kutu_id):
        raise HTTPException(status_code=404, detail="Kutu bulunamadı")


def yerel_saat(an):
    # Saat dilimi verilmişse (ör. ...Z) yerel saate çevrilir; veritabanı yerel saat tutar.
    if an.tzinfo is not None:
        an = an.astimezone().replace(tzinfo=None)
    return an


@app.post("/olcum", status_code=201)
def olcum_al(giris: OlcumGiris):
    kutu_kontrol(giris.kutu_id)
    return olcum_ekle(giris.kutu_id, giris.doluluk)


@app.get("/kutular")
def kutular():
    return kutulari_durumla_getir()


@app.get("/uyarilar")
def uyarilar():
    return [k for k in kutulari_durumla_getir() if k["durum"] == TOPLANMALI]


@app.get("/kutular/{kutu_id}/gecmis")
def kutu_gecmisi(kutu_id: str, baslangic: datetime | None = None, bitis: datetime | None = None):
    # Varsayılan: son 24 saat. Ölçümler zaman sırasıyla (eşitlikte id) döner.
    kutu_kontrol(kutu_id)
    bitis = yerel_saat(bitis) if bitis else datetime.now()
    baslangic = yerel_saat(baslangic) if baslangic else bitis - VARSAYILAN_GECMIS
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
