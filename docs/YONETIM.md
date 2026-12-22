# Yönetim ve işletme

Bu dosya API'yi çalıştıran ve yöneten kişiler için: yerel kurulum, ağdan erişim, ESP32 anahtarı, bulut (Railway), yedekler, simülatör komutları ve sunum hazırlığı. Panel geliştirme için [WEB_MOBIL.md](WEB_MOBIL.md), genel tanıtım için [README](../README.md).

## Yerel kurulum

API'yi kendi bilgisayarında çalıştırıp sahte veriyle panel geliştirebilir ya da değişiklikleri deneyebilirsin. Komutlar proje klasöründe çalıştırılır.

**Gerekenler:** Git ve Python 3.11 veya üstü (biz 3.13 kullanıyoruz). Zamanlar bilgisayarın saat diliminden bağımsız olarak İstanbul saatiyle yazılır.

### 1. Repoyu indir

```
git clone https://github.com/OguzKaanKaya/Smart-Waste-Collection.git
cd Smart-Waste-Collection
```

### 2. Sanal ortam ve paketler

Windows (PowerShell):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

`activate` "running scripts is disabled" hatası verirse bir kez şunu çalıştır, sonra tekrar dene: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

Mac (Terminal):

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Sonraki her açılışta sadece `activate` satırı yeterli (Windows: `venv\Scripts\activate`, Mac: `source venv/bin/activate`).

### 3. Sahte veri üret

```
python simulator.py gecmis
```

Veritabanı (`atik.db`) yoksa oluşturulur. 9 sanal kutu eklenir ve son 14 günün saatlik verisi yazılır. Her çalıştırmada sanal veri sıfırlanıp yeniden üretilir. Veritabanı git'te yok, herkesin kendi kopyası olur.

### 4. API'yi başlat

Sadece kendi bilgisayarından erişeceksen:

```
uvicorn main:app
```

Telefondan veya ağdaki başka bir cihazdan da erişilecekse:

```
uvicorn main:app --host 0.0.0.0 --port 8000
```

Deneme sayfası: http://127.0.0.1:8000/docs. Yerelde adres `http://127.0.0.1:8000`, yollar bulutla aynı.

### 5. Yerelde ilk yönetici hesabı

Yerel veritabanının kullanıcıları buluttan ayrıdır. İlk yönetici komutla açılır:

```
python kullanici.py olustur kullaniciadin --rol yonetici
```

Komut rastgele bir şifre üretir ve **bir kez** ekrana yazar. Diğer hesaplar `POST /kullanicilar` ile (panelden) açılır.

| İş | Komut |
|---|---|
| Hesap açma (rastgele şifre bir kez yazılır) | `python kullanici.py olustur kullaniciadin --rol yonetici` (ya da `--rol toplayici`) |
| Unutulan şifre (yeni rastgele şifre, hesap aktif olur, oturumlar kapanır) | `python kullanici.py sifirla kullaniciadin` |
| Hesap listesi (şifresiz) | `python kullanici.py liste` |

## ESP32 anahtarı

`POST /olcum` ESP32 anahtarıyla (`X-API-Key` başlığı) ya da yönetici girişiyle yapılır. Anahtarı mekatronik ekip (ESP32 koduna) ve simülatörü bilgisayardan çalıştıran kişi kullanır. Web/mobil uygulamada anahtar yoktur, uygulama kullanıcı girişi kullanır.

| | Ortam değişkeni | Yerel dosya |
|---|---|---|
| ESP32 anahtarı | `ATIK_ESP32_ANAHTARI` | `api_anahtari_esp32.txt` |

