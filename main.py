from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from db import kutu_var_mi, olcum_ekle, tablolari_olustur
from durum import TOPLANMALI, kutulari_durumla_getir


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


@app.post("/olcum", status_code=201)
def olcum_al(giris: OlcumGiris):
    if not kutu_var_mi(giris.kutu_id):
        raise HTTPException(status_code=404, detail="Kutu bulunamadı")
    return olcum_ekle(giris.kutu_id, giris.doluluk)


@app.get("/kutular")
def kutular():
    return kutulari_durumla_getir()


@app.get("/uyarilar")
def uyarilar():
    return [k for k in kutulari_durumla_getir() if k["durum"] == TOPLANMALI]
