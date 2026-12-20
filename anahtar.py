# API anahtarları: veri yazan istekler (POST, PUT) anahtar ister, GET'ler açıktır.
# İki ayrı anahtar var (ayarlar.API_ANAHTARLARI): ESP32 (ve simülatör) için bir, web/mobil uygulama için bir.
# İkisi de yazma işlemlerinde geçerlidir; biri değişince diğeri etkilenmez.
# Her anahtar önce kendi ortam değişkenine, yoksa kendi dosyasına bakar. Anahtarlar git'e girmez.
# Yerelde API ilk açılışta eksik anahtar dosyasını rastgele bir anahtarla oluşturur.
# Anahtarlar her istekte yeniden okunur (dosyayı değiştirince API'yi yeniden başlatmak gerekmez).

import os
import secrets
from pathlib import Path

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from ayarlar import API_ANAHTARI_BASLIGI, API_ANAHTARLARI, ESKI_API_ANAHTARI_DOSYASI

_baslik = APIKeyHeader(
    name=API_ANAHTARI_BASLIGI,
    auto_error=False,
    description="Veri yazan istekler (POST, PUT) için. ESP32 anahtarı ya da uygulama anahtarı geçerlidir.",
)


def anahtar_oku(ad):
    # "ad" ("esp32" / "uygulama") anahtarı: ortam değişkeni, yoksa dosya. İkisi de yoksa (veya boşsa) None.
    degisken, dosya = API_ANAHTARLARI[ad]
    anahtar = os.environ.get(degisken, "").strip()
    if anahtar:
        return anahtar
    yol = Path(dosya)
    if yol.is_file():
        return yol.read_text(encoding="utf-8").strip() or None
    return None


def anahtar_hazirla():
    # API açılışında: her anahtarın nereden geldiğini döner, eksik dosyayı oluşturur.
    # Eski tek anahtar dosyası (api_anahtari.txt) varsa ESP32 anahtarı olarak devam eder (adı değiştirilir).
    esp32_dosyasi = Path(API_ANAHTARLARI["esp32"][1])
    eski = Path(ESKI_API_ANAHTARI_DOSYASI)
    if eski.is_file() and not esp32_dosyasi.exists():
        eski.rename(esp32_dosyasi)

    kaynaklar = {}
    for ad, (degisken, dosya) in API_ANAHTARLARI.items():
        if os.environ.get(degisken, "").strip():
            kaynaklar[ad] = f"{degisken} ortam değişkeni"
        elif anahtar_oku(ad) is None:
            Path(dosya).write_text(secrets.token_urlsafe(32) + "\n", encoding="utf-8")
            kaynaklar[ad] = f"{dosya} (yeni oluşturuldu)"
        else:
            kaynaklar[ad] = dosya
    return kaynaklar


def anahtar_kontrol(gelen: str | None = Security(_baslik)):
    # POST/PUT uç noktalarına bağımlılık olarak eklenir. İki anahtardan biriyle eşleşmezse 401.
    gecerli = [a for a in (anahtar_oku(ad) for ad in API_ANAHTARLARI) if a]
    if not gecerli:
        raise HTTPException(status_code=503, detail="Sunucuda API anahtarı ayarlı değil")
    # İki karşılaştırma da her zaman yapılır (hangisinin eşleştiği süreden anlaşılmasın).
    eslesti = False
    if gelen:
        for beklenen in gecerli:
            eslesti |= secrets.compare_digest(gelen.encode(), beklenen.encode())
    if not eslesti:
        raise HTTPException(
            status_code=401,
            detail=f"API anahtarı eksik veya hatalı ({API_ANAHTARI_BASLIGI} başlığı)",
        )
