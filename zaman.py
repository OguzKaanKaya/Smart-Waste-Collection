# Bütün zamanlar İstanbul saatiyle tutulur (ayarlar.SAAT_DILIMI), sunucunun saat dilimi ne olursa olsun.
# Bulut sunucuları genelde UTC çalışır; böylece tur saatleri (08:00, 16:00) ve analizler kaymaz.
# Veritabanında saat dilimi bilgisi olmayan yerel saat metni (YYYY-MM-DDTHH:MM:SS) saklanır.

from datetime import datetime
from zoneinfo import ZoneInfo

from ayarlar import SAAT_DILIMI

SAAT_DILIMI_BILGISI = ZoneInfo(SAAT_DILIMI)


def simdi():
    # Şu an, İstanbul saatiyle, saat dilimi bilgisi olmadan.
    return datetime.now(SAAT_DILIMI_BILGISI).replace(tzinfo=None)


def yerele_cevir(an):
    # Saat dilimi verilmiş bir zamanı (ör. ...Z) İstanbul saatine çevirir; verilmemişse olduğu gibi.
    if an.tzinfo is not None:
        an = an.astimezone(SAAT_DILIMI_BILGISI).replace(tzinfo=None)
    return an
