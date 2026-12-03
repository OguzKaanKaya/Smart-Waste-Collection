from contextlib import asynccontextmanager

from fastapi import FastAPI

from db import tablolari_olustur


@asynccontextmanager
async def lifespan(app: FastAPI):
    tablolari_olustur()
    yield


app = FastAPI(title="P13 - Akıllı Kampüs Atık Toplama API", lifespan=lifespan)


@app.get("/")
def kok():
    return {"durum": "çalışıyor"}
