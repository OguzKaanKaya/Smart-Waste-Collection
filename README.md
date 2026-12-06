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

Gönderme aralığı `ayarlar.OLCUM_ARALIGI_SN` (60 sn). İsteğe bağlı parametreler: `--aralik SN`, `--api URL`.

### Sunum gösterimi (`--hiz`)

```
python simulator.py canli --hiz 60
```

Bu komut dolumu 60 kat hızlandırır, varsayılan gönderme aralığı 5 sn olur. **Sadece gösterim içindir.** Zaman gerçek kaldığı için hızlandırılmış dolum saatlik analizleri ve taşma oranını bozar.

**Gösterimden sonra mutlaka sanal veriyi sıfırla:**

```
python simulator.py gecmis
```