- Ortam değişkeni varsa dosyadan önce gelir. Yerelde API ilk açılışta dosya yoksa rastgele bir anahtarla oluşturur.
- Anahtarı görmek için: Windows'ta `type api_anahtari_esp32.txt`, Mac'te `cat api_anahtari_esp32.txt`. Değiştirmek için dosyanın içeriğini değiştir, API'yi yeniden başlatmak gerekmez.
- Eski anahtar dosyası (`api_anahtari.txt`) varsa adı `api_anahtari_esp32.txt` yapılır.
- Anahtar dosyaları git'e girmez (`.gitignore`'da `api_anahtari*.txt`).
- `/docs`'ta `POST /olcum`'u anahtarla denemek için Authorize → **APIKeyHeader**.
- Bulutta anahtar Railway'de ortam değişkeni olarak durur, yerel anahtardan farklıdır (bkz. [Bulut](#bulut-railway)).

## Telefondan ve emülatörden bağlanma (yerel API)

Bulut adresini kullanırken bu bölüme gerek yok. Sadece API'yi kendi bilgisayarında çalıştırıp başka cihazdan bağlanırken gerekir.

**CORS:** Açık. Panel hangi adreste çalışırsa çalışsın (ör. `http://localhost:3000`), tarayıcı API'ye istek atabilir. Ayar `ayarlar.py`'de `CORS_IZINLI` (şu an `["*"]`, herkes).

**API'nin çalıştığı bilgisayarın IP adresini bul:**
- Windows: `ipconfig` → Wi-Fi bağdaştırıcısındaki "IPv4 Address" (ör. `192.168.1.50`)
- Mac: `ipconfig getifaddr en0`

