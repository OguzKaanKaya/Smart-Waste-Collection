# ESP32 anahtarı: POST /olcum'u ESP32 (ve simülatör) bu anahtarla, X-API-Key başlığında gönderir.
# (Web/mobil uygulama 9c'den itibaren anahtar değil kullanıcı girişi kullanır: kimlik.py.)
# Anahtar git'e girmez: önce ortam değişkenine (ATIK_ESP32_ANAHTARI), yoksa dosyaya (api_anahtari_esp32.txt) bakılır.
# Yerelde API ilk açılışta dosya yoksa rastgele bir anahtarla oluşturur. Her istekte yeniden okunur.

import os
import secrets
from pathlib import Path

from fastapi.security import APIKeyHeader

from ayarlar import (
    API_ANAHTARI_BASLIGI,
    ESKI_API_ANAHTARI_DOSYASI,
    ESP32_ANAHTARI_DEGISKENI,
    ESP32_ANAHTARI_DOSYASI,
)

esp32_basligi = APIKeyHeader(
    name=API_ANAHTARI_BASLIGI,
    auto_error=False,
    description="ESP32 anahtarı (sadece POST /olcum için).",
)


def anahtar_oku():
    # ESP32 anahtarı: ortam değişkeni, yoksa dosya. İkisi de yoksa (veya boşsa) None.
    anahtar = os.environ.get(ESP32_ANAHTARI_DEGISKENI, "").strip()
    if anahtar:
        return anahtar
    yol = Path(ESP32_ANAHTARI_DOSYASI)
    if yol.is_file():
        return yol.read_text(encoding="utf-8").strip() or None
    return None


def anahtar_esit(gelen):
    beklenen = anahtar_oku()
    return bool(gelen and beklenen) and secrets.compare_digest(gelen.encode(), beklenen.encode())


def anahtar_hazirla():
    # API açılışında: anahtarın nereden geldiğini döner, yoksa dosyayı oluşturur.
    # Aşama 9'daki tek anahtar dosyası (api_anahtari.txt) varsa ESP32 anahtarı olarak devam eder.
    dosya = Path(ESP32_ANAHTARI_DOSYASI)
    eski = Path(ESKI_API_ANAHTARI_DOSYASI)
    if eski.is_file() and not dosya.exists():
        eski.rename(dosya)
    if os.environ.get(ESP32_ANAHTARI_DEGISKENI, "").strip():
        return f"{ESP32_ANAHTARI_DEGISKENI} ortam değişkeni"
    if anahtar_oku() is None:
        dosya.write_text(secrets.token_urlsafe(32) + "\n", encoding="utf-8")
        return f"{ESP32_ANAHTARI_DOSYASI} (yeni oluşturuldu)"
    return ESP32_ANAHTARI_DOSYASI
