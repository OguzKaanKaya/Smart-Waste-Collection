# API içinde çalışan canlı simülasyon (9c-5). Panelden yönetilir: GET /simulator, POST /simulator/...
# CLI'daki "canli" ile aynı dolum kuralları (simulator.py), ama HTTP yerine ölçümleri doğrudan veritabanına yazar.
# Kimsenin bilgisayarı açık kalmak zorunda değil; API yeniden başlarsa simülasyon durur.
# Sadece aktif sanal kutular (gercek = 0) dolar; kutu listesi her adımda yeniden okunur (pasif/yeni kutu).
# hiz > 1 (gösterim) OTOMATIK_DURMA sonra kendiliğinden durur.

import logging
import random
import threading
from datetime import timedelta

from ayarlar import OLCUM_ARALIGI_SN, TASMA
from db import ayarlari_getir, kutulari_son_olcumle_getir, olcum_ekle
from simulator import GOSTERIM_ARALIGI_SN, SANAL_KUTULAR, bosaltilmis_doluluk, donem_dolumu, tur_gecti_mi
from zaman import simdi

logger = logging.getLogger("uvicorn.error")

OTOMATIK_DURMA = timedelta(hours=2)
KUTU_HIZLARI = {k[0]: k[3] for k in SANAL_KUTULAR}
# Panelden eklenen (listede olmayan) sanal kutular ortalama hızla dolar.
VARSAYILAN_KUTU_HIZI = round(sum(KUTU_HIZLARI.values()) / len(KUTU_HIZLARI), 2)


class SimulatorHatasi(Exception):
    pass


def _iso(an):
    return an.isoformat(timespec="seconds") if an else None


class SunucuSimulatoru:
    def __init__(self):
        self._kilit = threading.RLock()
        self._dur = threading.Event()
        self._is = None
        self._s = None  # çalışırken durum sözlüğü, değilse None

    # --- durum ---
    def calisiyor(self):
        with self._kilit:
            return self._s is not None

    def durum(self):
        with self._kilit:
            if self._s is None:
                return {"calisiyor": False, "hiz": None, "otomatik_tur": None, "aralik_sn": None,
                        "baslangic": None, "sim_saati": None, "otomatik_durma": None, "kutular": {}}
            s = self._s
            return {"calisiyor": True, "hiz": s["hiz"], "otomatik_tur": s["otomatik_tur"], "aralik_sn": s["aralik_sn"],
                    "baslangic": _iso(s["baslangic"]), "sim_saati": _iso(self._sim_saati(simdi())),
                    "otomatik_durma": _iso(s["otomatik_durma"]),
                    "kutular": {k: round(d, 1) for k, d in s["doluluklar"].items()}}

    def _sim_saati(self, gercek):
        s = self._s
        return s["baslangic"] + (gercek - s["baslangic"]) * s["hiz"]

    # --- yönetim ---
    def baslat(self, hiz=1, otomatik_tur=True):
        with self._kilit:
            if self._s is not None:
                raise SimulatorHatasi("Simülasyon zaten çalışıyor")
            an = simdi().replace(microsecond=0)
            self._s = {
                "hiz": hiz, "otomatik_tur": otomatik_tur,
                "aralik_sn": OLCUM_ARALIGI_SN if hiz == 1 else GOSTERIM_ARALIGI_SN,
                "baslangic": an, "onceki_sim": an,
                "otomatik_durma": an + OTOMATIK_DURMA if hiz != 1 else None,
                "doluluklar": {},
            }
            self._kutulari_esitle()
            self._dur = threading.Event()
            self._is = threading.Thread(target=self._dongu, args=(self._dur,), name="simulator", daemon=True)
            self._is.start()
            logger.info("Simülasyon başladı: hız x%g, otomatik tur %s", hiz, "açık" if otomatik_tur else "kapalı")
            return self.durum()

    def durdur(self):
        # Çalışmıyorsa da sorun yok. Çalışıyorduysa True.
        with self._kilit:
            calisiyordu = self._s is not None
            self._s = None
            self._dur.set()
            is_ = self._is
            self._is = None
        if is_ is not None and is_ is not threading.current_thread():
            is_.join(timeout=5)
        if calisiyordu:
            logger.info("Simülasyon durdu")
        return calisiyordu

    def tur(self):
        # Eşik ve üstü sanal kutuları hemen boşaltır.
        with self._kilit:
            if self._s is None:
                raise SimulatorHatasi("Simülasyon çalışmıyor")
            return self._tur_yap(ayarlari_getir()["esik"])

    def bosalt(self, kutu_id):
        # "Toplandı" butonu: simülasyon çalışıyorsa ve kutu simülasyondaysa hemen boşaltır.
        with self._kilit:
            if self._s is None or kutu_id not in self._s["doluluklar"]:
                return False
            yeni = bosaltilmis_doluluk()
            olcum_ekle(kutu_id, round(yeni, 1))
            self._s["doluluklar"][kutu_id] = yeni
            return True

    # --- iç ---
    def _kutulari_esitle(self):
        # Aktif sanal kutular; yeni gelenler son ölçümüyle (yoksa rastgele) başlar, pasif olanlar çıkar.
        dol = self._s["doluluklar"]
        aktif = {k["kutu_id"]: k["doluluk"] for k in kutulari_son_olcumle_getir() if not k["gercek"]}
        for kutu_id in list(dol):
            if kutu_id not in aktif:
                del dol[kutu_id]
        for kutu_id, d in aktif.items():
            if kutu_id not in dol:
                dol[kutu_id] = d if d is not None else random.uniform(0, 40)

    def _tur_yap(self, esik):
        toplanan = []
        for kutu_id, d in self._s["doluluklar"].items():
            if d >= esik:
                yeni = bosaltilmis_doluluk()
                olcum_ekle(kutu_id, round(yeni, 1))
                self._s["doluluklar"][kutu_id] = yeni
                toplanan.append({"kutu_id": kutu_id, "once": round(d, 1), "sonra": round(yeni, 1)})
        return toplanan

    def _adim(self):
        with self._kilit:
            if self._s is None:
                return
            s = self._s
            an = simdi()
            if s["otomatik_durma"] and an >= s["otomatik_durma"]:
                logger.info("Simülasyon otomatik durma zamanı geldi")
                self.durdur()
                return
            sim = self._sim_saati(an)
            self._kutulari_esitle()
            for kutu_id, d in s["doluluklar"].items():
                hiz = KUTU_HIZLARI.get(kutu_id, VARSAYILAN_KUTU_HIZI)
                d = min(TASMA, d + donem_dolumu(hiz, s["onceki_sim"], sim))
                olcum_ekle(kutu_id, round(d, 1))
                s["doluluklar"][kutu_id] = d
            ayar = ayarlari_getir()
            if s["otomatik_tur"] and tur_gecti_mi(s["onceki_sim"], sim, ayar["tur_saatleri"]):
                toplanan = self._tur_yap(ayar["esik"])
                logger.info("Simülasyon otomatik tur: %d kutu toplandı", len(toplanan))
            s["onceki_sim"] = sim

    def _dongu(self, dur):
        while True:
            with self._kilit:
                aralik = self._s["aralik_sn"] if self._s else None
            if aralik is None or dur.wait(aralik):
                return
            try:
                self._adim()
            except Exception:  # bir adım hata verirse simülasyon durmasın, kayda geçsin
                logger.exception("Simülasyon adımında hata")


simulator = SunucuSimulatoru()