**Güvenlik duvarı (API'yi çalıştıran bilgisayarda, bir kez):**
- Windows: PowerShell'i **yönetici olarak** aç ve çalıştır:

  ```
  New-NetFirewallRule -DisplayName "P13 Atik API (8000)" -Direction Inbound -Protocol TCP -LocalPort 8000 -RemoteAddress LocalSubnet -Action Allow -Profile Private,Public
  ```

  Bu kural 8000 portunu sadece aynı ağdaki cihazlara açar. Kaldırmak için: `Remove-NetFirewallRule -DisplayName "P13 Atik API (8000)"`. İlk çalıştırmada Windows Python için izin penceresi açarsa "İzin ver" de.
- Mac: Güvenlik duvarı açıksa ilk çalıştırmada Python için çıkan pencerede "İzin ver" de (Sistem Ayarları → Ağ → Güvenlik Duvarı).

**Bağlanma adresleri:**

| Nereden | Adres |
|---|---|
| API'nin çalıştığı bilgisayar | `http://127.0.0.1:8000` |
| Aynı Wi-Fi'daki telefon veya bilgisayar | `http://<IP>:8000` (ör. `http://192.168.1.50:8000`) |
| Android emülatörü (API aynı bilgisayarda) | `http://10.0.2.2:8000` (emülatörde `127.0.0.1` emülatörün kendisidir) |
| iOS simülatörü (API aynı bilgisayarda, Mac) | `http://127.0.0.1:8000` |

Telefondan denemek için tarayıcıda `http://<IP>:8000/docs` adresini aç. Sayfa açılıyorsa bağlantı tamam.

**Mobil uygulamada HTTP izni:** Android 9 ve üstü, iOS da varsayılan olarak şifresiz `http://` bağlantıyı engeller (bulut adresi `https://` olduğu için orada sorun yok). Yerel API ile geliştirirken:
- Android: `AndroidManifest.xml` içinde `<application android:usesCleartextTraffic="true" ...>`
- iOS: `Info.plist` içinde `NSAppTransportSecurity` → `NSAllowsLocalNetworking` = `YES`

**Bağlanamıyorsan:**
- Telefon ve bilgisayar **aynı Wi-Fi'da** mı? Mobil veriyle bağlanılamaz.
- API `--host 0.0.0.0` ile mi başlatıldı? Sadece `uvicorn main:app` dışarıdan erişime kapalıdır.
- Kampüs ve kafe Wi-Fi'ları cihazların birbirini görmesini engelleyebilir (istemci izolasyonu). O zaman telefonun hotspot'una bağlan.
- IP adresi ağ değişince değişir. Her seferinde tekrar bak.

## Bulut (Railway)

API bulutta sürekli açık. Herkes aynı canlı veriyi her yerden görür.

- **Adres:** https://api-production-c832bc00.up.railway.app
- **Deneme sayfası:** https://api-production-c832bc00.up.railway.app/docs
- Railway Hobby planı. Bölge EU West (Amsterdam), tek kopya, uyku modu kapalı.
- Veritabanı kalıcı diskte (`/data/atik.db`). Yeniden başlatma ve yeni dağıtım veriyi silmez.
- Bütün zamanlar İstanbul saatiyle yazılır. Bu kodda sabit (`ayarlar.SAAT_DILIMI`), sunucunun saat dilimine bağlı değil.
- **ESP32 anahtarı:** Railway panelinde servis → Variables → `ATIK_ESP32_ANAHTARI`. Mekatronik ekibe ve simülatörü çalıştıracak kişiye özelden ilet.
- **ESP32 anahtarını değiştirme:** Yeni anahtar terminale yazılmadan üretilip Railway'e verilir:
  `python -c "import secrets;print(secrets.token_urlsafe(32),end='')" | railway variable set ATIK_ESP32_ANAHTARI --stdin`
  Railway servisi yeni değerle yeniden başlatır, birkaç saniye kesinti olur. Sonra yeni anahtarı ESP32 koduna yaz.
- **Kullanıcılar:** Bulutun kendi kullanıcıları var. İlk yönetici hesabı sunucuda açılır (aşağıdaki tabloda), diğer hesapları yönetici panelden açar.

### ESP32'den gönderme

```
POST https://api-production-c832bc00.up.railway.app/olcum
Content-Type: application/json
X-API-Key: ANAHTAR

{"kutu_id": "kutu1", "doluluk": 45.5}
```

- Bağlantı yolu: ESP32 → Wi-Fi → telefonun hotspot'u → 4G/5G → bulut.
- Bağlantı HTTPS (`WiFiClientSecure` + `HTTPClient`), sertifika her zaman doğrulanır (`setCACert`, `setInsecure()` kullanılmaz). Sertifika Let's Encrypt'ten. ESP32 koduna Let's Encrypt kökleri (ISRG Root X1, X2, Root YE, YR) gömülüdür: `esp32/atik_sensor/sertifika.h`.
- ESP32 kodu, bağlantı şeması ve kurulum: [esp32/KURULUM.md](../esp32/KURULUM.md). ESP32 30 sn'de bir (demo modunda 5 sn'de bir) ölçüm gönderir.
- Zamanı sunucu yazar, ESP32 zaman göndermez. Mesafe (cm) → yüzde dönüşümünü ESP32 yapar. Cevaplar: [WEB_MOBIL.md → POST /olcum](WEB_MOBIL.md#post-olcum).

### Railway CLI komutları (proje sahibi)

Gerekenler: [Railway CLI](https://docs.railway.com/guides/cli), `railway login`, proje klasöründe bir kez `railway link` (proje `p13-atik`, servis `api`). Sunucuya bağlanan komutlar (`railway ssh`, `railway volume files`) için Railway'e eklenmiş bir SSH anahtarı gerekir: `ssh-keygen -t ed25519`, sonra `railway ssh keys add`.

| İş | Komut |
|---|---|
| Yeni sürüm yayınlama | Önce `git push`, sonra `railway redeploy --from-source --yes` (aşağıya bak) |
| Dağıtım durumu | `railway deployment list` |
| Loglar | `railway logs` |
| Bellek/CPU | `railway metrics` |
| İlk yönetici hesabı (şifre bir kez ekrana yazılır, kendi terminalinde çalıştır) | `railway ssh -- python kullanici.py olustur kullaniciadin --rol yonetici` |
| Unutulan şifre | `railway ssh -- python kullanici.py sifirla kullaniciadin` |
| Bulutta 14 günlük sanal veri üretme | Panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis` |
| Yedekleri listeleme | `railway volume files --volume api-volume list yedek` |
| Yedek indirme | `railway volume files --volume api-volume download yedek/atik-2026-12-20.db atik-yedek.db` |

- `railway ssh` bazen "can't verify your SSH key right now" der. Bu Railway tarafında geçici bir sorun; biraz bekleyip tekrar dene.
- Windows'ta Git Bash kullanıyorsan `/data` gibi yollar içeren Railway komutlarından önce `export MSYS_NO_PATHCONV=1` yaz. Yoksa Git Bash yolu Windows yoluna çevirir. PowerShell'de sorun yok.

### Yeni sürüm yayınlama (elle)

Otomatik dağıtım **kapalı**. GitHub'a push yapmak buluttaki API'yi değiştirmez.

1. Değişikliği commit'le ve `git push` yap.
2. `railway redeploy --from-source --yes`: Railway, GitHub'daki master'ın **son commit'ini** alıp derler ve yayınlar. Birkaç saniye kesinti olur. Veri kalıcı diskte olduğu için silinmez. Panelden başlatılmış canlı simülasyon durur.
3. `railway deployment list` ile durumun `SUCCESS` olduğuna bak, sonra `/docs`'u aç.

Kod yerel klasörden değil GitHub'dan alınır. Bu yüzden git'te olmayan dosyalar (`atik.db`, `api_anahtari*.txt`, `yedek/`, `venv/`) buluta **gitmez**. Bunun için `railway up` **kullanma**: o komut yerel klasörü yükler.

### Yedek

- API her gün 03:00'ten (İstanbul) sonra veritabanının bir kopyasını `/data/yedek/atik-YYYY-MM-DD.db` dosyasına yazar. Son 7 kopya tutulur.
- Yedekler aynı diskte durur. Önemli günlerden ve büyük değişikliklerden önce birini bilgisayarına indir (komut yukarıdaki tabloda).

## Simülatör (komut satırı)

`kutu2`–`kutu10` sanal kutulardır (`gercek = 0`), verileri simülasyondur. Simülasyon panelden de yönetilebilir (yönetici, `/simulator` uç noktaları, bkz. [WEB_MOBIL.md](WEB_MOBIL.md#get-simulator)). Komut satırı yolu da çalışır. **Panelden simülasyon açıkken bilgisayardan `canli` çalıştırma**: ikisi aynı kutulara yazar.

### Geçmiş veri (`gecmis`)

```
python simulator.py gecmis
```

- Son 14 günün saatlik verisini veritabanına doğrudan yazar (`POST /olcum` zaman kabul etmediği için).
- Sanal kutular veritabanında yoksa `simulator.py`'deki koordinatlarıyla eklenir. Var olan kutunun konumuna dokunulmaz.
- Her çalıştırmada sanal kutuların eski ölçümleri silinip yeniden üretilir. Gerçek kutunun (`kutu1`) verisine dokunulmaz. Pasif sanal kutulara veri üretilmez (eski verileri yine silinir).
- Eşik ve tur saatleri veritabanındaki ayarlardan okunur.
- Yerelde çalıştırılan `gecmis` **sadece kendi bilgisayarındaki** veritabanını sıfırlar. Bulut için panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis`.

### Canlı mod (`canli`)

API açıkken, ESP32 gibi `POST /olcum` ile gönderir (zamanı sunucu yazar). Her şeyi API üzerinden yaptığı için `--api` ile buluttaki API'ye karşı da çalışır.

```
python simulator.py canli
```

- Sanal kutular API'de yoksa durur ve önce `gecmis` çalıştırmanı söyler (kutu eklemek yönetici işi).
- Pasif kutuları atlar; çalışırken pasif yapılan kutuyu bırakır.
- Gönderme aralığı 60 sn. Toplama turları ayarlardaki tur saatlerinde yapılır (varsayılan 08:00 ve 16:00); eşik ve tur saatleri her adımda API'den okunur.
- İsteğe bağlı parametreler: `--aralik SN`, `--api URL`, `--anahtar ANAHTAR`, `--otomatik-tur acik|kapali`, `--hiz KAT`.
- Anahtar verilmezse ESP32 anahtarı kullanılır (`ATIK_ESP32_ANAHTARI`, yoksa `api_anahtari_esp32.txt`). Başka bir API'ye gönderiyorsan o API'nin ESP32 anahtarını ver. Anahtar kabul edilmezse (401) simülatör bunu yazıp durur.
- Çalışırken **`t` + Enter** ile hemen bir toplama turu yapılır: eşik ve üstü kutular boşalır, terminalde `TOPLAMA (elle): kutu3 %87 → %2` gibi satırlar çıkar.

### Hızlandırılmış gösterim (`--hiz`)

```
python simulator.py canli --hiz 60 --api https://api-production-c832bc00.up.railway.app --anahtar ANAHTAR
```

`ANAHTAR` yerine bulutun ESP32 anahtarını yaz (Railway → Variables → `ATIK_ESP32_ANAHTARI`). Sadece kendi bilgisayarındaki API ile deniyorsan `--api` ve `--anahtar` gerekmez.

- Simülatör kendi saatini tutar: başlatıldığı andaki gerçek saatten başlar ve 60 kat hızlı akar (1 gerçek dakika = 1 simülasyon saati). Gönderme aralığı 5 sn olur.
- Dolum (öğlen hızlı, gece yavaş, hafta sonu yavaş) ve otomatik turlar bu saate göre işler. Terminalde her satırda simülasyon saati görünür, ör. `[Sim Pzt 16:00]`.
- Turu sadece elle yapmak istersen sona `--otomatik-tur kapali` ekle.
- **Bu mod sadece gösterim içindir.** Kayıtların zamanını yine sunucu (gerçek saat) yazar, ama dolum hızlandırılmış saate göre olur; saatlik analizler ve taşma oranı bozulur. **Gösterimden sonra bulutta sanal veriyi sıfırla** (panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis`).

## Sunumdan önce yapılacaklar

1. **Birkaç saat önce:** Bulutta sanal veriyi yenile: panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis`. Sonra `/kutular` ve `/rapor`'u kontrol et.
2. **Sunum günü yeni sürüm yayınlama** (`railway redeploy`). Her yayın kısa bir kesinti demek ve açık simülasyonu durdurur. Son değişiklikleri bir gün önce yayınla ve dene. Push yapmak buluttaki API'yi etkilemez.
3. **Telefon hotspot'u ve ESP32:**
   - ESP32 sadece **2,4 GHz** Wi-Fi'a bağlanır. iPhone'da Kişisel Erişim Noktası → "Uyumluluğu En Üst Düzeye Çıkar" açık olmalı. Android'de hotspot bandı 2,4 GHz seçilmeli.
   - ESP32'deki ağ adı ve şifre hotspot'la aynı mı? Telefonun mobil verisi açık mı, kotası var mı?
   - Sunumdan önce bir ölçüm gönderip `GET /kutular`'da `kutu1`'in güncellendiğini gör.
4. **Sunum sırasında:** Panelden (ya da `/docs`'tan) `POST /simulator/baslat` ile `{"hiz": 60}` başlat. Elle tur: `POST /simulator/tur`, durdurmak: `POST /simulator/durdur`. 2 saat sonra kendiliğinden durur. Bilgisayardan çalıştırmak istersen (ikisini birden değil): `python simulator.py canli --hiz 60 --api https://api-production-c832bc00.up.railway.app --anahtar ANAHTAR`
5. **Sunumdan sonra:** Hızlandırılmış veri analizleri bozar. Temizle: panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis`.
