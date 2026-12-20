# Kullanıcı girişi ve roller (Aşama 9c).
# Roller: "yonetici" (her şey) ve "toplayici" (okuma + "toplandı").
# Şifreler scrypt ile (tuzlu) özetlenir; düz hâli hiçbir yerde saklanmaz.
# Girişte rastgele bir token verilir; veritabanında sadece token'ın SHA-256 özeti tutulur.
# Token TOKEN_GECERLILIK_GUN gün geçerlidir; çıkışta, şifre/rol değişince ve hesap pasif olunca silinir.
# Aynı kullanıcı adıyla art arda GIRIS_DENEME_SINIRI hatalı denemeden sonra GIRIS_BEKLEME_SN beklenir
# (bellekte tutulur; API yeniden başlarsa sıfırlanır).

import base64
import hashlib
import secrets
import time
from datetime import timedelta

from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from anahtar import anahtar_esit
from ayarlar import GIRIS_BEKLEME_SN, GIRIS_DENEME_SINIRI, TOKEN_GECERLILIK_GUN
from db import (
    kullanici_getir,
    oturum_ekle,
    oturum_getir,
    oturum_sil,
    oturumlari_sil,
    suresi_dolan_oturumlari_sil,
)
from zaman import simdi

YONETICI = "yonetici"
TOPLAYICI = "toplayici"
ROLLER = (YONETICI, TOPLAYICI)

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}
_bearer = HTTPBearer(auto_error=False, description="POST /giris ile alınan token")
_hatali_denemeler = {}  # kullanici_adi -> [art arda hata sayısı, kilit bitişi (monotonic)]


def _b64(veri):
    return base64.b64encode(veri).decode()


def sifre_ozeti(sifre):
    tuz = secrets.token_bytes(16)
    ozet = hashlib.scrypt(sifre.encode(), salt=tuz, **_SCRYPT)
    return f"scrypt${_SCRYPT['n']}${_SCRYPT['r']}${_SCRYPT['p']}${_b64(tuz)}${_b64(ozet)}"


def sifre_dogru_mu(sifre, kayitli):
    try:
        _, n, r, p, tuz, ozet = kayitli.split("$")
        hesap = hashlib.scrypt(sifre.encode(), salt=base64.b64decode(tuz), n=int(n), r=int(r), p=int(p))
    except (ValueError, TypeError):
        return False
    return secrets.compare_digest(hesap, base64.b64decode(ozet))


# Kullanıcı yokken de aynı süre harcansın diye (kullanıcı adının var olup olmadığı süreden anlaşılmasın).
_SAHTE_OZET = sifre_ozeti(secrets.token_urlsafe(16))


def token_ozeti(token):
    return hashlib.sha256(token.encode()).hexdigest()


def rastgele_sifre():
    return secrets.token_urlsafe(12)  # 16 karakter


def kilitli_mi(kullanici_adi):
    # Kilitliyse kalan saniyeyi, değilse 0 döner.
    kayit = _hatali_denemeler.get(kullanici_adi)
    if kayit and kayit[1] > time.monotonic():
        return int(kayit[1] - time.monotonic()) + 1
    return 0


def giris_yap(kullanici_adi, sifre):
    # Başarılıysa (token, bitis, kullanici) döner. Hatalıysa 401, kilitliyse 429.
    kalan = kilitli_mi(kullanici_adi)
    if kalan:
        raise HTTPException(status_code=429, detail=f"Çok fazla hatalı deneme, {kalan} sn sonra tekrar dene",
                            headers={"Retry-After": str(kalan)})
    kullanici = kullanici_getir(kullanici_adi)
    dogru = sifre_dogru_mu(sifre, kullanici["sifre_ozeti"] if kullanici else _SAHTE_OZET)
    if not (kullanici and dogru and kullanici["aktif"]):
        kayit = _hatali_denemeler.setdefault(kullanici_adi, [0, 0.0])
        kayit[0] += 1
        if kayit[0] >= GIRIS_DENEME_SINIRI:
            kayit[0], kayit[1] = 0, time.monotonic() + GIRIS_BEKLEME_SN
        raise HTTPException(status_code=401, detail="Kullanıcı adı veya şifre hatalı")
    _hatali_denemeler.pop(kullanici_adi, None)
    suresi_dolan_oturumlari_sil(simdi().isoformat(timespec="seconds"))
    token = secrets.token_urlsafe(32)
    an = simdi()
    bitis = (an + timedelta(days=TOKEN_GECERLILIK_GUN)).isoformat(timespec="seconds")
    oturum_ekle(token_ozeti(token), kullanici_adi, an.isoformat(timespec="seconds"), bitis)
    return token, bitis, kullanici


def kullanici_bilgisi(kullanici):
    # Dışarıya verilen alanlar (şifre özeti hiç dönmez).
    return {"kullanici_adi": kullanici["kullanici_adi"], "rol": kullanici["rol"],
            "aktif": bool(kullanici["aktif"]), "olusturma": kullanici["olusturma"]}


def _token_kullanicisi(kimlik):
    # Geçerli token'ın kullanıcısı (token özeti ile birlikte) ya da None.
    if kimlik is None or kimlik.scheme.lower() != "bearer":
        return None
    ozet = token_ozeti(kimlik.credentials)
    oturum = oturum_getir(ozet)
    if not oturum or oturum["bitis"] <= simdi().isoformat(timespec="seconds"):
        return None
    kullanici = kullanici_getir(oturum["kullanici_adi"])
    if not kullanici or not kullanici["aktif"]:
        return None
    return {**kullanici, "token_ozeti": ozet}


def _giris_hatasi():
    return HTTPException(status_code=401, detail="Giriş gerekli", headers={"WWW-Authenticate": "Bearer"})


def giris_gerekli(kimlik: HTTPAuthorizationCredentials | None = Security(_bearer)):
    kullanici = _token_kullanicisi(kimlik)
    if kullanici is None:
        raise _giris_hatasi()
    return kullanici


def yonetici_gerekli(kimlik: HTTPAuthorizationCredentials | None = Security(_bearer)):
    kullanici = giris_gerekli(kimlik)
    if kullanici["rol"] != YONETICI:
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gerekli")
    return kullanici


def cikis_yap(kullanici):
    oturum_sil(kullanici["token_ozeti"])


def oturumlari_kapat(kullanici_adi, haric_token_ozeti=None):
    oturumlari_sil(kullanici_adi, haric_token_ozeti)


def olcum_yetkisi_kontrol(gelen_anahtar, kimlik):
    # POST /olcum: ESP32 anahtarı ya da yönetici token'ı. İkisi de yoksa 401, toplayıcı ise 403.
    if gelen_anahtar is not None and anahtar_esit(gelen_anahtar):
        return
    kullanici = _token_kullanicisi(kimlik)
    if kullanici is None:
        raise HTTPException(status_code=401, detail="ESP32 anahtarı (X-API-Key) ya da yönetici girişi gerekli",
                            headers={"WWW-Authenticate": "Bearer"})
    if kullanici["rol"] != YONETICI:
        raise HTTPException(status_code=403, detail="Bu işlem için yönetici yetkisi gerekli")
