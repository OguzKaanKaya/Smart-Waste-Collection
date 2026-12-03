from fastapi import FastAPI

app = FastAPI(title="P13 - Akıllı Kampüs Atık Toplama API")


@app.get("/")
def kok():
    return {"durum": "çalışıyor"}
