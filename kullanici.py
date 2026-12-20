# Kullanıcı hesabı komutları (sunucuda ya da yerelde, veritabanına doğrudan yazar).
# İlk yönetici hesabı ve unutulan şifre için. Diğer hesaplar panelden açılır (POST /kullanicilar).
#
#   python kullanici.py olustur oguz --rol yonetici   -> hesap açar, rastgele şifreyi BİR KEZ yazar
#   python kullanici.py sifirla oguz                  -> yeni rastgele şifre, hesabı aktif yapar, oturumları kapatır
#   python kullanici.py liste                         -> hesaplar (şifresiz)
#
# Bulutta: railway ssh -- python kullanici.py olustur oguz --rol yonetici
# Şifre sadece bu komutu çalıştıranın terminalinde görünür; girişten sonra PUT /ben/sifre ile değiştirilir.

import argparse
import re
import sys

from db import kullanici_ekle, kullanici_getir, kullanici_guncelle, kullanicilari_getir, oturumlari_sil, tablolari_olustur
from kimlik import ROLLER, rastgele_sifre, sifre_ozeti
from zaman import simdi

KULLANICI_ADI_DESENI = r"^[a-z0-9_.-]{3,30}$"


def main():
    ayristirici = argparse.ArgumentParser(description="Kullanıcı hesabı komutları")
    alt = ayristirici.add_subparsers(dest="komut", required=True)
    o = alt.add_parser("olustur", help="Yeni hesap (rastgele şifre bir kez yazılır)")
    o.add_argument("kullanici_adi")
    o.add_argument("--rol", choices=ROLLER, default="yonetici")
    s = alt.add_parser("sifirla", help="Şifreyi sıfırla (rastgele), hesabı aktif yap, oturumları kapat")
    s.add_argument("kullanici_adi")
    alt.add_parser("liste", help="Hesapları listele")
    arguman = ayristirici.parse_args()

    tablolari_olustur()
    if arguman.komut == "liste":
        for k in kullanicilari_getir():
            print(f"{k['kullanici_adi']:<30} {k['rol']:<10} {'aktif' if k['aktif'] else 'pasif':<6} {k['olusturma']}")
        return

    ad = arguman.kullanici_adi.strip().lower()
    sifre = rastgele_sifre()
    if arguman.komut == "olustur":
        if not re.match(KULLANICI_ADI_DESENI, ad):
            sys.exit("Kullanıcı adı 3–30 karakter olmalı: küçük harf, rakam, _ . -")
        if not kullanici_ekle(ad, sifre_ozeti(sifre), arguman.rol, simdi().isoformat(timespec="seconds")):
            sys.exit(f"'{ad}' zaten var. Şifreyi sıfırlamak için: python kullanici.py sifirla {ad}")
        print(f"Hesap açıldı: {ad} ({arguman.rol})")
    else:
        if kullanici_getir(ad) is None:
            sys.exit(f"'{ad}' bulunamadı.")
        kullanici_guncelle(ad, {"sifre_ozeti": sifre_ozeti(sifre), "aktif": 1})
        oturumlari_sil(ad)
        print(f"Şifre sıfırlandı, hesap aktif, oturumlar kapatıldı: {ad}")
    print(f"Şifre: {sifre}")
    print("Bu şifre bir daha gösterilmez. Girişten sonra değiştir (PUT /ben/sifre).")


if __name__ == "__main__":
    main()
