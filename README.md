# P13 – Akıllı Kampüs Atık Toplama API

> Taslak README. Tam doküman Aşama 11'de yazılacak.

## Hızlı başlangıç (web ve mobil)

API bulutta sürekli açık. Kurulum yapmadan doğrudan kullanabilirsin.

- **Adres:** https://api-production-c832bc00.up.railway.app
- **Deneme sayfası:** https://api-production-c832bc00.up.railway.app/docs. Bütün uç noktalar ve örnekler orada, "Try it out" ile denenebilir.
- **Okuma (`GET`) giriş gerektirmez:** `/kutular`, `/uyarilar`, `/rota`, `/rapor`, `/analiz/...`, `/kapilar`, `/yol-agi`, `/kampus-siniri`. Panel sadece veri gösteriyorsa giriş gerekmez.
- **Yazma işlemleri kullanıcı girişi ister.** `POST /giris` ile token alınır ve `Authorization: Bearer TOKEN` başlığıyla gönderilir. İki rol var: **yönetici** (her şey) ve **toplayıcı** (okuma ve "toplandı"). Hesabını **Oğuz'dan** (ya da bir yöneticiden) iste. Uygulama anahtarı artık yok (bkz. [Yetkiler](#5-yetkiler-kullanıcı-girişi-ve-esp32-anahtarı)).
- CORS açık, tarayıcıdan doğrudan istek atılabilir.
- Alanların ve cevapların ayrıntısı: [API Referansı](#api-referansı).
- **Yeni uç noktalar** (giriş, roller, ayarlar, "toplandı", simülatör) adım adım geliyor: [Yeni uç noktalar](#yeni-uç-noktalar-giriş-roller-toplama-ayarlar-simülatör-aşama-9c-taslak).

Kendi bilgisayarında sahte veriyle çalışmak istersen bir sonraki bölüme bak.

## API'yi kendi bilgisayarında çalıştırma

Bu bölüm web ve mobil paneli yapan arkadaşlar için. API'yi kendi bilgisayarında çalıştırıp sahte veriyle panel geliştirebilirsin. Komutlar proje klasöründe çalıştırılır.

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

Deneme sayfası: http://127.0.0.1:8000/docs

Canlı veri görmek istersen **ikinci bir terminalde** (aynı klasörde, `activate` yaptıktan sonra) simülatörü çalıştır:

```
python simulator.py canli
```

### 5. Yetkiler: kullanıcı girişi ve ESP32 anahtarı

- **Okuma (`GET`) herkese açık**, giriş gerekmez.
- **Yazma işlemleri kullanıcı girişi ister.** Kim neyi yapabilir: [Roller ve yetkiler](#roller-ve-yetkiler).
- **`POST /olcum`** ESP32 anahtarıyla (`X-API-Key` başlığı) ya da yönetici girişiyle yapılır.

**Kullanıcı girişi:**
- `POST /giris` ile kullanıcı adı ve şifre gönderilir, 7 gün geçerli bir token döner.
- Token her istekte `Authorization: Bearer TOKEN` başlığıyla gönderilir. Ayrıntılar: [Giriş ve token](#giriş-ve-token).
- **Yerelde ilk yönetici hesabı:**

  ```
  python kullanici.py olustur kullaniciadin --rol yonetici
  ```

  Komut rastgele bir şifre üretir ve **bir kez** ekrana yazar. Diğer hesaplar `POST /kullanicilar` ile (panelden) açılır. Şifre unutulursa: `python kullanici.py sifirla kullaniciadin`. Hesapları görmek için: `python kullanici.py liste`.
- `/docs` sayfasında önce `POST /giris`'i "Try it out" ile çalıştır. Dönen `token`'ı sağ üstteki **Authorize** → **HTTPBearer** kutusuna yapıştır.

**ESP32 anahtarı** (sadece `POST /olcum`): Mekatronik ekip (ESP32 koduna) ve simülatörü çalıştıran kişi kullanır.

| | Ortam değişkeni | Yerel dosya |
|---|---|---|
| ESP32 anahtarı | `ATIK_ESP32_ANAHTARI` | `api_anahtari_esp32.txt` |

- API ilk açılışta dosya yoksa rastgele bir anahtarla oluşturur. Ortam değişkeni varsa dosyadan önce gelir.
- Anahtarı görmek için: Windows'ta `type api_anahtari_esp32.txt`, Mac'te `cat api_anahtari_esp32.txt`. Değiştirmek için dosyanın içeriğini değiştir, API'yi yeniden başlatmak gerekmez.
- Eski anahtar dosyaları (`api_anahtari.txt`) varsa adı `api_anahtari_esp32.txt` yapılır. `api_anahtari_uygulama.txt` artık kullanılmıyor, silebilirsin.
- Dosyalar git'e girmez (`.gitignore`'da `api_anahtari*.txt`).
- Simülatör `--anahtar` verilmezse ESP32 anahtarını kendisi okur. Başka bir bilgisayardaki API'ye gönderiyorsan o API'nin ESP32 anahtarını ver: `python simulator.py canli --api http://192.168.1.50:8000 --anahtar ANAHTAR`
- `/docs`'ta `POST /olcum`'u anahtarla denemek için Authorize → **APIKeyHeader**.

**Bulutta:** ESP32 anahtarı Railway'de ortam değişkeni olarak durur. Bulutun kullanıcıları da yerelden ayrıdır (bkz. [Bulut](#bulut-railway)).

**Web/mobil uygulamada:**
- Uygulamada **anahtar yok**. Kullanıcı giriş ekranından girer, uygulama dönen token'ı kullanır.
- Token'ı mobilde güvenli depoda (iOS Keychain, Android Keystore / `flutter_secure_storage`, Expo `SecureStore`), webde `sessionStorage` ya da `localStorage`'da tut. Token koda, git'e ya da `.env`'e **konmaz**, her kullanıcının kendine aittir.
- `.env` sadece ortama göre değişen ayarlar içindir, örneğin API adresi. `.env` uygulamanın `.gitignore`'una eklenir. Repoya örnek bir `.env.example` konur:

  ```
  # .env.example (repoya girer). Adlara aracın istediği önek eklenir, ör. Vite'ta VITE_ATIK_API_ADRESI
  ATIK_API_ADRESI=https://api-production-c832bc00.up.railway.app
  ```

  ```
  # .gitignore
  .env
  .env.local
  ```

- `.env` değişkenleri araca göre okunur. Vite'ta değişken adı `VITE_` ile başlar, kodda `import.meta.env.VITE_ATIK_API_ADRESI`. Expo'da `EXPO_PUBLIC_` ile başlar. Flutter'da `--dart-define` ya da `flutter_dotenv` kullanılır.
- `401` gelirse token'ı sil ve giriş ekranına dön. `403` gelirse kullanıcının rolü o işlem için yetmiyordur.

Örnek (JavaScript, Vite):

```js
const API = import.meta.env.VITE_ATIK_API_ADRESI;

// Giriş
const cevap = await fetch(`${API}/giris`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ kullanici_adi: "ayse", sifre: girilenSifre }),
});
const { token, rol } = await cevap.json();
sessionStorage.setItem("token", token);

// Yetki isteyen bir istek
await fetch(`${API}/kutular/kutu3/toplandi`, {
  method: "POST",
  headers: { Authorization: `Bearer ${sessionStorage.getItem("token")}` },
});
```

### 6. Telefondan ve emülatörden bağlanma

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

**Mobil uygulamada HTTP izni:** Android 9 ve üstü, iOS da varsayılan olarak şifresiz `http://` bağlantıyı engeller. Geliştirme sırasında:
- Android: `AndroidManifest.xml` içinde `<application android:usesCleartextTraffic="true" ...>`
- iOS: `Info.plist` içinde `NSAppTransportSecurity` → `NSAllowsLocalNetworking` = `YES` (yerel ağ adresleri için)

**Bağlanamıyorsan:**
- Telefon ve bilgisayar **aynı Wi-Fi'da** mı? Mobil veriyle bağlanılamaz.
- API `--host 0.0.0.0` ile mi başlatıldı? Sadece `uvicorn main:app` dışarıdan erişime kapalıdır.
- Kampüs ve kafe Wi-Fi'ları cihazların birbirini görmesini engelleyebilir (istemci izolasyonu). O zaman telefonun hotspot'una bağlan.
- IP adresi ağ değişince değişir. Her seferinde tekrar bak.

## Bulut (Railway)

API bulutta sürekli açık. Herkes aynı canlı veriyi her yerden görür.

**Adres:** https://api-production-c832bc00.up.railway.app
**Deneme sayfası:** https://api-production-c832bc00.up.railway.app/docs

- Railway Hobby planı. Bölge EU West (Amsterdam), tek kopya, uyku modu kapalı.
- Veritabanı kalıcı diskte (`/data/atik.db`). Yeniden başlatma ve yeni dağıtım veriyi silmez.
- Bütün zamanlar İstanbul saatiyle yazılır. Bu, kodda sabit (`ayarlar.SAAT_DILIMI`), sunucunun saat dilimine bağlı değil.
- **ESP32 anahtarı** yerel anahtardan farklı: Railway panelinde servis → Variables → `ATIK_ESP32_ANAHTARI`. Mekatronik ekibe ve simülatörü çalıştıracak kişiye özelden ilet.
- **ESP32 anahtarını değiştirme:** Yeni anahtar terminale yazılmadan, örneğin Python ile üretilip Railway'e verilir:
  `python -c "import secrets;print(secrets.token_urlsafe(32),end='')" | railway variable set ATIK_ESP32_ANAHTARI --stdin`
  Railway servisi yeni değerle yeniden başlatır, birkaç saniye kesinti olur. Sonra yeni anahtarı ESP32 koduna yaz.
- **Kullanıcılar:** Bulutun kendi kullanıcıları var. İlk yönetici hesabı sunucuda açılır (aşağıdaki tabloda). Diğer hesapları yönetici panelden açar.
- `GET` istekleri giriş gerektirmez. Panel sadece veri okuyorsa giriş gerekmez.

### ESP32'den gönderme

```
POST https://api-production-c832bc00.up.railway.app/olcum
Content-Type: application/json
X-API-Key: ANAHTAR

{"kutu_id": "kutu1", "doluluk": 45.5}
```

- Bağlantı HTTPS (`WiFiClientSecure` + `HTTPClient`). Sertifika Let's Encrypt'ten. ESP32 koduna **ISRG Root X1** kök sertifikası gömülür (`setCACert`), 2035'e kadar geçerli.
- `setInsecure()` (sertifika kontrolü yok) sadece ilk denemede kullanılır.
- Bağlantı yolu: ESP32 → Wi-Fi → telefonun hotspot'u → 4G/5G → bulut.

### Yönetim (Railway CLI, proje sahibi)

Gerekenler: [Railway CLI](https://docs.railway.com/guides/cli), `railway login`, proje klasöründe bir kez `railway link` (proje `p13-atik`, servis `api`). Sunucuya bağlanan komutlar (`railway ssh`, `railway volume files`) için Railway'e eklenmiş bir SSH anahtarı gerekir: `ssh-keygen -t ed25519`, sonra `railway ssh keys add`.

| İş | Komut |
|---|---|
| Yeni sürüm yayınlama | Önce `git push`, sonra `railway redeploy --from-source --yes` (aşağıya bak) |
| Dağıtım durumu | `railway deployment list` |
| Loglar | `railway logs` |
| Bellek/CPU | `railway metrics` |
| İlk yönetici hesabı (şifre bir kez ekrana yazılır, kendi terminalinde çalıştır) | `railway ssh -- python kullanici.py olustur kullaniciadin --rol yonetici` |
| Unutulan şifre | `railway ssh -- python kullanici.py sifirla kullaniciadin` |
| Bulutta 14 günlük sanal veri üretme | `railway ssh -- python simulator.py gecmis` |
| Yerelden buluta canlı simülatör | `python simulator.py canli --api https://api-production-c832bc00.up.railway.app --anahtar ANAHTAR` |
| Yedekleri listeleme | `railway volume files --volume api-volume list yedek` |
| Yedek indirme | `railway volume files --volume api-volume download yedek/atik-2026-12-20.db atik-yedek.db` |

**Yeni sürüm yayınlama (elle):** Otomatik dağıtım **kapalı**. GitHub'a push yapmak buluttaki API'yi değiştirmez.
1. Değişikliği commit'le ve `git push` yap.
2. `railway redeploy --from-source --yes`: Railway, GitHub'daki master'ın **son commit'ini** alıp derler ve yayınlar. Birkaç saniye kesinti olur. Veri kalıcı diskte olduğu için silinmez.
3. `railway deployment list` ile durumun `SUCCESS` olduğuna bak, sonra `/docs`'u aç.

Kod yerel klasörden değil GitHub'dan alınır. Bu yüzden git'te olmayan dosyalar (`atik.db`, `api_anahtari*.txt`, `yedek/`, `venv/`) buluta **gitmez**. Bunun için `railway up` **kullanma**: o komut yerel klasörü yükler.

- `gecmis`, sunucunun içinde çalışır, çünkü geçmiş tarihli veriyi doğrudan veritabanına yazar. `POST /olcum` zaman kabul etmez. Sanal kutuların eski ölçümlerini silip yeniden üretir, gerçek kutuya (`kutu1`) dokunmaz.
- Canlı simülatör bulutta sürekli **çalıştırılmaz**. Veri güncel olmalıysa (sunum, rapor) `gecmis` yeniden çalıştırılır.
- **Yedek:** API her gün 03:00'ten (İstanbul) sonra veritabanının bir kopyasını `/data/yedek/atik-YYYY-MM-DD.db` dosyasına yazar. Son 7 kopya tutulur. Yedekler aynı diskte durur. Önemli günlerden önce birini bilgisayarına indir.
- Windows'ta Git Bash kullanıyorsan `/data` gibi yollar içeren Railway komutlarından önce `export MSYS_NO_PATHCONV=1` yaz. Yoksa Git Bash yolu Windows yoluna çevirir. PowerShell'de sorun yok.

### Sunumdan önce yapılacaklar

1. **Birkaç saat önce:** Bulutta sanal veriyi yenile: panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis`. Sonra `/kutular` ve `/rapor`'u kontrol et.
2. **Sunum günü yeni sürüm yayınlama** (`railway redeploy`). Her yayın kısa bir kesinti demek. Son değişiklikleri bir gün önce yayınla ve dene. Push yapmak buluttaki API'yi etkilemez.
3. **Telefon hotspot'u ve ESP32:**
   - ESP32 sadece **2,4 GHz** Wi-Fi'a bağlanır. iPhone'da Kişisel Erişim Noktası → "Uyumluluğu En Üst Düzeye Çıkar" açık olmalı. Android'de hotspot bandı 2,4 GHz seçilmeli.
   - ESP32'deki ağ adı ve şifre hotspot'la aynı mı? Telefonun mobil verisi açık mı, kotası var mı?
   - Sunumdan önce bir ölçüm gönderip `GET /kutular`'da `kutu1`'in güncellendiğini gör.
4. **Sunum sırasında:** Panelden (ya da `/docs`'tan) `POST /simulator/baslat` ile `{"hiz": 60}` başlat. Elle tur: `POST /simulator/tur`, durdurmak: `POST /simulator/durdur`. 2 saat sonra kendiliğinden durur. Bilgisayardan çalıştırmak istersen (ikisini birden değil):
   `python simulator.py canli --hiz 60 --api https://api-production-c832bc00.up.railway.app --anahtar ANAHTAR`
   - `t` + Enter ile elle tur. Turu sadece elle yapmak istersen sona `--otomatik-tur kapali` ekle.
5. **Sunumdan sonra:** Hızlandırılmış veri analizleri bozar. Temizle: panelden `POST /simulator/gecmis` ya da `railway ssh -- python simulator.py gecmis`

## Yeni uç noktalar: giriş, roller, toplama, ayarlar, simülatör (Aşama 9c, taslak)

> **Durum: taslak.** Bu bölüm, kod yazılmadan önce web/mobil ekip çalışmaya başlayabilsin diye hazırlandı. Uç noktalar adım adım yayınlanacak. Bir uç nokta yayınlanınca aşağıdaki tabloda "yayında" olur. Ayrıntılarda küçük değişiklik olursa burada güncellenir.

| Adım | Kapsam | Durum |
|---|---|---|
| 1 | Ayarlar (`/ayarlar`) | **yayında** |
| 2 | Giriş ve roller (`/giris`, `/ben`, `/kullanicilar`). **Uygulama anahtarı kaldırılır.** | **yayında** |
| 3 | Kutu düzenleme, pasif yapma | **yayında** |
| 4 | "Toplandı" butonu, `/toplamalar` | **yayında** |
| 5 | Simülatör yönetimi (`/simulator`) | hazır (yerelde test edildi, yayın bekliyor) |

### Roller ve yetkiler

İki rol var: **yönetici** (her şey) ve **toplayıcı** (okuma ve "toplandı"). Hesapları yönetici panelden açar.

| İşlem | Kim |
|---|---|
| Mevcut bütün `GET`'ler (`/kutular`, `/uyarilar`, `/rota`, `/rapor`, `/analiz/...`, `/kapilar`, `/yol-agi`, `/kampus-siniri`, `/kutular/{id}/gecmis`) ve `GET /ayarlar` | Herkes, giriş gerekmez |
| `POST /kutular/{id}/toplandi` | Yönetici, toplayıcı |
| `GET /ben`, `PUT /ben/sifre`, `POST /cikis` | Giriş yapan herkes |
| Kutu ekleme, düzenleme, pasif yapma ve geri açma; kapı taşıma; `PUT /ayarlar`; `/kullanicilar`; `GET /toplamalar`; `/simulator/...` | Sadece yönetici |
| `POST /olcum` | ESP32 anahtarı (`X-API-Key`) ya da yönetici |

**Uygulama anahtarı kaldırıldı.** Uygulama yazma işlemlerini token ile yapar. ESP32 anahtarı aynen kaldı.

### Giriş ve token

```
POST /giris
Content-Type: application/json

{"kullanici_adi": "ayse", "sifre": "..."}
```

Cevap (200):

```json
{"token": "q3Zt...", "token_turu": "Bearer", "kullanici_adi": "ayse", "rol": "toplayici", "bitis": "2026-12-28T14:05:00"}
```

- Token **7 gün** geçerli. Her istekte başlıkta gönderilir: `Authorization: Bearer q3Zt...`
- Token'ı mobilde güvenli depoda (iOS Keychain, Android Keystore / `flutter_secure_storage`, Expo `SecureStore`), webde `sessionStorage` ya da `localStorage`'da tut. Git'e ya da `.env`'e **konmaz**, her kullanıcının kendi token'ıdır.
- Çıkış yapınca, şifre değişince, yönetici rolü değiştirince ya da hesabı pasif yapınca token hemen geçersiz olur.
- `401` gelirse token'ı sil ve giriş ekranına dön.

| Uç nokta | Gövde | Cevap |
|---|---|---|
| `POST /giris` | `kullanici_adi`, `sifre` | 200 (yukarıda). Hatalı → 401 `{"detail":"Kullanıcı adı veya şifre hatalı"}`. Aynı kullanıcı adıyla art arda 5 hatalı deneme → 429, 60 sn beklenir (`Retry-After` başlığı). |
| `POST /cikis` | – | 204 |
| `GET /ben` | – | `{"kullanici_adi":"ayse","rol":"toplayici","aktif":true,"olusturma":"..."}` |
| `PUT /ben/sifre` | `eski_sifre`, `yeni_sifre` (en az 8 karakter) | 204. Diğer cihazlardaki oturumlar kapanır. Eski şifre yanlış → 401. |

**Kullanıcı yönetimi (yönetici):**

| Uç nokta | Gövde | Cevap |
|---|---|---|
| `GET /kullanicilar` | – | `[{"kullanici_adi","rol","aktif","olusturma"}, ...]` |
| `POST /kullanicilar` | `kullanici_adi` (3–30 karakter: küçük harf, rakam, `_` `.` `-`), `sifre` (en az 8), `rol` (`yonetici` / `toplayici`) | 201, kullanıcı. Aynı ad varsa 409. |
| `PUT /kullanicilar/{kullanici_adi}` | Hepsi isteğe bağlı: `rol`, `aktif` (true/false), `sifre` (sıfırlama) | 200, kullanıcı. O kullanıcının oturumları kapanır. Son aktif yöneticiyi pasif yapmak ya da toplayıcıya çevirmek → 409. |

Kullanıcılar silinmez, pasif yapılır. Böylece kimin hangi toplamayı bildirdiği kayıtta kalır.

**Hata kodları (giriş isteyen bütün uç noktalar):**
- 401 `{"detail":"Giriş gerekli"}`: token yok, geçersiz ya da süresi dolmuş.
- 403 `{"detail":"Bu işlem için yönetici yetkisi gerekli"}`: toplayıcı, yönetici işlemi denedi.

### Ayarlar

`GET /ayarlar` (giriş gerekmez):

```json
{"esik": 70, "tur_saatleri": [8, 16], "toplama_eslesme_dk": 15, "guncelleme": "2026-12-21T10:00:00", "guncelleyen": "oguz"}
```

`PUT /ayarlar` (yönetici). Gövdedeki alanların hepsi isteğe bağlı, sadece gönderilen değişir. Boş gövde → 422.



| Alan | Kural |
|---|---|
| `esik` | Tam sayı, 1–100. Doluluk bu değer ve üstündeyse kutu `toplanmalı`. |
| `tur_saatleri` | 1–6 farklı saat, her biri 0–23 (ör. `[8, 12, 16]`). Sıralanarak kaydedilir. |
| `toplama_eslesme_dk` | Tam sayı, 1–120. "Toplandı" butonu ile sensör düşüşünün tek toplama sayılacağı süre (önce ya da sonra). |

Değişiklik hemen geçerli olur: durumlar, uyarılar, rota, simülatör. **Rapor güncel ayarlarla hesaplanır**, yani eski turlar da yeni eşik ve tur saatlerine göre yeniden kurulur. Raporda bu not ayrıca yazar.

### Kutu düzenleme ve pasif yapma

**Kutu türleri** (sabit liste): `genel`, `geri_donusum`, `organik`, `cam_metal`. Başka bir değer gönderilirse 422. Mevcut kutular `genel`.

| Uç nokta | Gövde | Cevap |
|---|---|---|
| `POST /kutular` | Aynı. `tur` artık listeden biri olmalı. | 201 |
| `PUT /kutular/{kutu_id}` | Hepsi isteğe bağlı: `ad`, `tur`, `enlem` + `boylam` (konum değişecekse ikisi birlikte) | 200, kutu ve `en_yakin_yol`. Boş gövde ya da tek başına `enlem`/`boylam` → 422. Konum kuralları aynı. |
| `DELETE /kutular/{kutu_id}` | – | 200, kutu (`aktif: false`, `pasif_zamani`). Zaten pasifse 409. |
| `POST /kutular/{kutu_id}/aktif` | – | 200, pasif kutuyu geri açar. Zaten aktifse 409. |

**Pasif kutu** silinmez:
- `/kutular`, `/uyarilar`, `/rota` ve simülatörde görünmez.
- `GET /kutular?pasif=true` ile pasifler de listelenir.
- Geçmişi (`/kutular/{id}/gecmis`), dolum hızı sıralaması (`aktif: false` ile) ve rapordaki ölçüm, toplama ve taşmaları kalır. Rapordaki turlarda sadece pasif yapılmadan önceki turlarda hesaba katılır.
- Geri açılınca (`/aktif`) `pasif_zamani` silinir. Rapor geçmiş kaydı tutmadığı için kutu o andan sonra bütün turlarda sayılır (pasif kaldığı aralık dahil).
- Simülatör `gecmis` pasif sanal kutulara veri üretmez (eski sanal verileri yine silinir). `canli` pasif kutuları atlar, çalışırken pasif yapılan kutuyu da bırakır.
- Pasif kutuya ölçüm (`POST /olcum`) ya da "toplandı" gelirse 409 `{"detail":"Kutu pasif"}`.

`GET /kutular` cevabında her kutuya yeni alanlar eklenir:

```json
{"kutu_id":"kutu3", "...": "...", "aktif": true, "pasif_zamani": null,
 "son_toplama": {"zaman": "2026-12-21T08:12:00", "durum": "dogrulandi"}}
```

`son_toplama`: Son 24 saatteki en son toplama, yoksa `null`. Kutunun `durum` alanı (`toplanmalı` / `normal` / `veri yok`) yine sadece sensörden hesaplanır. Butona basılınca sensör yeni bir ölçüm gönderene kadar durum değişmez. Panel bu arada `son_toplama` ile "toplandı" işareti gösterebilir.

### "Toplandı" butonu

```
POST /kutular/kutu3/toplandi
Authorization: Bearer ...
```

**Yetki:** toplayıcı ya da yönetici. Gövde yok. Cevap (201):

```json
{"bildirim_id": 12, "kutu_id": "kutu3", "zaman": "2026-12-21T08:10:40", "kullanici_adi": "ayse",
 "simulator_bosaltti": true, "toplama": {"zaman": "2026-12-21T08:10:40", "durum": "dogrulandi"}}
```

**Eşleştirme kuralı:**
- Sensör düşüşü, art arda iki ölçüm arasında en az 50 puan düşüştür.
- Butona basılması ile sensör düşüşü aynı kutuda, `toplama_eslesme_dk` (varsayılan 15 dk) içinde olursa (önce ya da sonra) **tek toplama** sayılır.

| Durum | Anlamı |
|---|---|
| `dogrulandi` | Hem sensör düşüşü hem buton var |
| `sensor` | Sensörle algılandı, butona basılmadı |
| `dogrulanmadi` | Butona basıldı, sensör düşüş görmedi |

- Aynı kutuya pencere içinde birden çok basılırsa (ör. iki toplayıcı) tek toplama sayılır, basanların hepsi listelenir.
- Durum sonradan değişebilir: butona basıldıktan sonra sensör düşüşü gelirse `dogrulanmadi` → `dogrulandi` olur. Panel bunu düzenli sorarak görür.
- `toplama`: Basıştan hemen sonraki durum (sensör düşüşü az önce geldiyse `dogrulandi`, yoksa `dogrulanmadi`). Kalıcı durum için `GET /toplamalar` ya da `/kutular`'daki `son_toplama`.
- Hatalar: giriş yok `401`, kutu yok `404`, kutu pasif `409` `{"detail":"Kutu pasif"}`.
- **Sanal kutular:** Panelden başlatılan canlı simülasyon açıksa butona basılınca o kutu hemen boşaltılır (`simulator_bosaltti: true`) ve toplama `dogrulandi` olur. Simülasyon kapalıysa sadece kayıt tutulur. (Panelden simülasyon 5. adımda gelir; o zamana kadar `simulator_bosaltti` her zaman `false`.)
- Rapordaki toplama sayısı bu birleşik listeden gelir. Hiçbir toplama iki kez sayılmaz.

`GET /toplamalar?gun=1&durum=&kutu_id=` (yönetici). `gun`: 1–365, varsayılan 1. `durum` ve `kutu_id` isteğe bağlı (`ozet` de bu süzgece göre sayılır). Pasif kutuların toplamaları da gelir. En yeni toplama önce gelir. Hatalar: `401`, `403` (toplayıcı), `404` kutu yok, `422` `gun`/`durum` hatalı.

```json
{"gun": 1, "eslesme_dk": 15,
 "ozet": {"toplam": 5, "dogrulandi": 3, "sensor": 1, "dogrulanmadi": 1},
 "toplamalar": [
   {"kutu_id": "kutu3", "zaman": "2026-12-21T08:11:00", "durum": "dogrulandi",
    "sensor": {"once": {"doluluk": 87.0, "zaman": "2026-12-21T08:10:00"}, "sonra": {"doluluk": 2.1, "zaman": "2026-12-21T08:11:00"}},
    "butonlar": [{"bildirim_id": 12, "zaman": "2026-12-21T08:10:40", "kullanici_adi": "ayse"}]}
 ]}
```

`zaman`: sensör düşüşü varsa düşüşten sonraki ölçümün zamanı, yoksa ilk butonun zamanı. `sensor` alanı sadece buton olan kayıtlarda `null`, `butonlar` alanı sadece sensör olan kayıtlarda boş liste.

### Simülatör yönetimi (yönetici)

| Uç nokta | Gövde | Cevap |
|---|---|---|
| `GET /simulator` | – | Durum (aşağıda). Toplayıcı 403, girişsiz 401 (bütün `/simulator` uç noktaları gibi). |
| `POST /simulator/baslat` | İsteğe bağlı: `hiz` (1–120, varsayılan 1; sunum için 60), `otomatik_tur` (varsayılan true). Gövdesiz de olur. | 200, durum. Zaten çalışıyorsa 409, `hiz` aralık dışında 422. |
| `POST /simulator/durdur` | – | 200, durum (çalışmıyorsa da 200) |
| `POST /simulator/tur` | – | 200, `{"toplanan": [{"kutu_id","once","sonra"}]}`: eşik ve üstü sanal kutuları hemen boşaltır. Simülasyon çalışmıyorsa 409. |
| `POST /simulator/gecmis` | – | 200, `{"silinen","yazilan","toplama","tasma","kutu_sayisi","pasif_atlanan","baslangic","bitis","durdurulan_canli"}`: sanal kutuların verisini silip son 14 günü yeniden üretir. Gerçek kutuya dokunmaz. Canlı simülasyon açıksa önce durdurulur. Birkaç saniye sürebilir. |

Durum:

```json
{"calisiyor": true, "hiz": 60, "otomatik_tur": true, "aralik_sn": 5,
 "baslangic": "2026-12-28T14:00:00", "sim_saati": "2026-12-29T02:00:00", "otomatik_durma": "2026-12-28T16:00:00",
 "kutular": {"kutu2": 33.1, "kutu3": 67.6, "...": "..."}}
```

Çalışmıyorken `calisiyor: false`, diğer alanlar `null`, `kutular` boş. `kutular`: simülasyondaki sanal kutuların anlık dolulukları. `aralik_sn`: ölçüm yazma aralığı (hız 1'de 60 sn, hızlıda 5 sn). `otomatik_durma`: hız 1'de `null`.

- Simülasyon API'nin içinde çalışır, kimsenin bilgisayarı açık kalmak zorunda değil. API yeniden başlarsa (yeni sürüm yayını dahil) durur.
- Sadece **aktif sanal kutular** dolar. Gerçek kutuya (`kutu1`) hiç yazmaz. Çalışırken pasif yapılan kutu bırakılır, geri açılan ya da yeni eklenen sanal kutu bir sonraki adımda katılır.
- Otomatik turlar ayarlardaki tur saatlerinde simülasyon saatine göre yapılır; eşik de ayarlardan okunur.
- Çalışırken sanal kutuya "toplandı" basılırsa kutu hemen boşaltılır (`simulator_bosaltti: true`). Kutu en az 50 puan doluysa (sensör düşüşü sayılır) toplama `dogrulandi` olur.
- Panelden simülasyon açıkken bilgisayardan `simulator.py canli` **çalıştırma**: ikisi aynı kutulara yazar.
- `hiz` 1'den büyükse (gösterim) 2 saat sonra kendiliğinden durur (`otomatik_durma`). `hiz: 1` durdurulana kadar çalışır.
- Hızlı simülasyon verisi analizleri bozar. **Gösterimden sonra `POST /simulator/gecmis`** ile veriyi yenile.

### Panel ne sıklıkla sormalı (öneri)

Anlık bildirim (WebSocket/SSE) yok, panel düzenli aralıklarla sorar.

| Uç nokta | Aralık |
|---|---|
| `/kutular`, `/uyarilar` | 30 sn (ESP32 60 sn'de bir ölçüm gönderir). Canlı simülasyon açıkken 5 sn. |
| `/toplamalar` | 30 sn (yönetici sayfası açıkken) |
| `/simulator` | 5 sn (yönetici sayfası açıkken) |
| `/rota` | Kullanıcı isteyince ya da en sık 60 sn'de bir. Hesaplaması 0,5–1 sn sürer. |
| `/rapor` | Sadece kullanıcı isteyince (~2 sn sürer) |
| `/ayarlar`, `/kapilar`, `/yol-agi`, `/kampus-siniri` | Sayfa açılınca bir kez |

Sekme arka plandayken ya da uygulama kapalıyken sormayı durdurun.


## API Referansı

Bu bölüm web/mobil paneli yapanlar için. Örnek cevaplar 6 Aralık 2026'da veritabanındaki gerçek veriden alındı. Sayılar ve tarihler zamanla değişir, ama alanlar ve yapı aynı kalır.

### Giriş

**Adres:**
- **Ana adres (bulut):** `https://api-production-c832bc00.up.railway.app` (bkz. [Bulut](#bulut-railway)).
- **Geliştirme için (yerel):** `http://127.0.0.1:8000`. API'yi kendi bilgisayarında çalıştırıyorsan bunu kullan (bkz. [API'yi kendi bilgisayarında çalıştırma](#apiyi-kendi-bilgisayarında-çalıştırma)). Başka bir cihazdan bağlanıyorsan `127.0.0.1` yerine API'nin çalıştığı bilgisayarın IP adresini yaz (bkz. [Telefondan ve emülatörden bağlanma](#6-telefondan-ve-emülatörden-bağlanma)).
- Aşağıdaki örneklerde yerel adres yazıyor. Bulutta kullanırken başını ana adresle değiştir, yollar aynı.

CORS açık.

**Yetkiler:** `GET`'ler açıktır. Yazma işlemleri kullanıcı girişi (`Authorization: Bearer TOKEN`) ister. `POST /olcum` ESP32 anahtarıyla (`X-API-Key`) ya da yönetici girişiyle yapılır (bkz. [Yetkiler](#5-yetkiler-kullanıcı-girişi-ve-esp32-anahtarı), [Roller ve yetkiler](#roller-ve-yetkiler)).

**Deneme sayfası:** `https://api-production-c832bc00.up.railway.app/docs` (yerelde `http://127.0.0.1:8000/docs`). Her uç noktayı orada "Try it out" ile deneyebilirsin.

**Kutu durumları:** Durum, her kutunun **en son** ölçümüne göre belirlenir.

| Durum | Anlamı |
|---|---|
| `toplanmalı` | Doluluk **eşik (varsayılan %70) veya üstü**. Toplayıcılar uyarılır. |
| `normal` | Doluluk eşiğin altında. |
| `veri yok` | Kutudan henüz hiç ölçüm gelmedi. |

Not: Tam eşik değeri de `toplanmalı` sayılır. Eşik ve tur saatleri veritabanındaki ayarlardadır, yönetici değiştirebilir (`GET`/`PUT /ayarlar`). Aşağıdaki örneklerde varsayılan %70 kullanıldı.

**Kutular:** `kutu1` gerçek kutudur (`gercek: 1`). `kutu2`–`kutu10` sanal kutulardır (`gercek: 0`), verileri simülasyondur.

**Konum kuralları:**
- **Kampüs sınırı** `kampus_siniri.geojson` dosyasında (OpenStreetMap'ten alındı). Sadece kutuların konum kontrolü için kullanılır.
- **Yollar** `kampus_yollari.geojson` dosyasında. Her yolun bir numarası var (`yol_no`, `ad`: `"Yol 7"` gibi). Hata mesajlarında yollar bu numarayla anılır.
- **Kutu** konumu kampüs sınırının içinde (sınırın tam üstü içeride sayılır) ve en yakın yola en fazla **30 m** uzakta olmalı.
- **Kapılar:** Toplama aracı kapıdan girer, kutuları toplar, aynı kapıdan çıkar (depo yerine). İki kapı var: `kapiA` ve `kapiB`. Kapılar sınır kontrolünden muaf, ama yol ağının üzerinde olmalı (en yakın yola en fazla **3 m**).
- İki dosya değişince API yeniden başlatmadan yeni hâli kullanılır. API açılırken ve dosya değişince, kurallara uymayan kayıtlı kutu ve kapılar için terminale uyarı yazılır.

**Koordinat sırası (dikkat, iki farklı sıra var):**

Koordinatlar ondalık derecedir: `enlem` 40.95 civarında, `boylam` 29.39 civarında.

| Nerede | Sıra | Örnek |
|---|---|---|
| API'nin kendi alanları (`enlem`, `boylam`) | Adlı alanlar | `{"enlem": 40.951631, "boylam": 29.393178}` |
| API'nin döndürdüğü çizgiler (`GET /yol-agi` ve rota çizgileri) | **`[enlem, boylam]`** | `[40.951631, 29.393178]` |
| GeoJSON: `GET /kampus-siniri`, `kampus_siniri.geojson`, `kampus_yollari.geojson` | **`[boylam, enlem]`** | `[29.393178, 40.951631]` |

GeoJSON standardı `[boylam, enlem]` sırasını kullanır; dosyalar geojson.io ile düzenlenebilsin diye o sıra korunur. API'nin kendi çizgileri ise Leaflet gibi harita kütüphanelerinin beklediği `[enlem, boylam]` sırasıyla döner. Harita kütüphanesine GeoJSON veriyorsan GeoJSON katmanı olarak ver (sırayı kütüphane çözer). Çizgi veriyorsan `[enlem, boylam]` listesini doğrudan kullanabilirsin. İkisini karıştırırsan noktalar haritada yanlış yere (Suudi Arabistan civarına) düşer.

**Zaman:**
- Format: `YYYY-MM-DDTHH:MM:SS`, örneğin `2026-12-06T18:00:00`. İstanbul saati (`Europe/Istanbul`), saat dilimi bilgisi yok. API nerede çalışırsa çalışsın aynı.
- Ölçümün zamanını **sunucu** yazar. Ölçüm gönderirken zaman gönderilmez, gönderilirse yok sayılır.
- Tarih parametrelerinde sadece tarih (`2026-12-06`) de verilebilir, o günün 00:00'ı olarak alınır.
- Saat dilimli bir tarih verilirse (örneğin sonu `Z` ile biten), İstanbul saatine çevrilir.

**Dolum hızı:** Bir kutunun saatte kaç yüzde puan dolduğunu gösterir (birim: puan/saat). Art arda gelen iki ölçüm arasındaki artıştan hesaplanır. Şu durumlar hesaba **katılmaz**:
- **Toplama düşüşleri:** Doluluk iki ölçüm arasında en az 50 puan düştüyse bu bir toplamadır, dolum sayılmaz.
- **%100'de bekleme:** Kutu doluyken artış ölçülemez. Bu yüzden taşma dönemlerinde hız biraz düşük çıkar.
- **2 saatten uzun kesintiler:** İki ölçüm arası 2 saatten uzunsa, aradaki artışın hangi saate ait olduğu belli değildir.
- **Aynı saniyedeki iki ölçüm.**

**Ortalamalar:** Önce her kutunun kendi ortalaması alınır, sonra kutular arasında ortalama yapılır. Böylece sık ölçüm gönderen bir kutu sonucu tek başına belirlemez.

**Hata cevapları:**
- `401`: Giriş yok, token geçersiz ya da süresi dolmuş: `{"detail":"Giriş gerekli"}`. `POST /olcum`'da ne ESP32 anahtarı ne yönetici girişi var: `{"detail":"ESP32 anahtarı (X-API-Key) ya da yönetici girişi gerekli"}`. Yetki kontrolü gövde kontrolünden önce yapılır.
- `403`: Giriş var ama rol yetmiyor: `{"detail":"Bu işlem için yönetici yetkisi gerekli"}`.
- `404`, `409` ve `422` (bizim kontrolümüz): `{"detail": "açıklama"}`
- `503`: Kampüs sınırı veya yol dosyası yok ya da bozuk. Sadece konum kullanan uç noktalarda (kutu ekleme/taşıma, kapılar, kampüs sınırı, yol ağı) döner, örneğin `{"detail":"Konum verisi kullanılamıyor: kampus_siniri.geojson bulunamadı"}`.
- `422` (parametre veya gövde biçimi hatalı): `detail` bir listedir. Her elemanda hatalı alanın yeri (`loc`) ve mesajı (`msg`) bulunur. Örnek:

```json
{"detail":[{"type":"less_than_equal","loc":["body","doluluk"],"msg":"Input should be less than or equal to 100","input":150,"ctx":{"le":100.0}}]}
```

---

### GET /

API'nin çalışıp çalışmadığını kontrol eder.

**Parametreler:** Yok.

**Örnek istek:** `GET http://127.0.0.1:8000/`

**Örnek cevap (200):**

```json
{"durum":"çalışıyor"}
```

**Hata kodları:** Yok.

---

### POST /olcum

**Yetki:** ESP32 anahtarı (`X-API-Key`) ya da yönetici girişi.

Bir kutunun doluluk ölçümünü kaydeder. ESP32 (ve simülatör) bunu kullanır. Zamanı sunucu yazar.

**Gövde (JSON):**

| Alan | Zorunlu | Değer |
|---|---|---|
| `kutu_id` | Evet | Var olan bir kutu, örneğin `"kutu1"` |
| `doluluk` | Evet | 0 ile 100 arasında sayı (ondalık olabilir) |

Gövdede başka alan (örneğin `zaman`) gönderilirse yok sayılır.

**Örnek istek:**

```
POST http://127.0.0.1:8000/olcum
Content-Type: application/json
X-API-Key: ANAHTAR

{"kutu_id": "kutu1", "doluluk": 45.5}
```

**Örnek cevap (201):** Kaydedilen ölçüm döner.

```json
{"id":19950,"kutu_id":"kutu1","doluluk":45.5,"zaman":"2026-12-06T19:49:50"}
```

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `401` | ESP32 anahtarı yanlış ya da yok, yönetici girişi de yok |
| `403` | Token var ama kullanıcı yönetici değil |
| `404` | Kutu yok: `{"detail":"Kutu bulunamadı"}` |
| `409` | Kutu pasif: `{"detail":"Kutu pasif"}` |
| `422` | `doluluk` 0'dan küçük ya da 100'den büyük, sayı değil ya da hiç yok. `kutu_id` eksik. JSON bozuk. |

---

### GET /kutular

Aktif kutuları son ölçümleri ve durumlarıyla birlikte listeler. Harita ve ana ekran için kullanılır. Kutular numara sırasıyla gelir (`kutu1`, `kutu2`, …, `kutu10`).

**Parametreler:** `pasif` (isteğe bağlı, varsayılan `false`): `true` ise pasif kutular da gelir (ör. yönetici ekranında geri açmak için).

**Örnek istek:** `GET http://127.0.0.1:8000/kutular`

**Örnek cevap (200):** 10 kutudan 2'si gösteriliyor.

```json
[
  {"kutu_id":"kutu1","ad":"Kutu 1","tur":"genel","enlem":40.951911,"boylam":29.390627,"gercek":1,"aktif":true,"pasif_zamani":null,"doluluk":null,"zaman":null,"durum":"veri yok","son_toplama":null},
  {"kutu_id":"kutu6","ad":"Sanal Kutu 6","tur":"genel","enlem":40.953426,"boylam":29.392003,"gercek":0,"aktif":true,"pasif_zamani":null,"doluluk":70.8,"zaman":"2026-12-06T18:00:00","durum":"toplanmalı","son_toplama":{"zaman":"2026-12-06T08:10:00","durum":"sensor"}}
]
```

| Alan | Anlamı |
|---|---|
| `kutu_id`, `ad` | Kutunun kimliği ve adı |
| `tur` | Atık türü: `genel`, `geri_donusum`, `organik` ya da `cam_metal` |
| `enlem`, `boylam` | Konum (kampüs içinde, yol kenarında). |
| `gercek` | `1` gerçek kutu, `0` sanal kutu |
| `son_toplama` | Son 24 saatteki en son toplama `{"zaman","durum"}` (`dogrulandi` / `sensor` / `dogrulanmadi`), yoksa `null`. Bkz. ["Toplandı" butonu](#toplandı-butonu) |
| `aktif`, `pasif_zamani` | Kutu kullanımda mı; pasifse ne zaman pasif yapıldığı (yoksa `null`). Bkz. [Kutu düzenleme ve pasif yapma](#kutu-düzenleme-ve-pasif-yapma) |
| `doluluk`, `zaman` | Son ölçüm. Ölçüm yoksa `null`. |
| `durum` | `toplanmalı`, `normal` ya da `veri yok` |

**Hata kodları:** Yok.

---

### GET /uyarilar

Sadece `toplanmalı` durumundaki kutuları (son ölçümü eşik veya üstü) listeler. Alanlar `/kutular` ile aynıdır. Uyarı yoksa boş liste (`[]`) döner.

**Parametreler:** Yok.

**Örnek istek:** `GET http://127.0.0.1:8000/uyarilar`

**Örnek cevap (200):**

```json
[{"kutu_id":"kutu6","ad":"Sanal Kutu 6","tur":"genel","enlem":40.953426,"boylam":29.392003,"gercek":0,"doluluk":70.8,"zaman":"2026-12-06T18:00:00","durum":"toplanmalı"}]
```

**Hata kodları:** Yok.

---

### GET /kutular/{kutu_id}/gecmis

Bir kutunun belirli bir zaman aralığındaki ölçümlerini, eskiden yeniye sıralı olarak döner. Doluluk grafiği için kullanılır.

**Parametreler:**

| Ad | Yer | Zorunlu | Varsayılan | Değer |
|---|---|---|---|---|
| `kutu_id` | Adres | Evet | – | Var olan bir kutu |
| `baslangic` | Sorgu | Hayır | `bitis`'ten 24 saat önce | Tarih-saat, örneğin `2026-12-06T14:00:00` |
| `bitis` | Sorgu | Hayır | Şu an | Tarih-saat |

`baslangic` ve `bitis` aralığa dahildir.

**Örnek istek:** `GET http://127.0.0.1:8000/kutular/kutu6/gecmis?baslangic=2026-12-06T14:00:00&bitis=2026-12-06T18:00:00`

**Örnek cevap (200):**

```json
{"kutu_id":"kutu6","baslangic":"2026-12-06T14:00:00","bitis":"2026-12-06T18:00:00","olcum_sayisi":5,"olcumler":[{"id":18551,"doluluk":62.7,"zaman":"2026-12-06T14:00:00"},{"id":18552,"doluluk":65.7,"zaman":"2026-12-06T15:00:00"},{"id":18553,"doluluk":66.9,"zaman":"2026-12-06T16:00:00"},{"id":18554,"doluluk":69.0,"zaman":"2026-12-06T17:00:00"},{"id":18555,"doluluk":70.8,"zaman":"2026-12-06T18:00:00"}]}
```

Aralıkta ölçüm yoksa `olcum_sayisi` 0 ve `olcumler` boş liste olur.

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `404` | Kutu yok: `{"detail":"Kutu bulunamadı"}` |
| `422` | `baslangic`, `bitis`'ten sonra: `{"detail":"baslangic, bitis'ten sonra olamaz"}` |
| `422` | Tarih biçimi hatalı (örneğin `baslangic=dun`) |

---

### GET /analiz/saatlik

Saatlere göre ortalama doluluk ve ortalama dolum hızını döner. Atık oluşum örüntüsünü (öğlen hızlı, gece yavaş) görmek için kullanılır.

**Parametreler:**

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `tur` | Hayır | `profil` | `profil`: günün her saati (0–23) için, tüm günlerin ortalaması. `seri`: her takvim saati için ayrı değer (örneğin `2026-12-06T13:00`). |
| `kutu_id` | Hayır | Yok (tüm kutular) | Var olan bir kutu. Verilirse sadece o kutu hesaplanır. |
| `gun` | Hayır | `14` | Son kaç güne bakılacağı, 1–365 arası tam sayı |

**Örnek istek:** `GET http://127.0.0.1:8000/analiz/saatlik?tur=profil&gun=14`

**Örnek cevap (200):** 24 saatten 3'ü gösteriliyor.

```json
{"donem":"saatlik","tur":"profil","gun":14,"kutu_id":null,"dolum_hizi_birimi":"puan/saat","veriler":[
  {"saat":3,"ortalama_doluluk":45.94,"ortalama_dolum_hizi":0.3,"kutu_sayisi":9},
  {"saat":12,"ortalama_doluluk":42.82,"ortalama_dolum_hizi":5.87,"kutu_sayisi":9},
  {"saat":20,"ortalama_doluluk":40.03,"ortalama_dolum_hizi":1.49,"kutu_sayisi":9}
]}
```

**`tur=seri` örneği:** `GET http://127.0.0.1:8000/analiz/saatlik?tur=seri&kutu_id=kutu6&gun=1` (23 satırdan 2'si gösteriliyor)

```json
{"donem":"saatlik","tur":"seri","gun":1,"kutu_id":"kutu6","dolum_hizi_birimi":"puan/saat","veriler":[
  {"saat":"2026-12-06T12:00","ortalama_doluluk":55.9,"ortalama_dolum_hizi":3.6,"kutu_sayisi":1},
  {"saat":"2026-12-06T18:00","ortalama_doluluk":70.8,"ortalama_dolum_hizi":null,"kutu_sayisi":1}
]}
```

| Alan | Anlamı |
|---|---|
| `saat` | Profilde 0–23 arası sayı. Seride `YYYY-MM-DDTHH:00`. |
| `ortalama_doluluk` | Yüzde |
| `ortalama_dolum_hizi` | puan/saat. Hesaplanamıyorsa `null` (örneğin son saatte henüz sonraki ölçüm yok). |
| `kutu_sayisi` | O satıra verisi giren kutu sayısı |

Sadece verisi olan saatler listelenir. Hiç veri yoksa `veriler` boş liste olur.

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `404` | `kutu_id` verilmiş ama kutu yok: `{"detail":"Kutu bulunamadı"}` |
| `422` | `tur` `seri` ya da `profil` değil. `gun` 1–365 arası tam sayı değil. |

---

### GET /analiz/gunluk

Günlere göre ortalama doluluk ve ortalama dolum hızını döner. Hafta içi / hafta sonu farkını görmek için kullanılır. Parametreler ve hata kodları `/analiz/saatlik` ile aynıdır.

| `tur` | Ne döner |
|---|---|
| `profil` (varsayılan) | Haftanın her günü için bir satır: `gun` (0 = Pazartesi … 6 = Pazar) ve `gun_adi` (`Pzt`, `Sal`, `Çar`, `Per`, `Cum`, `Cmt`, `Paz`) |
| `seri` | Her tarih için bir satır: `tarih` (`YYYY-MM-DD`). İlk ve son gün kısmi olabilir, çünkü süre şu andan geriye sayılır. |

`ortalama_dolum_hizi` burada da **puan/saat** birimindedir (günlük toplam değil).

**Örnek istek:** `GET http://127.0.0.1:8000/analiz/gunluk`

**Örnek cevap (200):**

```json
{"donem":"gunluk","tur":"profil","gun":14,"kutu_id":null,"dolum_hizi_birimi":"puan/saat","veriler":[
  {"gun":0,"gun_adi":"Pzt","ortalama_doluluk":41.25,"ortalama_dolum_hizi":2.65,"kutu_sayisi":9},
  {"gun":1,"gun_adi":"Sal","ortalama_doluluk":46.93,"ortalama_dolum_hizi":2.72,"kutu_sayisi":9},
  {"gun":2,"gun_adi":"Çar","ortalama_doluluk":42.37,"ortalama_dolum_hizi":2.67,"kutu_sayisi":9},
  {"gun":3,"gun_adi":"Per","ortalama_doluluk":46.75,"ortalama_dolum_hizi":2.73,"kutu_sayisi":9},
  {"gun":4,"gun_adi":"Cum","ortalama_doluluk":44.99,"ortalama_dolum_hizi":2.73,"kutu_sayisi":9},
  {"gun":5,"gun_adi":"Cmt","ortalama_doluluk":41.52,"ortalama_dolum_hizi":1.13,"kutu_sayisi":9},
  {"gun":6,"gun_adi":"Paz","ortalama_doluluk":39.96,"ortalama_dolum_hizi":1.12,"kutu_sayisi":9}
]}
```

**`tur=seri` örneği:** `GET http://127.0.0.1:8000/analiz/gunluk?tur=seri&gun=3`

```json
{"donem":"gunluk","tur":"seri","gun":3,"kutu_id":null,"dolum_hizi_birimi":"puan/saat","veriler":[
  {"tarih":"2026-12-03","ortalama_doluluk":47.7,"ortalama_dolum_hizi":1.48,"kutu_sayisi":9},
  {"tarih":"2026-12-04","ortalama_doluluk":44.53,"ortalama_dolum_hizi":2.7,"kutu_sayisi":9},
  {"tarih":"2026-12-05","ortalama_doluluk":39.21,"ortalama_dolum_hizi":1.13,"kutu_sayisi":9},
  {"tarih":"2026-12-06","ortalama_doluluk":48.6,"ortalama_dolum_hizi":1.21,"kutu_sayisi":9}
]}
```

---

### GET /analiz/dolum-hizi

Kutuları ortalama dolum hızına göre, **en hızlı dolan önce** olacak şekilde sıralar. Verisi olmayan kutular (`ortalama_dolum_hizi: null`) sonda yer alır. Tüm kutular listelenir.

**Parametreler:**

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `gun` | Hayır | `14` | Son kaç güne bakılacağı, 1–365 arası tam sayı |

**Örnek istek:** `GET http://127.0.0.1:8000/analiz/dolum-hizi`

**Örnek cevap (200):** 10 kutudan 4'ü gösteriliyor.

```json
{"gun":14,"dolum_hizi_birimi":"puan/saat","kutular":[
  {"kutu_id":"kutu10","ad":"Sanal Kutu 10","gercek":0,"aktif":true,"ortalama_dolum_hizi":3.53,"sira":1},
  {"kutu_id":"kutu9","ad":"Sanal Kutu 9","gercek":0,"aktif":true,"ortalama_dolum_hizi":3.2,"sira":2},
  {"kutu_id":"kutu2","ad":"Sanal Kutu 2","gercek":0,"aktif":true,"ortalama_dolum_hizi":0.96,"sira":9},
  {"kutu_id":"kutu1","ad":"Kutu 1","gercek":1,"aktif":true,"ortalama_dolum_hizi":null,"sira":10}
]}
```

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `422` | `gun` 1–365 arası tam sayı değil |

---

### POST /kutular

**Yetki:** yönetici.

Yeni kutu ekler.

**Gövde (JSON):**

| Alan | Zorunlu | Değer |
|---|---|---|
| `kutu_id` | Evet | Yeni kimlik. Sadece harf, rakam, `_` ve `-` (en fazla 50 karakter), örneğin `"kutu11"` |
| `ad` | Evet | Kutunun adı, örneğin `"Kutu 11"` |
| `enlem`, `boylam` | Evet | Konum (bkz. Konum kuralları) |
| `tur` | Hayır | Atık türü: `genel` (varsayılan), `geri_donusum`, `organik`, `cam_metal` |
| `gercek` | Hayır | `true` gerçek kutu, `false` sanal kutu. Varsayılan `false` |

**Örnek istek:**

```
POST http://127.0.0.1:8000/kutular
Content-Type: application/json
Authorization: Bearer TOKEN

{"kutu_id": "test3", "ad": "T3", "tur": "geri_donusum", "gercek": true, "enlem": 40.950623, "boylam": 29.388827}
```

**Örnek cevap (201):** Eklenen kutu ve en yakın yol (`mesafe_m`: metre) döner.

```json
{"kutu_id":"test3","ad":"T3","tur":"geri_donusum","enlem":40.950623,"boylam":29.388827,"gercek":1,"aktif":true,"pasif_zamani":null,"en_yakin_yol":{"yol_no":11,"ad":"Yol 11","mesafe_m":6.0}}
```

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `401` | Giriş yok ya da token geçersiz |
| `403` | Kullanıcı yönetici değil |
| `409` | `kutu_id` zaten var: `{"detail":"Bu kutu_id zaten var"}` |
| `422` | Konum kampüs dışında: `{"detail":"Konum kampüs sınırı dışında"}` |
| `422` | Yola uzak: `{"detail":"Konum en yakın yoldan 30 m'den uzak (en yakın: Yol 11, 49.6 m)"}` |
| `422` | Zorunlu alan eksik, `kutu_id` biçimi hatalı, `tur` listede yok, `enlem` −90…90 / `boylam` −180…180 dışında. |
| `503` | Sınır veya yol dosyası okunamıyor. |

---

### PUT /kutular/{kutu_id}

**Yetki:** yönetici.

Kutunun adını, türünü ya da konumunu değiştirir. Sadece gönderilen alanlar değişir, ölçümler aynı kalır. Pasif kutu da düzenlenebilir.

**Gövde (JSON):** Hepsi isteğe bağlı, en az biri gerekli.

| Alan | Değer |
|---|---|
| `ad` | Yeni ad (1–100 karakter) |
| `tur` | `genel`, `geri_donusum`, `organik` ya da `cam_metal` |
| `enlem`, `boylam` | Yeni konum, **ikisi birlikte** (bkz. Konum kuralları) |

**Örnek istek:**

```
PUT http://127.0.0.1:8000/kutular/kutu3
Content-Type: application/json
Authorization: Bearer TOKEN

{"tur": "geri_donusum", "enlem": 40.951534, "boylam": 29.386647}
```

**Örnek cevap (200):** Güncellenen kutu ve en yakın yol döner.

```json
{"kutu_id":"kutu3","ad":"Sanal Kutu 3","tur":"geri_donusum","enlem":40.951534,"boylam":29.386647,"gercek":0,"aktif":true,"pasif_zamani":null,"en_yakin_yol":{"yol_no":19,"ad":"Yol 19","mesafe_m":5.7}}
```

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `401` | Giriş yok ya da token geçersiz |
| `403` | Kullanıcı yönetici değil |
| `404` | Kutu yok: `{"detail":"Kutu bulunamadı"}` |
| `422` | Konum kampüs dışında veya yola 30 m'den uzak (mesajlar `POST /kutular` ile aynı). Boş gövde, tek başına `enlem` ya da `boylam`, `tur` listede yok, `ad` boş. |
| `503` | Sınır veya yol dosyası okunamıyor. |

---

### DELETE /kutular/{kutu_id}

**Yetki:** yönetici.

Kutuyu **pasif yapar**, silmez. Pasif kutu `/kutular`, `/uyarilar`, `/rota` ve simülatörde görünmez; geçmişi ve rapordaki eski verileri kalır. Ayrıntılar: [Kutu düzenleme ve pasif yapma](#kutu-düzenleme-ve-pasif-yapma).

**Örnek cevap (200):**

```json
{"kutu_id":"kutu6","ad":"Sanal Kutu 6","tur":"genel","enlem":40.953426,"boylam":29.392003,"gercek":0,"aktif":false,"pasif_zamani":"2026-12-20T20:58:17"}
```

**Hata kodları:** `401`, `403` (yukarıdaki gibi), `404` kutu yok, `409` `{"detail":"Kutu zaten pasif"}`.

---

### POST /kutular/{kutu_id}/aktif

**Yetki:** yönetici.

Pasif kutuyu geri açar (`aktif: true`, `pasif_zamani: null`). Gövde yok. Cevap `DELETE` ile aynı biçimde.

**Hata kodları:** `401`, `403`, `404` kutu yok, `409` `{"detail":"Kutu zaten aktif"}`.

---

### GET /kapilar

Kampüs kapılarını listeler. Toplama aracı bir kapıdan girip aynı kapıdan çıkar.

**Parametreler:** Yok.

**Örnek istek:** `GET http://127.0.0.1:8000/kapilar`

**Örnek cevap (200):**

```json
[
  {"kapi_id":"kapiA","ad":"Kapı A","enlem":40.951631,"boylam":29.393178,"en_yakin_yol":{"yol_no":1,"ad":"Yol 1","mesafe_m":0.0}},
  {"kapi_id":"kapiB","ad":"Kapı B","enlem":40.950478,"boylam":29.392188,"en_yakin_yol":{"yol_no":12,"ad":"Yol 12","mesafe_m":0.0}}
]
```

**Hata kodları:** `503` (yol dosyası okunamıyor).

---

### PUT /kapilar/{kapi_id}

**Yetki:** yönetici.

Bir kapının konumunu değiştirir. Kapı kampüs sınırının dışında olabilir, ama yol ağının üzerinde olmalı.

**Gövde (JSON):** `enlem` ve `boylam` (ikisi de zorunlu).

**Örnek istek:**

```
PUT http://127.0.0.1:8000/kapilar/kapiA
Content-Type: application/json
Authorization: Bearer TOKEN

{"enlem": 40.951631, "boylam": 29.393178}
```

**Örnek cevap (200):** Güncellenen kapı ve en yakın yol döner (alanlar `GET /kapilar` ile aynı).

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `401` | Giriş yok ya da token geçersiz |
| `403` | Kullanıcı yönetici değil |
| `404` | Kapı yok: `{"detail":"Kapı bulunamadı"}` |
| `422` | Yol üzerinde değil: `{"detail":"Kapı yol ağının üzerinde değil (en yakın: Yol 23, 6.0 m; en fazla 3 m olabilir)"}`. `enlem`/`boylam` eksik ya da aralık dışında. |
| `503` | Yol dosyası okunamıyor. |

---

### GET /kampus-siniri

Kampüs sınırını haritada çizmek için `kampus_siniri.geojson` dosyasını olduğu gibi döner (GeoJSON `FeatureCollection`, içinde tek `Polygon`). **Dikkat:** GeoJSON'da koordinat sırası `[boylam, enlem]`.

**Parametreler:** Yok.

**Örnek istek:** `GET http://127.0.0.1:8000/kampus-siniri`

**Örnek cevap (200):** 29 köşeden 2'si gösteriliyor.

```json
{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"ad":"İstanbul Okan Üniversitesi kampüs sınırı","kaynak":"OpenStreetMap way 246596928"},"geometry":{"type":"Polygon","coordinates":[[[29.3864611,40.9516061],[29.3872899,40.9500169]]]}}]}
```

**Hata kodları:** `503` (sınır dosyası okunamıyor).

---

### GET /yol-agi

Kampüs yol ağını ve özetini döner. Panel yolları haritada çizmek için kullanır. Yollar `kampus_yollari.geojson`'dan gelir, ama çizgiler **`[enlem, boylam]`** sırasındadır (bkz. Koordinat sırası).

Yol ağı hakkında:
- Bütün yollar çift yönlü. Araç hızı 20 km/sa (süre = uzunluk / hız).
- Bir yolun ucu başka bir yola 3 m'den yakınsa iki yol bağlı sayılır.
- İki yol ortak köşe olmadan, uçlarından uzakta kesişiyorsa bağlı **sayılmaz** (köprü veya alt geçit olabilir) ve `uyarilar`'a yazılır.
- Kutular ve kapılar en yakın yol üzerindeki noktaya bağlanır. Kutu ile yol arasındaki mesafe araç süresine eklenmez.

**Parametreler:** Yok.

**Örnek istek:** `GET http://127.0.0.1:8000/yol-agi`

**Örnek cevap (200):** 32 yoldan 1'i, çizgisinin 2 köşesiyle gösteriliyor.

```json
{"yol_sayisi":32,"toplam_uzunluk_m":3504.4,"arac_hizi_kmsa":20,"bagli_parca_sayisi":1,
 "ulasilamayan_yollar":{"kapiA":[],"kapiB":[]},"uyarilar":[],
 "yollar":[{"yol_no":1,"ad":"Yol 1","uzunluk_m":36.3,"cizgi":[[40.951631,29.393178],[40.951717,29.393068]]}]}
```

| Alan | Anlamı |
|---|---|
| `yol_sayisi`, `toplam_uzunluk_m` | Dosyadaki yol sayısı ve toplam uzunluk (metre) |
| `arac_hizi_kmsa` | Süre hesabında kullanılan hız |
| `bagli_parca_sayisi` | Ağ kaç kopuk parçadan oluşuyor. `1` ise her yol birbirine bağlı. |
| `ulasilamayan_yollar` | Her kapı için o kapıdan ulaşılamayan yol numaraları. Boş liste: her yola ulaşılıyor. |
| `uyarilar` | Bağlanmamış kesişmeler (yollar numarasıyla) |
| `yollar` | Her yolun numarası, adı, uzunluğu ve çizgisi (`[enlem, boylam]` listesi) |

Aynı uyarılar API açılırken ve yol dosyası değişince terminale de yazılır (örneğin `Yol ağı uyarısı: Yol 33 ulaşılamıyor (başlangıç: Kapı A)`).

**Hata kodları:** `503` (yol dosyası okunamıyor).

---

### GET /rota

Toplama aracının rotası: Araç bir kapıdan girer, **toplanmalı** kutuları (son ölçümü eşik veya üstü) toplar, **aynı kapıdan** çıkar. Rota her istekte yeniden hesaplanır.

Nasıl hesaplanır:
- Süre, mesafe ve çizgi gerçek kampüs yollarından gelir (bkz. `GET /yol-agi`). Araç hızı 20 km/sa.
- Rota **süreye göre** optimize edilir. Her kapı için önce en yakın komşu yöntemiyle bir başlangıç turu kurulur, sonra OR-Tools bu turu iyileştirir. Toplam süresi kısa olan kapı seçilir.
- Kutu, en yakın yol üzerindeki noktadan toplanır. Kutu ile yol arası (`yola_uzaklik_m`) araç süresine eklenmez.
- Yol dosyası okunamazsa kuş uçuşu kullanılır (`yontem: "kus_ucusu"`). İki nokta arasında yol yoksa sadece o ayak kuş uçuşu olur. İki durumda da `uyarilar`'da yazar.
- Bir istek yaklaşık 0,5–1 sn sürer.

**Parametreler:** Yok.

**Örnek istek:** `GET http://127.0.0.1:8000/rota`

**Örnek cevap (200):** O an sadece `kutu6` toplanmalı durumdaydı. Çizginin 39 köşesinden 3'ü gösteriliyor.

```json
{"hesaplama_zamani":"2026-12-06T22:41:11","yontem":"yol_agi","uyarilar":[],"mesaj":null,"arac_hizi_kmsa":20,
 "kapi":{"kapi_id":"kapiA","ad":"Kapı A","enlem":40.951631,"boylam":29.393178},
 "kutu_sayisi":1,"toplam_sure_sn":155.9,"toplam_mesafe_m":866.4,
 "duraklar":[{"sira":1,"kutu_id":"kutu6","ad":"Sanal Kutu 6","doluluk":70.8,"enlem":40.953426,"boylam":29.392003,"yola_uzaklik_m":6.0,"varis_sure_sn":78.0,"varis_mesafe_m":433.2}],
 "ayaklar":[{"nereden":"kapiA","nereye":"kutu6","sure_sn":78.0,"mesafe_m":433.2,"kus_ucusu":false},
            {"nereden":"kutu6","nereye":"kapiA","sure_sn":78.0,"mesafe_m":433.2,"kus_ucusu":false}],
 "cizgi":[[40.951631,29.393178],[40.951717,29.393068],[40.951851,29.392859]],
 "karsilastirma":{
   "kapilar":[{"kapi_id":"kapiA","toplam_sure_sn":155.9,"toplam_mesafe_m":866.4,"secildi":true},
              {"kapi_id":"kapiB","toplam_sure_sn":205.0,"toplam_mesafe_m":1138.6,"secildi":false}],
   "en_yakin_komsu":{"kapi_id":"kapiA","kutu_sayisi":1,"toplam_sure_sn":155.9,"toplam_mesafe_m":866.4,"sira":["kutu6"]},
   "ortools_iyilestirme_yuzde":0.0},
 "verimlilik":{"hedef_yuzde":30,
   "tum_kutular":{"kapi_id":"kapiA","kutu_sayisi":10,"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4,"sira":["kutu10","kutu1","kutu8","kutu3","kutu6","kutu2","kutu5","kutu7","kutu9","kutu4"]},
   "sadece_toplanmali":{"kapi_id":"kapiA","kutu_sayisi":1,"toplam_sure_sn":155.9,"toplam_mesafe_m":866.4,"sira":["kutu6"]},
   "numara_sirasi":{"kapi_id":"kapiA","kutu_sayisi":10,"toplam_sure_sn":1059.3,"toplam_mesafe_m":5885.1,"sira":["kutu1","kutu2","kutu3","kutu4","kutu5","kutu6","kutu7","kutu8","kutu9","kutu10"]},
   "sure_verimliligi_yuzde":66.0,"mesafe_verimliligi_yuzde":66.0,"hedefe_ulasildi":true,
   "not":"O anki doluluğa göre hesaplanır. Tüm kutular rotasına 'veri yok' kutular da dahildir. Toplanacak kutu yoksa verimlilik null (tur gerekmiyor)."}}
```

| Alan | Anlamı |
|---|---|
| `yontem` | `yol_agi` (gerçek yollar) ya da `kus_ucusu` (yol dosyası okunamadı) |
| `uyarilar` | Kuş uçuşu kullanılan ayaklar vb. Sorun yoksa boş liste. |
| `mesaj` | Toplanacak kutu yoksa `"Toplanacak kutu yok, tur gerekmiyor"` (o zaman `duraklar`, `ayaklar`, `cizgi` boş), yoksa `null` |
| `kapi` | Aracın girip çıktığı kapı |
| `toplam_sure_sn`, `toplam_mesafe_m` | Kapıdan çıkıp kapıya dönene kadar |
| `duraklar` | Toplama sırası. `varis_sure_sn` / `varis_mesafe_m`: kapıdan o kutuya kadar geçen süre ve mesafe. |
| `ayaklar` | Ardışık iki nokta arası. `kus_ucusu: true` ise o ayakta yol bulunamadı. |
| `cizgi` | Rotanın tamamı, **`[enlem, boylam]`** listesi (bkz. Koordinat sırası) |
| `karsilastirma.kapilar` | İki kapıdan yapılan rotaların toplamı, seçilen işaretli |
| `karsilastirma.en_yakin_komsu` | OR-Tools'tan önceki başlangıç turu; `ortools_iyilestirme_yuzde`: OR-Tools'un kazandırdığı süre (%) |

**Rota verimliliği** (afişteki hedef: ≥ %30):
- `tum_kutular` (A): **bütün** kutular (`veri yok` olanlar dahil; bugünkü düzende araç her kutuya gider), optimize rota.
- `sadece_toplanmali` (B): asıl rota.
- `sure_verimliligi_yuzde` = (A − B) / A × 100, süreye göre. `mesafe_verimliligi_yuzde` aynı hesabın mesafeyle yapılanı. `hedefe_ulasildi`: süre verimliliği ≥ %30 mu.
- `numara_sirasi`: bütün kutular numara sırasıyla (kutu1 → kutu10). Üçüncü bilgi olarak verilir.
- Verimlilik o anki doluluğa göre hesaplanır. Toplanacak kutu yoksa tur gerekmez: verimlilik alanları `null` olur. Bütün kutular toplanmalıysa %0 olur. Dönem ortalaması için `GET /rapor`'a bak.

**Hata kodları:** Yok. Yol dosyası okunamazsa bile 200 döner ve kuş uçuşu kullanılır.

---

### GET /rapor

> Rapor **güncel ayarlarla** hesaplanır: `ayarlar` alanında kullanılan eşik ve tur saatleri yazar, `turlar` içinde de `esik` ve `tur_saatleri` vardır. Ayar değişirse eski turlar da yeni ayarlara göre yeniden kurulur.

Dönem raporu: ölçüm ve toplama sayıları, taşma oranı, tur başına rota verimliliği ve sistem çalışma süresi. Çevresel ve ekonomik hesabı diğer ekip üyeleri yapacak; bu uç nokta onlara rakamları sağlar. Sanal kutuların verileri simülasyondur.

**Parametreler:**

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `gun` | Hayır | `14` | Son kaç güne bakılacağı, 1–365 arası tam sayı |
| `detay` | Hayır | `false` | `true` ise her turun listesi (`turlar.liste`) de döner |

**Nasıl hesaplanır:**
- **Toplama:** Sensör düşüşü (art arda iki ölçüm arasında en az 50 puan) ve "toplandı" butonu birleşik sayılır. İkisi eşleşme penceresi içindeyse tek toplamadır. `toplamalar` içinde durumlara göre dağılım (`dogrulandi`, `sensor`, `dogrulanmadi`) da verilir. Bkz. ["Toplandı" butonu](#toplandı-butonu).
  - Turlar (verimlilik) yine sadece sensör ölçümlerinden kurulur.
- **Taşma** (hedef ≤ %5):
  - `kutu_gun_orani_yuzde` **ana rakamdır**. Ölçümü olan (kutu, gün) çiftlerinin yüzde kaçında en az bir ölçüm %100'e ulaştı?
  - `tasma_suresi_orani_yuzde`: Kutular gözlenen sürenin yüzde kaçında taşmış hâldeydi? 2 saatten uzun ölçüm boşlukları bu hesaba katılmaz.
- **Turlar:** Veritabanında tur kaydı tutulmuyor. Turlar dönemdeki planlı tur saatlerinden (08:00 ve 16:00) yeniden kurulur.
  - Her tur için kutunun durumuna, tur anına kadar (o an dahil) gelen son ölçüme bakılarak karar verilir.
  - Bu son ölçüm tam tur anında yazılmış bir toplama düşüşüyse (turun kendi boşaltması), ondan önceki dolu değer kullanılır.
  - Toplanmalı kutu olmayan tur **boş tur** sayılır; o turda araç tura çıkmaz.
  - Pasif kutu sadece pasif yapılmadan önceki turlarda sayılır (toplanmalı listesi, tüm kutular ve numara sırası rotaları o turdaki kutulara göre). `kutular` listesinde pasifler de `aktif: false` ile durur.
  - **Ortalama verimlilik sadece dolu turlardan hesaplanır.** Boş tur sayısı ayrıca verilir.
  - Her turda A (bütün kutular, "veri yok" olanlar dahil) ve B (sadece toplanmalı kutular) `GET /rota` ile aynı yöntemle hesaplanır.
  - Kutuların ve yolların **bugünkü** hâli kullanılır, çünkü geçmiş konumlar saklanmıyor.
- **Toplamlar:**
  - `optimize`: dolu turların rotalarının toplamı.
  - `tum_kutular` ve `numara_sirasi`: bugünkü düzende olduğu gibi her planlı turda araç bütün kutulara gitseydi.
  - Bu rakamlardan yakıt, maliyet ve CO₂ hesaplanabilir.
- **Çalışma süresi** (hedef ≥ %99):
  - `api`: API açıkken dakikada bir veritabanına "çalışıyorum" kaydı yazılır. Oran, API'nin açık kaldığı sürenin dönemin uzunluğuna bölünmesidir. Ölçüm ilk kayıttan itibaren başlar. API çökerse en fazla 1 dakika kayıp sayılır.
  - `veri_surekliligi`: Gerçek kutularda, 60 saniyelik dilimlerin yüzde kaçında en az bir ölçüm geldi? Kutunun ilk ölçümünden itibaren hesaplanır. Bu rakam sensör, ağ ve API'yi birlikte ölçer.

**Örnek istek:** `GET http://127.0.0.1:8000/rapor?detay=true`

**Örnek cevap (200):** 10 kutudan 2'si ve 28 turdan 2'si (biri boş tur) gösteriliyor.

```json
{"donem":{"gun":14,"baslangic":"2026-11-22T23:42:04","bitis":"2026-12-06T23:42:04"},"not":"Sanal kutuların (gercek = 0) verileri simülasyondur.",
 "olcumler":{"toplam":3057,"gercek":0,"sanal":3057},
 "toplamalar":{"toplam":78,"gercek":0,"sanal":78,"dogrulandi":0,"sensor":78,"dogrulanmadi":0,"eslesme_dk":15,"tanim":"Sensör düşüşü (...) ve 'toplandı' butonu, 15 dk içindeyse tek toplama. ..."},
 "tasma":{"kutu_gun_orani_yuzde":8.73,"tasan_kutu_gun":11,"kutu_gun":126,"tasma_suresi_orani_yuzde":0.47,"hedef_yuzde":5,"hedefe_ulasildi":false,"tanim":"Kutu-gün: ölçümü olan (kutu, gün) çiftlerinin yüzde kaçında en az bir ölçüm ≥ %100. Süre: kutuların gözlenen sürenin yüzde kaçında taşmış olduğu."},
 "kutular":[
  {"kutu_id":"kutu1","gercek":1,"olcum_sayisi":0,"toplama_sayisi":0,"tasan_kutu_gun":0,"kutu_gun":0,"tasma_suresi_orani_yuzde":null},
  {"kutu_id":"kutu10","gercek":0,"olcum_sayisi":343,"toplama_sayisi":12,"tasan_kutu_gun":9,"kutu_gun":14,"tasma_suresi_orani_yuzde":3.18}],
 "turlar":{"tur_saatleri":[8,16],"yontem":"yol_agi","uyarilar":[],"planli_tur_sayisi":28,"dolu_tur_sayisi":26,"bos_tur_sayisi":2,"ortalama_toplanan_kutu":3.0,"ortalama_sure_verimliligi_yuzde":45.6,"ortalama_mesafe_verimliligi_yuzde":45.6,"hedef_yuzde":30,"hedefe_ulasildi":true,
  "toplam":{"optimize":{"sure_sn":6485.6,"mesafe_m":36031.8},"tum_kutular":{"sure_sn":12843.6,"mesafe_m":71355.2},"numara_sirasi":{"sure_sn":29660.4,"mesafe_m":164782.8}},
  "tum_kutular_rotasi":{"kapi_id":"kapiA","kutu_sayisi":10,"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4,"sira":["kutu10","kutu1","kutu8","kutu3","kutu6","kutu2","kutu5","kutu7","kutu9","kutu4"]},
  "numara_sirasi_rotasi":{"kapi_id":"kapiA","kutu_sayisi":10,"toplam_sure_sn":1059.3,"toplam_mesafe_m":5885.1,"sira":["kutu1","kutu2","kutu3","kutu4","kutu5","kutu6","kutu7","kutu8","kutu9","kutu10"]},
  "not":"Turlar planlı tur saatlerinden yeniden kurulur; kutuların ve yolların bugünkü hâli kullanılır. Ortalama verimlilik sadece dolu turlardan; boş turlarda araç tura çıkmaz. Toplamlar: optimize = dolu turların rotaları, tüm kutular ve numara sırası = her planlı tur.",
  "liste":[
   {"zaman":"2026-11-23T08:00:00","bos_tur":true,"toplanmali_kutular":[],"tum_kutular":{"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4},"sadece_toplanmali":null,"sure_verimliligi_yuzde":null,"mesafe_verimliligi_yuzde":null},
   {"zaman":"2026-11-23T16:00:00","bos_tur":false,"toplanmali_kutular":["kutu6","kutu9","kutu10"],"tum_kutular":{"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4},"sadece_toplanmali":{"kapi_id":"kapiA","toplam_sure_sn":292.7,"toplam_mesafe_m":1626.0,"sira":["kutu10","kutu6","kutu9"]},"sure_verimliligi_yuzde":36.2,"mesafe_verimliligi_yuzde":36.2}]},
 "calisma_suresi":{"hedef_yuzde":99,"api":{"olcum_baslangici":"2026-12-06T23:39:27","sure_yuzde":98.73,"kesinti_sayisi":1,"en_uzun_kesinti_sn":2},"api_hedefe_ulasildi":false,"veri_surekliligi":[{"kutu_id":"kutu1","ilk_olcum":null,"sure_yuzde":null,"not":"Henüz ölçüm yok"}],"not":"API: açık kaldığı sürenin oranı (ilk çalışma kaydından itibaren). Veri sürekliliği: gerçek kutularda beklenen ölçüm aralıklarının yüzde kaçında ölçüm geldi (sensör + ağ + API birlikte; ilk ölçümden itibaren)."}}
```

Not: Örnekteki API çalışma oranı (%98,73) API'nin ilk birkaç dakikasına ait. O sırada API bir kez yeniden başlatıldığı için 2 saniyelik kesinti oranı düşürüyor. Süre uzadıkça oran gerçek değerine oturur.

**Hata kodları:**

| Kod | Ne zaman |
|---|---|
| `422` | `gun` 1–365 arası tam sayı değil, `detay` `true`/`false` değil |

Yol dosyası okunamazsa hata dönmez: turlar kuş uçuşu ile hesaplanır ve `turlar.uyarilar`'da yazar.

---

## Simülatör (sanal kutular)

`kutu2`–`kutu10` sanal kutulardır (`gercek = 0`), verileri simülasyondur. Simülasyon panelden de yönetilebilir (yönetici): bkz. [Simülatör yönetimi](#simülatör-yönetimi-yönetici). Aşağıdaki komut satırı yolu da çalışmaya devam eder. Simülatör bir kutu veritabanında yoksa onu `simulator.py`'deki koordinatıyla ekler. Var olan kutunun konumuna dokunmaz, yani `PUT /kutular/{kutu_id}` ile yapılan değişiklik korunur.

**Geçmiş veri** (son 14 günün saatlik verisi, veritabanına doğrudan yazılır):

```
python simulator.py gecmis
```

Her çalıştırmada sanal kutuların eski ölçümleri silinip yeniden üretilir. Gerçek kutunun (`kutu1`) verisine dokunulmaz.

**Canlı mod** (API açıkken, ESP32 gibi `POST /olcum` ile gönderir, zamanı sunucu yazar). Her şeyi API üzerinden yapar: veritabanında olmayan sanal kutuyu `POST /kutular` ile ekler. Bu yüzden `--api` ile buluttaki API'ye karşı da çalışır:

```
python simulator.py canli
```

Gönderme aralığı `ayarlar.OLCUM_ARALIGI_SN` (60 sn). Toplama turları 08:00 ve 16:00'da yapılır. İsteğe bağlı parametreler: `--aralik SN`, `--api URL`, `--anahtar ANAHTAR`, `--otomatik-tur acik|kapali`. Anahtar verilmezse ESP32 anahtarı kullanılır: `ATIK_ESP32_ANAHTARI` ortam değişkeni, yoksa `api_anahtari_esp32.txt`. Anahtar kabul edilmezse (401) simülatör bunu yazıp durur.

Çalışırken **`t` + Enter** ile hemen bir toplama turu yapılır. Eşik (ayarlardan) ve üstü kutular boşalır, terminalde `TOPLAMA (elle): kutu3 %87 → %2` gibi satırlar çıkar.

### Sunum gösterimi (`--hiz`)

Sunumda simülatör **kendi bilgisayarından buluta karşı** çalıştırılır. Herkes aynı veriyi bulut adresinden görür. `ANAHTAR` yerine bulutun **ESP32 anahtarını** yaz (Railway → Variables → `ATIK_ESP32_ANAHTARI`):

```
python simulator.py canli --hiz 60 --api https://api-production-c832bc00.up.railway.app --anahtar ANAHTAR
```

Sadece kendi bilgisayarındaki API ile deniyorsan `--api` ve `--anahtar` gerekmez: `python simulator.py canli --hiz 60`

- Simülatör kendi saatini tutar. Bu saat başlatıldığı andaki gerçek saatten başlar ve 60 kat hızlı akar: 1 gerçek dakika = 1 simülasyon saati. Varsayılan gönderme aralığı 5 sn olur.
- Dolum (öğlen hızlı, gece yavaş, hafta sonu yavaş) ve otomatik turlar bu saate göre işler. Simülasyonda 08:00 ve 16:00 geldiğinde kendiliğinden tur olur.
- Terminalde her satırda simülasyon saati görünür, örneğin `[Sim Pzt 16:00]`.
- İstediğin an **`t` + Enter** ile elle tur başlatabilirsin.

Turu sadece elle yapmak istersen, otomatik turları kapat:

```
python simulator.py canli --hiz 60 --api https://api-production-c832bc00.up.railway.app --anahtar ANAHTAR --otomatik-tur kapali
```

**Bu mod sadece gösterim içindir.** Kayıtların zamanını yine sunucu (gerçek saat) yazar, ama dolum hızlandırılmış saate göre olur. Bu yüzden saatlik analizler ve taşma oranı bozulur.

**Gösterimden sonra mutlaka buluttaki sanal veriyi sıfırla.** Bu komut sunucunun içinde çalışır (Railway CLI ve SSH anahtarı gerekir, bkz. [Yönetim](#yönetim-railway-cli-proje-sahibi)):

```
railway ssh -- python simulator.py gecmis
```

Yerelde çalıştırılan `python simulator.py gecmis` **sadece kendi bilgisayarındaki** veritabanını (`atik.db`) sıfırlar, buluttaki veriye dokunmaz.
