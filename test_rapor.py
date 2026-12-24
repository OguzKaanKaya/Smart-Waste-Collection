# Çevre ve maliyet hesabının testleri. Çalıştırma: python -m unittest
# Beklenen değerler elle hesaplandı, koddaki sabitlerden türetilmedi: sabit değişirse test de bilerek güncellenmeli.

import unittest
from datetime import datetime, timedelta

from rapor import cevre_ve_maliyet, kapsam_uyarilari


class CevreVeMaliyet(unittest.TestCase):
    def test_elle_hesap(self):
        # mevcut: 200 km × 3,5/100 = 7 L;       7 × 2,30 = 16,1 kg;        7 × 77,31 = 541,17 TL
        # akıllı: 100 km × 3,5/100 = 3,5 L;     3,5 × 2,30 = 8,05 kg;      3,5 × 77,31 = 270,585 TL
        # önerilen: 100 km × 16,8/100 = 16,8 kWh; 16,8 × 0,478 = 8,0304 kg; 16,8 × 5,93 = 99,624 TL
        s = cevre_ve_maliyet(200, 100, 14)["senaryolar"]
        beklenen = {"mevcut": (200, "yakit_l", 7, 16.1, 541.17),
                    "akilli_rota": (100, "yakit_l", 3.5, 8.05, 270.585),
                    "onerilen": (100, "enerji_kwh", 16.8, 8.0304, 99.624)}
        for ad, (km, alan, miktar, co2e, tl) in beklenen.items():
            with self.subTest(ad):
                self.assertEqual(s[ad]["km"], km)
                self.assertAlmostEqual(s[ad][alan], miktar, delta=0.001)
                self.assertAlmostEqual(s[ad]["co2e_kg"], co2e, delta=0.001)
                self.assertAlmostEqual(s[ad]["maliyet_tl"], tl, delta=0.006)

    def test_tasarruf(self):
        # önerilen: CO2e 1 − 8,0304/16,1 = %50,1; TL 1 − 99,624/541,17 = %81,6
        s = cevre_ve_maliyet(200, 100, 14)["senaryolar"]
        self.assertIsNone(s["mevcut"]["tasarruf"])
        self.assertEqual(s["akilli_rota"]["tasarruf"], {"co2e_yuzde": 50.0, "maliyet_yuzde": 50.0})
        self.assertEqual(s["onerilen"]["tasarruf"], {"co2e_yuzde": 50.1, "maliyet_yuzde": 81.6})

    def test_yillik(self):
        # 73 gün × 5 = 365 gün
        y = cevre_ve_maliyet(200, 100, 73)["senaryolar"]["mevcut"]["yillik"]
        self.assertEqual(y, {"km": 1000, "yakit_l": 35, "co2e_kg": 80.5, "maliyet_tl": 2705.85})

    def test_sifir_km(self):
        s = cevre_ve_maliyet(0, 0, 14)["senaryolar"]
        self.assertEqual(s["onerilen"]["maliyet_tl"], 0)
        self.assertEqual(s["onerilen"]["tasarruf"], {"co2e_yuzde": None, "maliyet_yuzde": None})

    def test_varsayimlar(self):
        v = cevre_ve_maliyet(1, 1, 1)["varsayimlar"]
        self.assertEqual([x["deger"] for x in v], [3.5, 2.30, 77.31, 16.8, 0.478, 5.93])
        self.assertTrue(all(x["ad"] and x["birim"] and x["kaynak"] for x in v))


class KapsamUyarilari(unittest.TestCase):
    BITIS = datetime(2026, 12, 24, 12)
    BASLANGIC = BITIS - timedelta(days=14)

    def uyarilar(self, seri, pasif_zamani=None):
        kutu = {"kutu_id": "k", "pasif_zamani": pasif_zamani}
        donem = {"k": [(z.isoformat(timespec="seconds"), 10) for z in seri]}
        return kapsam_uyarilari([kutu], donem, self.BASLANGIC, self.BITIS)

    def test_tam_kapsam(self):
        self.assertEqual(self.uyarilar([self.BASLANGIC, self.BITIS]), [])

    def test_bayat_veri(self):
        u = self.uyarilar([self.BASLANGIC, self.BITIS - timedelta(days=3)])
        self.assertEqual(len(u), 1)
        self.assertIn("Son ölçümü", u[0])

    def test_gec_baslayan(self):
        u = self.uyarilar([self.BASLANGIC + timedelta(days=3), self.BITIS])
        self.assertEqual(len(u), 1)
        self.assertIn("başlayan", u[0])

    def test_olcum_yok(self):
        self.assertIn("hiç ölçümü", self.uyarilar([])[0])

    def test_pasif_kutu(self):
        # Pasif yapılana kadar ölçümü olan kutu ve dönemden önce pasif yapılan kutu uyarı vermez.
        pasif = self.BITIS - timedelta(days=5)
        self.assertEqual(self.uyarilar([self.BASLANGIC, pasif], pasif.isoformat()), [])
        self.assertEqual(self.uyarilar([], (self.BASLANGIC - timedelta(days=1)).isoformat()), [])


if __name__ == "__main__":
    unittest.main()
