# API anahtarı: veri yazan istekler (POST, PUT) bu anahtarı ister, GET'ler açıktır.
# Anahtar git'e girmez. Önce ortam değişkenine (ayarlar.API_ANAHTARI_DEGISKENI), yoksa
# dosyaya (ayarlar.API_ANAHTARI_DOSYASI) bakılır. İkisi de yoksa API ilk açılışta dosyayı
# rastgele bir anahtarla oluşturur. Anahtar her istekte yeniden okunur (değiştirince
# API'yi yeniden başlatmak gerekmez).

import os
import secrets
from pathlib import Path

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from ayarlar import API_ANAHTARI_BASLIGI, API_ANAHTARI_DEGISKENI, API_ANAHTARI_DOSYASI

_baslik = APIKeyHeader(
    name=API_ANAHTARI_BASLIGI,
    auto_error=False,
    description=f"Veri yazan istekler (POST, PUT) için. Anahtar: {API_ANAHTARI_DOSYASI} dosyası "
    f"veya {API_ANAHTARI_DEGISKENI} ortam değişkeni.",
)


def anahtar_oku():
    # Ortam değişkeni, yoksa dosya. İkisi de yoksa (veya boşsa) None.
    anahtar = os.environ.get(API_ANAHTARI_DEGISKENI, "").strip()
    if anahtar:
        return anahtar
    dosya = Path(API_ANAHTARI_DOSYASI)
    if dosya.is_file():
        return dosya.read_text(encoding="utf-8").strip() or None
    return None


def anahtar_hazirla():
    # API açılışında: anahtar yoksa dosyayı oluşturur. Anahtarın nereden geldiğini döner.
    if os.environ.get(API_ANAHTARI_DEGISKENI, "").strip():
        return f"{API_ANAHTARI_DEGISKENI} ortam değişkeni"
    if anahtar_oku() is None:
        Path(API_ANAHTARI_DOSYASI).write_text(secrets.token_urlsafe(24) + "\n", encoding="utf-8")
        return f"{API_ANAHTARI_DOSYASI} (yeni oluşturuldu)"
    return API_ANAHTARI_DOSYASI


def anahtar_kontrol(gelen: str | None = Security(_baslik)):
    # POST/PUT uç noktalarına bağımlılık olarak eklenir. Eksik veya hatalı anahtar: 401.
    beklenen = anahtar_oku()
    if beklenen is None:
        raise HTTPException(status_code=503, detail="Sunucuda API anahtarı ayarlı değil")
    if not gelen or not secrets.compare_digest(gelen.encode(), beklenen.encode()):
        raise HTTPException(
            status_code=401,
            detail=f"API anahtarı eksik veya hatalı ({API_ANAHTARI_BASLIGI} başlığı)",
        )
