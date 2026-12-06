# P13 – Akıllı Kampüs Atık Toplama API

> Taslak README. Tam doküman Aşama 11'de yazılacak.

## API'yi çalıştırma

```
venv\Scripts\activate
uvicorn main:app
```

Arayüz: http://127.0.0.1:8000/docs

## Simülatör (sanal kutular)

`kutu2`–`kutu10` sanal kutulardır (`gercek = 0`), verileri simülasyondur.

**Geçmiş veri** (son 14 günün saatlik verisi, veritabanına doğrudan yazılır):

```
python simulator.py gecmis
```

Her çalıştırmada sanal kutuların eski ölçümleri silinip yeniden üretilir. Gerçek kutunun (`kutu1`) verisine dokunulmaz.

**Canlı mod** (API açıkken, ESP32 gibi `POST /olcum` ile gönderir, zamanı sunucu yazar):

```
python simulator.py canli
```

Gönderme aralığı `ayarlar.OLCUM_ARALIGI_SN` (60 sn). Toplama turları 08:00 ve 16:00'da yapılır. İsteğe bağlı parametreler: `--aralik SN`, `--api URL`, `--otomatik-tur acik|kapali`.

Çalışırken **`t` + Enter** ile hemen bir toplama turu yapılır. %70 ve üstü kutular boşalır, terminalde `TOPLAMA (elle): kutu3 %87 → %2` gibi satırlar çıkar.

### Sunum gösterimi (`--hiz`)

```
python simulator.py canli --hiz 60
```

- Simülatör kendi saatini tutar. Bu saat başlatıldığı andaki gerçek saatten başlar ve 60 kat hızlı akar: 1 gerçek dakika = 1 simülasyon saati. Varsayılan gönderme aralığı 5 sn olur.
- Dolum (öğlen hızlı, gece yavaş, hafta sonu yavaş) ve otomatik turlar bu saate göre işler. Simülasyonda 08:00 ve 16:00 geldiğinde kendiliğinden tur olur.
- Terminalde her satırda simülasyon saati görünür, örneğin `[Sim Pzt 16:00]`.
- İstediğin an **`t` + Enter** ile elle tur başlatabilirsin.

Turu sadece elle yapmak istersen, otomatik turları kapat:

```
python simulator.py canli --hiz 60 --otomatik-tur kapali
```

**Bu mod sadece gösterim içindir.** Kayıtların zamanını yine sunucu (gerçek saat) yazar, ama dolum hızlandırılmış saate göre olur. Bu yüzden saatlik analizler ve taşma oranı bozulur.

**Gösterimden sonra mutlaka sanal veriyi sıfırla:**

```
python simulator.py gecmis
```
