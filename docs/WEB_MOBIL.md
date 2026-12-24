# Web ve mobil panel için API rehberi

Bu dosya web ve mobil paneli yapanlar için. Projenin genel tanıtımı [README](../README.md)'de. Sunucu, bulut, ESP32 ve yerel kurulum konuları [YONETIM.md](YONETIM.md)'de.

## Hızlı başlangıç

API bulutta sürekli açık. Kurulum yapmadan doğrudan kullanabilirsin.

- **Adres:** `https://api-production-c832bc00.up.railway.app`
- **Deneme sayfası:** https://api-production-c832bc00.up.railway.app/docs. Bütün uç noktalar orada, "Try it out" ile denenebilir.
- **Okuma (`GET`) giriş gerektirmez.** Panel sadece veri gösteriyorsa giriş gerekmez.
- **Yazma işlemleri giriş ister.** `POST /giris` ile token alınır, `Authorization: Bearer TOKEN` başlığıyla gönderilir. İki rol var: **yönetici** (her şey) ve **toplayıcı** (okuma ve "toplandı"). Hesabını bir yöneticiden iste.
- **CORS açık.** Tarayıcıdan doğrudan istek atılabilir.
- **Anlık bildirim yok** (WebSocket/SSE yok). Panel düzenli aralıklarla sorar, bkz. [Panel ne sıklıkla sormalı](#panel-ne-sıklıkla-sormalı-öneri).
- API'yi kendi bilgisayarında sahte veriyle çalıştırmak istersen: [YONETIM.md → Yerel kurulum](YONETIM.md#yerel-kurulum).

`/docs` sayfasında giriş isteyen bir uç noktayı denemek için: önce `POST /giris`'i "Try it out" ile çalıştır, dönen `token`'ı sağ üstteki **Authorize** → **HTTPBearer** kutusuna yapıştır.

## Panelde olması gereken ekranlar

"Herkes": giriş yapmadan da görülebilir. Giriş yapan kullanıcının rolü `GET /ben` ile öğrenilir; menüde sadece o rolün kullanabildiği ekranlar ve düğmeler gösterilir.

| Ekran | Ne gösterir | Uç noktalar | Kim görür |
|---|---|---|---|
| **Giriş** | Kullanıcı adı ve şifre formu. Girişten sonra kullanıcı adı ve rol, çıkış düğmesi, şifre değiştirme formu. | `POST /giris`, `GET /ben`, `POST /cikis`, `PUT /ben/sifre` | Herkes (giriş formu); hesabı olanlar |
| **Harita** (ana ekran) | Kampüs sınırı, yollar, kapılar ve kutular. Kutular duruma göre renkli (`toplanmalı` / `normal` / `veri yok`), gerçek ve sanal kutu ayırt edilir. Kutuya tıklayınca doluluk, son ölçüm zamanı, son toplama. Giriş yapan kullanıcı için "Toplandı" düğmesi. | `GET /kutular`, `GET /kampus-siniri`, `GET /yol-agi`, `GET /kapilar`, `POST /kutular/{kutu_id}/toplandi` | Herkes; "Toplandı" düğmesi: toplayıcı, yönetici |
| **Uyarılar** | Eşiğin üstündeki (`toplanmalı`) kutuların listesi: ad, doluluk, son ölçüm zamanı. Her satırda "Toplandı" düğmesi. Boşsa "toplanacak kutu yok". | `GET /uyarilar`, `GET /ayarlar` (eşiği yazmak için), `POST /kutular/{kutu_id}/toplandi` | Herkes; düğme: toplayıcı, yönetici |
| **Rota** | Haritada rota çizgisi, giriş-çıkış kapısı, durakların sırası, toplam süre ve mesafe, rota verimliliği (hedef ≥ %30). Toplanacak kutu yoksa `mesaj`. | `GET /rota` | Herkes |
| **Kutu ayrıntısı** | Kutunun adı, türü, gerçek/sanal, son doluluk ve durumu, son toplama. Doluluk grafiği (geçmiş), saatlik örüntü. "Toplandı" düğmesi. | `GET /kutular` (seçilen kutu), `GET /kutular/{kutu_id}/gecmis`, `GET /analiz/saatlik?kutu_id=...`, `POST /kutular/{kutu_id}/toplandi` | Herkes; düğme: toplayıcı, yönetici |
| **Analiz** | Atık oluşum örüntüsü: saatlik ve günlük ortalama doluluk ve dolum hızı (profil ve seri grafikleri), kutuların dolum hızı sıralaması. | `GET /analiz/saatlik`, `GET /analiz/gunluk`, `GET /analiz/dolum-hizi` | Herkes |
| **Rapor** | Dönem raporu: ölçüm ve toplama sayıları (doğrulanma durumlarına göre), taşma oranı (hedef ≤ %5), tur başına ve ortalama rota verimliliği, toplam mesafe ve süre, çevresel ve ekonomik etki (üç senaryo: yakıt/enerji, CO₂e, TL, tasarruf), sistem çalışma süresi (hedef ≥ %99). Hangi ayarlarla hesaplandığı. | `GET /rapor` | Herkes |
| **Yönetici: Kutular** | Pasifler dahil bütün kutular. Kutu ekleme, ad/tür/konum düzenleme (haritada nokta seçerek), pasif yapma, geri açma. Kapı konumları. | `GET /kutular?pasif=true`, `POST /kutular`, `PUT /kutular/{kutu_id}`, `DELETE /kutular/{kutu_id}`, `POST /kutular/{kutu_id}/aktif`, `GET /kapilar`, `PUT /kapilar/{kapi_id}` | Yönetici |
| **Yönetici: Kullanıcılar** | Hesap listesi (rol, aktif/pasif). Hesap açma, rol değiştirme, pasif yapma / geri açma, şifre sıfırlama. | `GET /kullanicilar`, `POST /kullanicilar`, `PUT /kullanicilar/{kullanici_adi}` | Yönetici |
| **Yönetici: Ayarlar** | Uyarı eşiği, tur saatleri, "toplandı" eşleşme penceresi; en son kimin ne zaman değiştirdiği. | `GET /ayarlar`, `PUT /ayarlar` | Yönetici (değiştirme); değerleri herkes okuyabilir |
| **Yönetici: Toplamalar** | Son günlerin toplamaları: kutu, zaman, durum (`dogrulandi` / `sensor` / `dogrulanmadi`), basan kullanıcılar, sensör düşüşü. Özet sayılar, gün/durum/kutu süzgeci. | `GET /toplamalar` | Yönetici |
| **Yönetici: Simülatör** | Simülasyon çalışıyor mu, hız, simülasyon saati, otomatik durma zamanı, sanal kutuların anlık doluluğu. Başlat (hız, otomatik tur), durdur, elle tur, veriyi yenile. | `GET /simulator`, `POST /simulator/baslat`, `POST /simulator/durdur`, `POST /simulator/tur`, `POST /simulator/gecmis` | Yönetici |

## Uç noktalar (özet)

"Herkes": giriş gerekmez. "Giriş yapan": toplayıcı ya da yönetici. Ayrıntılar aşağıda, [Referans](#referans) bölümünde.

| Yöntem | Adres | Ne yapar | Kim |
|---|---|---|---|
| `GET` | `/` | API çalışıyor mu | Herkes |
| `POST` | `/giris` | Kullanıcı adı ve şifreyle token alır | Herkes |
| `POST` | `/cikis` | Token'ı geçersiz yapar | Giriş yapan |
| `GET` | `/ben` | Giriş yapan kullanıcının adı ve rolü | Giriş yapan |
| `PUT` | `/ben/sifre` | Kendi şifresini değiştirir | Giriş yapan |
| `GET` | `/kullanicilar` | Hesap listesi | Yönetici |
| `POST` | `/kullanicilar` | Hesap açar | Yönetici |
| `PUT` | `/kullanicilar/{kullanici_adi}` | Rol, aktiflik, şifre sıfırlama | Yönetici |
| `GET` | `/ayarlar` | Eşik, tur saatleri, eşleşme penceresi | Herkes |
| `PUT` | `/ayarlar` | Ayarları değiştirir | Yönetici |
| `GET` | `/kutular` | Kutular, son ölçüm, durum, son toplama | Herkes |
| `GET` | `/uyarilar` | Sadece `toplanmalı` kutular | Herkes |
| `GET` | `/kutular/{kutu_id}/gecmis` | Bir kutunun ölçümleri (grafik) | Herkes |
| `POST` | `/kutular/{kutu_id}/toplandi` | "Toplandı" bildirimi | Giriş yapan |
| `GET` | `/toplamalar` | Toplamalar (sensör + buton birleşik) | Yönetici |
| `POST` | `/kutular` | Kutu ekler | Yönetici |
| `PUT` | `/kutular/{kutu_id}` | Kutunun adı, türü, konumu | Yönetici |
| `DELETE` | `/kutular/{kutu_id}` | Kutuyu pasif yapar (silmez) | Yönetici |
| `POST` | `/kutular/{kutu_id}/aktif` | Pasif kutuyu geri açar | Yönetici |
| `GET` | `/kapilar` | Kampüs kapıları | Herkes |
| `PUT` | `/kapilar/{kapi_id}` | Kapı konumu | Yönetici |
| `GET` | `/kampus-siniri` | Kampüs sınırı (GeoJSON) | Herkes |
| `GET` | `/yol-agi` | Kampüs yolları ve özeti | Herkes |
| `GET` | `/rota` | Toplama aracının rotası ve verimlilik | Herkes |
| `GET` | `/analiz/saatlik` | Saatlere göre doluluk ve dolum hızı | Herkes |
| `GET` | `/analiz/gunluk` | Günlere göre doluluk ve dolum hızı | Herkes |
| `GET` | `/analiz/dolum-hizi` | Kutuların dolum hızı sıralaması | Herkes |
| `GET` | `/rapor` | Dönem raporu | Herkes |
| `GET` | `/simulator` | Simülasyon durumu | Yönetici |
| `POST` | `/simulator/baslat` | Canlı simülasyonu başlatır | Yönetici |
| `POST` | `/simulator/durdur` | Canlı simülasyonu durdurur | Yönetici |
| `POST` | `/simulator/tur` | Sanal kutularda hemen toplama turu | Yönetici |
| `POST` | `/simulator/gecmis` | Sanal veriyi silip son 14 günü yeniden üretir | Yönetici |
| `POST` | `/olcum` | Doluluk ölçümü kaydeder (ESP32 kullanır) | ESP32 anahtarı ya da yönetici |

## Değer yazımı (dikkat)

API'nin döndürdüğü sabit değerler **birebir aşağıdaki yazımla** karşılaştırılmalı. Bazıları Türkçe karakterli, bazıları değil. Büyük/küçük harf çevirme, Türkçe karakter düzeltme ya da boşluk silme yapma; karşılaştırmada metni olduğu gibi kullan.

| Alan | Değerler | Dikkat |
|---|---|---|
| Kutu `durum` (`/kutular`, `/uyarilar`) | `toplanmalı`, `normal`, `veri yok` | **Türkçe karakterli:** `toplanmalı` noktasız **ı** ile biter (`toplanmali` değil). `veri yok` iki kelime, arada **boşluk** var (`veri_yok` değil). |
| Toplama `durum` (`son_toplama`, `/toplamalar`, "toplandı" cevabı) | `dogrulandi`, `sensor`, `dogrulanmadi` | **Türkçe karaktersiz:** `doğrulandı` değil `dogrulandi`. |
| `rol` | `yonetici`, `toplayici` | Türkçe karaktersiz. |
| Kutu `tur` (atık türü) | `genel`, `geri_donusum`, `organik`, `cam_metal` | Türkçe karaktersiz, alt çizgili. |
| Rota `yontem` | `yol_agi`, `kus_ucusu` | Türkçe karaktersiz. |
| `gercek` | `1`, `0` | Sayı (true/false değil). Kutu eklerken gövdede `true`/`false` gönderilir. |

```js
// Doğru
if (kutu.durum === "toplanmalı") { /* kırmızı */ }
if (kutu.durum === "veri yok") { /* gri */ }
if (kutu.son_toplama?.durum === "dogrulandi") { /* onaylı işareti */ }

// Yanlış: hiçbiri eşleşmez
kutu.durum === "toplanmali"; kutu.durum === "veri_yok"; toplama.durum === "doğrulandı";
```

Kullanıcıya gösterirken istediğin etiketi kullanabilirsin (ör. `dogrulandi` → "Doğrulandı"); sadece karşılaştırmada API'deki yazımı kullan. Cevaplar UTF-8.

## Roller ve yetkiler

| İşlem | Kim |
|---|---|
| Bütün `GET`'ler (`/kutular`, `/uyarilar`, `/rota`, `/rapor`, `/analiz/...`, `/kapilar`, `/yol-agi`, `/kampus-siniri`, `/kutular/{kutu_id}/gecmis`, `/ayarlar`), `/toplamalar`, `/kullanicilar` ve `/simulator` hariç | Herkes, giriş gerekmez |
| `POST /kutular/{kutu_id}/toplandi` | Yönetici, toplayıcı |
| `GET /ben`, `PUT /ben/sifre`, `POST /cikis` | Giriş yapan herkes |
| Kutu ekleme, düzenleme, pasif yapma ve geri açma; kapı taşıma; `PUT /ayarlar`; `/kullanicilar`; `GET /toplamalar`; `/simulator` | Sadece yönetici |
| `POST /olcum` | ESP32 anahtarı (`X-API-Key`) ya da yönetici |

- Hesapları yönetici açar (`POST /kullanicilar`). Kullanıcılar silinmez, pasif yapılır; böylece kimin hangi toplamayı bildirdiği kayıtta kalır.
- `401` gelirse token'ı sil ve giriş ekranına dön. `403` gelirse kullanıcının rolü o işlem için yetmiyordur.

## Giriş ve token

```
POST https://api-production-c832bc00.up.railway.app/giris
Content-Type: application/json

{"kullanici_adi": "toplayici1", "sifre": "..."}
```

Cevap (200):

```json
{"token": "q3Zt...", "token_turu": "Bearer", "kullanici_adi": "toplayici1", "rol": "toplayici", "bitis": "2026-12-28T14:05:00"}
```

- Token **7 gün** geçerli (`bitis`). Her istekte başlıkta gönderilir: `Authorization: Bearer q3Zt...`
- Kullanıcı adı büyük/küçük harf ve baştaki/sondaki boşluklar fark etmez (küçük harfe çevrilir).
- Çıkış yapınca, şifre değişince, yönetici rolü ya da aktifliği değiştirince token hemen geçersiz olur.
- Aynı kullanıcı adıyla art arda 5 hatalı denemeden sonra 60 sn beklenir (`429`, `Retry-After` başlığı).

**Token'ı saklama:**
- Mobilde güvenli depoda: iOS Keychain, Android Keystore / `flutter_secure_storage`, Expo `SecureStore`. Webde `sessionStorage` ya da `localStorage`.
- Token koda, git'e ya da `.env`'e **konmaz**, her kullanıcının kendine aittir. Uygulamada API anahtarı da yoktur.

**`.env` sadece ortama göre değişen ayarlar içindir**, örneğin API adresi. `.env` uygulamanın `.gitignore`'una eklenir, repoya örnek bir `.env.example` konur:

```
# .env.example (repoya girer). Adlara aracın istediği önek eklenir, ör. Vite'ta VITE_ATIK_API_ADRESI
ATIK_API_ADRESI=https://api-production-c832bc00.up.railway.app
```

```
# .gitignore
.env
.env.local
```

`.env` değişkenleri araca göre okunur: Vite'ta ad `VITE_` ile başlar, kodda `import.meta.env.VITE_ATIK_API_ADRESI`. Expo'da `EXPO_PUBLIC_` ile başlar. Flutter'da `--dart-define` ya da `flutter_dotenv` kullanılır.

Örnek (JavaScript, Vite):

```js
const API = import.meta.env.VITE_ATIK_API_ADRESI;

// Giriş
const cevap = await fetch(`${API}/giris`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ kullanici_adi: "toplayici1", sifre: girilenSifre }),
});
const { token, rol } = await cevap.json();
sessionStorage.setItem("token", token);

// Giriş isteyen bir istek
await fetch(`${API}/kutular/kutu3/toplandi`, {
  method: "POST",
  headers: { Authorization: `Bearer ${sessionStorage.getItem("token")}` },
});
```

## Genel kurallar

### Kutu durumları

Durum her kutunun **en son** ölçümüne göre belirlenir. Değerlerin yazımı için [Değer yazımı](#değer-yazımı-dikkat).

| Durum | Anlamı |
|---|---|
| `toplanmalı` | Doluluk **eşik (varsayılan %70) veya üstü**. Tam eşik değeri de `toplanmalı` sayılır. |
| `normal` | Doluluk eşiğin altında. |
| `veri yok` | Kutudan henüz hiç ölçüm gelmedi. |

Eşik ve tur saatleri ayarlardadır, yönetici değiştirebilir (`GET`/`PUT /ayarlar`). Değişiklik hemen geçerli olur. Bu dosyadaki örneklerde varsayılan %70 kullanıldı.

**Kutular:** `kutu1` prototipteki gerçek kutudur (`gercek: 1`). `kutu2`–`kutu10` sanal kutulardır (`gercek: 0`), verileri simülasyondur.

### Koordinat sırası (dikkat, iki farklı sıra var)

Koordinatlar ondalık derecedir: `enlem` 40.95 civarında, `boylam` 29.39 civarında.

| Nerede | Sıra | Örnek |
|---|---|---|
| API'nin kendi alanları (`enlem`, `boylam`) | Adlı alanlar | `{"enlem": 40.951631, "boylam": 29.393178}` |
| API'nin döndürdüğü çizgiler (`GET /yol-agi` ve rota çizgileri) | **`[enlem, boylam]`** | `[40.951631, 29.393178]` |
| GeoJSON: `GET /kampus-siniri` | **`[boylam, enlem]`** | `[29.393178, 40.951631]` |

GeoJSON standardı `[boylam, enlem]` sırasını kullanır. API'nin kendi çizgileri ise Leaflet gibi harita kütüphanelerinin beklediği `[enlem, boylam]` sırasıyla döner. Harita kütüphanesine GeoJSON veriyorsan GeoJSON katmanı olarak ver (sırayı kütüphane çözer). Çizgi veriyorsan `[enlem, boylam]` listesini doğrudan kullanabilirsin. İkisini karıştırırsan noktalar haritada yanlış yere (Suudi Arabistan civarına) düşer.

### Konum kuralları

- **Kutu** konumu kampüs sınırının içinde (sınırın tam üstü içeride sayılır) ve en yakın yola en fazla **30 m** uzakta olmalı.
- **Kapılar:** Toplama aracı bir kapıdan girer, kutuları toplar, aynı kapıdan çıkar. İki kapı var: `kapiA` ve `kapiB`. Kapılar sınır kontrolünden muaf, ama yol ağının üzerinde olmalı (en yakın yola en fazla **3 m**).
- Her yolun bir numarası var (`yol_no`, `ad`: `"Yol 7"` gibi). Hata mesajlarında yollar bu numarayla anılır.

### Zaman

- Format: `YYYY-MM-DDTHH:MM:SS`, örneğin `2026-12-06T18:00:00`. İstanbul saati, saat dilimi bilgisi yok.
- Ölçümün zamanını **sunucu** yazar.
- Tarih parametrelerinde sadece tarih (`2026-12-06`) de verilebilir, o günün 00:00'ı olarak alınır. Saat dilimli bir tarih verilirse (ör. sonu `Z` ile biten), İstanbul saatine çevrilir.

### Dolum hızı ve ortalamalar

Dolum hızı bir kutunun saatte kaç yüzde puan dolduğunu gösterir (birim: **puan/saat**). Art arda iki ölçüm arasındaki artıştan hesaplanır. Şunlar hesaba **katılmaz**:
- **Toplama düşüşleri:** Doluluk iki ölçüm arasında en az 50 puan düştüyse bu bir toplamadır.
- **%100'de bekleme:** Kutu doluyken artış ölçülemez, bu yüzden taşma dönemlerinde hız biraz düşük çıkar.
- **2 saatten uzun kesintiler** ve **aynı saniyedeki iki ölçüm.**

Ortalamalarda önce her kutunun kendi ortalaması alınır, sonra kutular arasında ortalama yapılır. Böylece sık ölçüm gönderen bir kutu sonucu tek başına belirlemez.

### Hata cevapları

| Kod | Ne zaman | Gövde |
|---|---|---|
| `401` | Giriş yok, token geçersiz ya da süresi dolmuş | `{"detail":"Giriş gerekli"}` |
| `403` | Giriş var ama rol yetmiyor | `{"detail":"Bu işlem için yönetici yetkisi gerekli"}` |
| `404`, `409`, `422` (bizim kontrollerimiz) | Uç noktaya göre (aşağıda) | `{"detail": "açıklama"}` |
| `422` (parametre veya gövde biçimi hatalı) | Alan eksik, tür yanlış, aralık dışında | `detail` bir liste: her elemanda hatalı alanın yeri (`loc`) ve mesajı (`msg`) |
| `429` | Art arda 5 hatalı giriş | `{"detail":"Çok fazla hatalı deneme, 60 sn sonra tekrar dene"}` |
| `503` | Kampüs sınırı veya yol dosyası okunamıyor (sadece konum kullanan uç noktalarda) | `{"detail":"Konum verisi kullanılamıyor: ..."}` |

Yetki kontrolü gövde kontrolünden önce yapılır. Biçim hatası örneği:

```json
{"detail":[{"type":"less_than_equal","loc":["body","doluluk"],"msg":"Input should be less than or equal to 100","input":150,"ctx":{"le":100.0}}]}
```

### Panel ne sıklıkla sormalı (öneri)

| Uç nokta | Aralık |
|---|---|
| `/kutular`, `/uyarilar` | 30 sn (ESP32 30 sn'de bir ölçüm gönderir). Canlı simülasyon açıkken 5 sn. |
| `/toplamalar` | 30 sn (yönetici sayfası açıkken) |
| `/simulator` | 5 sn (yönetici sayfası açıkken) |
| `/rota` | Kullanıcı isteyince ya da en sık 60 sn'de bir. Hesaplaması 0,5–1 sn sürer. |
| `/rapor` | Sadece kullanıcı isteyince (~2 sn sürer) |
| `/ayarlar`, `/kapilar`, `/yol-agi`, `/kampus-siniri` | Sayfa açılınca bir kez |

Sekme arka plandayken ya da uygulama kapalıyken sormayı durdurun.

---

## Referans

Bütün örneklerde adres bulut adresidir: `https://api-production-c832bc00.up.railway.app`. Örnek cevaplar gerçek veriden alındı; sayılar ve tarihler zamanla değişir, alanlar ve yapı aynı kalır. Uzun listelerin bir kısmı gösterildi.

### GET /

API'nin çalışıp çalışmadığını kontrol eder.

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/`

**Örnek cevap (200):**

```json
{"durum":"çalışıyor"}
```

---

### POST /giris

**Yetki:** herkes. Gövde: `kullanici_adi`, `sifre`. Örnek ve kurallar: [Giriş ve token](#giriş-ve-token).

| Kod | Ne zaman |
|---|---|
| `200` | Doğru: `{"token","token_turu","kullanici_adi","rol","bitis"}` |
| `401` | `{"detail":"Kullanıcı adı veya şifre hatalı"}` (pasif hesap da aynı cevabı alır) |
| `429` | Aynı kullanıcı adıyla art arda 5 hatalı deneme; `Retry-After` başlığındaki saniye kadar bekle |

---

### POST /cikis

**Yetki:** giriş yapan. Gövde yok. Cevap `204` (boş). Kullanılan token hemen geçersiz olur.

---

### GET /ben

**Yetki:** giriş yapan.

```json
{"kullanici_adi":"toplayici1","rol":"toplayici","aktif":true,"olusturma":"2026-12-21T00:04:32"}
```

---

### PUT /ben/sifre

**Yetki:** giriş yapan. Gövde: `eski_sifre`, `yeni_sifre` (en az 8 karakter).

```
PUT https://api-production-c832bc00.up.railway.app/ben/sifre
Content-Type: application/json
Authorization: Bearer TOKEN

{"eski_sifre": "...", "yeni_sifre": "..."}
```

Cevap `204`. Bu cihazdaki oturum açık kalır, diğer cihazlardaki oturumlar kapanır. Eski şifre yanlışsa `401` `{"detail":"Eski şifre hatalı"}`, yeni şifre kısaysa `422`.

---

### GET /kullanicilar

**Yetki:** yönetici. Şifreler hiçbir cevapta dönmez.

```json
[{"kullanici_adi":"oguz","rol":"yonetici","aktif":true,"olusturma":"2026-12-20T20:59:32"},
 {"kullanici_adi":"toplayici1","rol":"toplayici","aktif":true,"olusturma":"2026-12-21T00:04:32"}]
```

---

### POST /kullanicilar

**Yetki:** yönetici.

| Alan | Değer |
|---|---|
| `kullanici_adi` | 3–30 karakter: küçük harf, rakam, `_` `.` `-` |
| `sifre` | En az 8 karakter |
| `rol` | `yonetici` ya da `toplayici` |

```
POST https://api-production-c832bc00.up.railway.app/kullanicilar
Content-Type: application/json
Authorization: Bearer TOKEN

{"kullanici_adi": "toplayici4", "sifre": "...", "rol": "toplayici"}
```

Cevap `201`, kullanıcı (`GET /kullanicilar`'daki biçimde). Aynı ad varsa `409` `{"detail":"Bu kullanıcı adı zaten var"}`. Kurala uymayan ad, kısa şifre ya da bilinmeyen rol `422`.

---

### PUT /kullanicilar/{kullanici_adi}

**Yetki:** yönetici. Gövde: hepsi isteğe bağlı, en az biri gerekli.

| Alan | Değer |
|---|---|
| `rol` | `yonetici` ya da `toplayici` |
| `aktif` | `true` / `false` (pasif hesap giriş yapamaz) |
| `sifre` | Yeni şifre (sıfırlama), en az 8 karakter |

Cevap `200`, kullanıcı. O kullanıcının bütün oturumları kapanır.

| Kod | Ne zaman |
|---|---|
| `404` | `{"detail":"Kullanıcı bulunamadı"}` |
| `409` | Son aktif yöneticiyi pasif yapmak ya da toplayıcıya çevirmek: `{"detail":"Son aktif yönetici pasif yapılamaz ya da toplayıcıya çevrilemez"}` |
| `422` | Boş gövde, bilinmeyen rol, kısa şifre |

---

### GET /ayarlar

**Yetki:** herkes.

```json
{"esik":70,"tur_saatleri":[8,16],"toplama_eslesme_dk":15,"guncelleme":"2026-12-21T10:00:00","guncelleyen":"oguz"}
```

| Alan | Anlamı |
|---|---|
| `esik` | Doluluk bu değer ve üstündeyse kutu `toplanmalı` (1–100) |
| `tur_saatleri` | Planlı toplama turlarının saatleri (0–23, sıralı, en fazla 6) |
| `toplama_eslesme_dk` | "Toplandı" butonu ile sensör düşüşünün tek toplama sayılacağı süre, dakika (1–120) |
| `guncelleme`, `guncelleyen` | En son değişikliğin zamanı ve yapan yönetici (hiç değişmediyse `null`) |

---

### PUT /ayarlar

**Yetki:** yönetici. Gövdedeki alanların hepsi isteğe bağlı, sadece gönderilen değişir. Cevap `200`, güncel ayarlar.

```
PUT https://api-production-c832bc00.up.railway.app/ayarlar
Content-Type: application/json
Authorization: Bearer TOKEN

{"esik": 75, "tur_saatleri": [8, 12, 16]}
```

- `tur_saatleri` 1–6 farklı saat olmalı; sıralanarak kaydedilir.
- Değişiklik hemen geçerli olur: durumlar, uyarılar, rota, simülatör.
- **Rapor güncel ayarlarla hesaplanır**: eski turlar da yeni eşik ve tur saatlerine göre yeniden kurulur. Ayar geçmişi tutulmaz.
- Boş gövde, aralık dışı değer ya da tekrar eden saat `422`.

---

### GET /kutular

**Yetki:** herkes. Aktif kutuları son ölçümleri, durumları ve son toplamalarıyla listeler. Kutular numara sırasıyla gelir (`kutu1`, `kutu2`, …, `kutu10`).

**Parametreler:** `pasif` (isteğe bağlı, varsayılan `false`): `true` ise pasif kutular da gelir (yönetici ekranında geri açmak için).

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/kutular`

**Örnek cevap (200):**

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
| `enlem`, `boylam` | Konum (kampüs içinde, yol kenarında) |
| `gercek` | `1` gerçek kutu, `0` sanal kutu |
| `aktif`, `pasif_zamani` | Kutu kullanımda mı; pasifse ne zaman pasif yapıldığı (yoksa `null`). Bkz. [DELETE /kutular/{kutu_id}](#delete-kutularkutu_id) |
| `doluluk`, `zaman` | Son ölçüm. Ölçüm yoksa `null`. |
| `durum` | `toplanmalı`, `normal` ya da `veri yok` (yazımına dikkat: [Değer yazımı](#değer-yazımı-dikkat)) |
| `son_toplama` | Son 24 saatteki en son toplama `{"zaman","durum"}`, yoksa `null`. `durum`: `dogrulandi`, `sensor` ya da `dogrulanmadi`. |

`durum` sadece sensörden hesaplanır: "toplandı" butonuna basılınca sensör yeni bir ölçüm gönderene kadar `durum` değişmez. Panel bu arada `son_toplama` ile "toplandı" işareti gösterebilir.

---

### GET /uyarilar

**Yetki:** herkes. Sadece `toplanmalı` durumundaki aktif kutuları listeler. Alanlar `/kutular` ile aynı, yalnız `son_toplama` yok. Uyarı yoksa boş liste (`[]`).

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/uyarilar`

```json
[{"kutu_id":"kutu6","ad":"Sanal Kutu 6","tur":"genel","enlem":40.953426,"boylam":29.392003,"gercek":0,"aktif":true,"pasif_zamani":null,"doluluk":70.8,"zaman":"2026-12-06T18:00:00","durum":"toplanmalı"}]
```

---

### GET /kutular/{kutu_id}/gecmis

**Yetki:** herkes. Bir kutunun zaman aralığındaki ölçümleri, eskiden yeniye. Doluluk grafiği için. Pasif kutularda da çalışır.

| Ad | Yer | Zorunlu | Varsayılan | Değer |
|---|---|---|---|---|
| `kutu_id` | Adres | Evet | – | Var olan bir kutu |
| `baslangic` | Sorgu | Hayır | `bitis`'ten 24 saat önce | Tarih-saat, ör. `2026-12-06T14:00:00` |
| `bitis` | Sorgu | Hayır | Şu an | Tarih-saat |

`baslangic` ve `bitis` aralığa dahildir.

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/kutular/kutu6/gecmis?baslangic=2026-12-06T14:00:00&bitis=2026-12-06T18:00:00`

```json
{"kutu_id":"kutu6","baslangic":"2026-12-06T14:00:00","bitis":"2026-12-06T18:00:00","olcum_sayisi":5,"olcumler":[{"id":18551,"doluluk":62.7,"zaman":"2026-12-06T14:00:00"},{"id":18552,"doluluk":65.7,"zaman":"2026-12-06T15:00:00"},{"id":18553,"doluluk":66.9,"zaman":"2026-12-06T16:00:00"},{"id":18554,"doluluk":69.0,"zaman":"2026-12-06T17:00:00"},{"id":18555,"doluluk":70.8,"zaman":"2026-12-06T18:00:00"}]}
```

Aralıkta ölçüm yoksa `olcum_sayisi` 0 ve `olcumler` boş liste olur.

| Kod | Ne zaman |
|---|---|
| `404` | `{"detail":"Kutu bulunamadı"}` |
| `422` | `baslangic`, `bitis`'ten sonra: `{"detail":"baslangic, bitis'ten sonra olamaz"}`. Tarih biçimi hatalı. |

---

### POST /kutular/{kutu_id}/toplandi

**Yetki:** toplayıcı ya da yönetici. Gövde yok.

```
POST https://api-production-c832bc00.up.railway.app/kutular/kutu3/toplandi
Authorization: Bearer TOKEN
```

Cevap (201):

```json
{"bildirim_id":12,"kutu_id":"kutu3","zaman":"2026-12-21T08:10:40","kullanici_adi":"toplayici1",
 "simulator_bosaltti":false,"toplama":{"zaman":"2026-12-21T08:10:40","durum":"dogrulanmadi"}}
```

**Eşleştirme kuralı:**
- Sensör düşüşü: aynı kutuda art arda iki ölçüm arasında en az 50 puan düşüş.
- Butona basılması ile sensör düşüşü `toplama_eslesme_dk` (varsayılan 15 dk) içinde olursa (önce ya da sonra) **tek toplama** sayılır.

| Toplama durumu | Anlamı |
|---|---|
| `dogrulandi` | Hem sensör düşüşü hem buton var |
| `sensor` | Sensörle algılandı, butona basılmadı |
| `dogrulanmadi` | Butona basıldı, sensör düşüş görmedi |

- Aynı kutuya pencere içinde birden çok basılırsa (ör. iki toplayıcı) tek toplama sayılır, basanların hepsi listelenir.
- Durum sonradan değişebilir: butona basıldıktan sonra sensör düşüşü gelirse `dogrulanmadi` → `dogrulandi` olur. Panel bunu düzenli sorarak görür.
- Cevaptaki `toplama`: basıştan hemen sonraki durum. Kalıcı durum için `GET /toplamalar` ya da `/kutular`'daki `son_toplama`.
- **Sanal kutular:** Panelden başlatılan canlı simülasyon açıksa butona basılınca kutu hemen boşaltılır (`simulator_bosaltti: true`). Kutu en az 50 puan doluysa bu bir sensör düşüşü sayılır ve toplama `dogrulandi` olur. Simülasyon kapalıysa sadece kayıt tutulur.
- Hatalar: `401` giriş yok, `404` kutu yok, `409` `{"detail":"Kutu pasif"}`.

---

### GET /toplamalar

**Yetki:** yönetici. Sensör düşüşleri ve "toplandı" butonları birleşik; hiçbir toplama iki kez sayılmaz. En yeni önce gelir, pasif kutuların toplamaları da dahil.

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `gun` | Hayır | `1` | Son kaç gün, 1–365 |
| `durum` | Hayır | – | `dogrulandi`, `sensor` ya da `dogrulanmadi` |
| `kutu_id` | Hayır | – | Var olan bir kutu |

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/toplamalar?gun=1`

```json
{"gun":1,"eslesme_dk":15,
 "ozet":{"toplam":5,"dogrulandi":3,"sensor":1,"dogrulanmadi":1},
 "toplamalar":[
   {"kutu_id":"kutu3","zaman":"2026-12-21T08:11:00","durum":"dogrulandi",
    "sensor":{"once":{"doluluk":87.0,"zaman":"2026-12-21T08:10:00"},"sonra":{"doluluk":2.1,"zaman":"2026-12-21T08:11:00"}},
    "butonlar":[{"bildirim_id":12,"zaman":"2026-12-21T08:10:40","kullanici_adi":"toplayici1"}]}
 ]}
```

- `zaman`: sensör düşüşü varsa düşüşten sonraki ölçümün zamanı, yoksa ilk butonun zamanı.
- `sensor`: sadece buton olan kayıtlarda `null`. `butonlar`: sadece sensör olan kayıtlarda boş liste.
- `ozet` süzgece göre sayılır.
- Hatalar: `401`, `403` (toplayıcı), `404` kutu yok, `422` `gun`/`durum` hatalı.

---

### POST /kutular

**Yetki:** yönetici. Yeni kutu ekler.

| Alan | Zorunlu | Değer |
|---|---|---|
| `kutu_id` | Evet | Yeni kimlik. Sadece harf, rakam, `_` ve `-` (en fazla 50 karakter), ör. `"kutu11"` |
| `ad` | Evet | Kutunun adı, ör. `"Kutu 11"` |
| `enlem`, `boylam` | Evet | Konum (bkz. [Konum kuralları](#konum-kuralları)) |
| `tur` | Hayır | `genel` (varsayılan), `geri_donusum`, `organik`, `cam_metal` |
| `gercek` | Hayır | `true` gerçek kutu, `false` sanal kutu. Varsayılan `false` |

```
POST https://api-production-c832bc00.up.railway.app/kutular
Content-Type: application/json
Authorization: Bearer TOKEN

{"kutu_id": "kutu11", "ad": "Kutu 11", "tur": "geri_donusum", "gercek": true, "enlem": 40.950623, "boylam": 29.388827}
```

Cevap (201): eklenen kutu ve en yakın yol (`mesafe_m`: metre).

```json
{"kutu_id":"kutu11","ad":"Kutu 11","tur":"geri_donusum","enlem":40.950623,"boylam":29.388827,"gercek":1,"aktif":true,"pasif_zamani":null,"en_yakin_yol":{"yol_no":11,"ad":"Yol 11","mesafe_m":6.0}}
```

| Kod | Ne zaman |
|---|---|
| `409` | `{"detail":"Bu kutu_id zaten var"}` |
| `422` | Kampüs dışında: `{"detail":"Konum kampüs sınırı dışında"}` |
| `422` | Yola uzak: `{"detail":"Konum en yakın yoldan 30 m'den uzak (en yakın: Yol 11, 49.6 m)"}` |
| `422` | Zorunlu alan eksik, `kutu_id` biçimi hatalı, `tur` listede yok, `enlem` −90…90 / `boylam` −180…180 dışında |
| `503` | Sınır veya yol dosyası okunamıyor |

---

### PUT /kutular/{kutu_id}

**Yetki:** yönetici. Kutunun adını, türünü ya da konumunu değiştirir. Sadece gönderilen alanlar değişir, ölçümler aynı kalır. Pasif kutu da düzenlenebilir.

| Alan | Değer |
|---|---|
| `ad` | Yeni ad (1–100 karakter) |
| `tur` | `genel`, `geri_donusum`, `organik` ya da `cam_metal` |
| `enlem`, `boylam` | Yeni konum, **ikisi birlikte** |

Hepsi isteğe bağlı, en az biri gerekli.

```
PUT https://api-production-c832bc00.up.railway.app/kutular/kutu3
Content-Type: application/json
Authorization: Bearer TOKEN

{"tur": "geri_donusum", "enlem": 40.951534, "boylam": 29.386647}
```

Cevap (200):

```json
{"kutu_id":"kutu3","ad":"Sanal Kutu 3","tur":"geri_donusum","enlem":40.951534,"boylam":29.386647,"gercek":0,"aktif":true,"pasif_zamani":null,"en_yakin_yol":{"yol_no":19,"ad":"Yol 19","mesafe_m":5.7}}
```

| Kod | Ne zaman |
|---|---|
| `404` | `{"detail":"Kutu bulunamadı"}` |
| `422` | Konum kampüs dışında veya yola 30 m'den uzak (mesajlar `POST /kutular` ile aynı). Boş gövde, tek başına `enlem` ya da `boylam`, `tur` listede yok, `ad` boş. |
| `503` | Sınır veya yol dosyası okunamıyor |

---

### DELETE /kutular/{kutu_id}

**Yetki:** yönetici. Kutuyu **pasif yapar**, silmez.

```json
{"kutu_id":"kutu6","ad":"Sanal Kutu 6","tur":"genel","enlem":40.953426,"boylam":29.392003,"gercek":0,"aktif":false,"pasif_zamani":"2026-12-20T20:58:17"}
```

**Pasif kutu:**
- `/kutular` (varsayılan), `/uyarilar`, `/rota` ve simülatörde görünmez. `GET /kutular?pasif=true` ile görünür.
- Geçmişi (`/kutular/{kutu_id}/gecmis`), dolum hızı sıralaması (`aktif: false` ile) ve rapordaki ölçüm, toplama ve taşmaları kalır. Rapordaki turlarda sadece pasif yapılmadan önceki turlarda sayılır.
- Ölçüm (`POST /olcum`) ya da "toplandı" gelirse `409` `{"detail":"Kutu pasif"}`.
- Geri açılınca `pasif_zamani` silinir. Pasiflik geçmişi tutulmadığı için kutu raporda o andan sonra bütün turlarda sayılır (pasif kaldığı aralık dahil).

Hatalar: `404` kutu yok, `409` `{"detail":"Kutu zaten pasif"}`.

---

### POST /kutular/{kutu_id}/aktif

**Yetki:** yönetici. Pasif kutuyu geri açar (`aktif: true`, `pasif_zamani: null`). Gövde yok. Cevap `DELETE` ile aynı biçimde. Hatalar: `404` kutu yok, `409` `{"detail":"Kutu zaten aktif"}`.

---

### GET /kapilar

**Yetki:** herkes. Kampüs kapıları. Toplama aracı bir kapıdan girip aynı kapıdan çıkar.

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/kapilar`

```json
[
  {"kapi_id":"kapiA","ad":"Kapı A","enlem":40.951631,"boylam":29.393178,"en_yakin_yol":{"yol_no":1,"ad":"Yol 1","mesafe_m":0.0}},
  {"kapi_id":"kapiB","ad":"Kapı B","enlem":40.950478,"boylam":29.392188,"en_yakin_yol":{"yol_no":12,"ad":"Yol 12","mesafe_m":0.0}}
]
```

Hata: `503` (yol dosyası okunamıyor).

---

### PUT /kapilar/{kapi_id}

**Yetki:** yönetici. Kapının konumunu değiştirir. Kapı kampüs sınırının dışında olabilir, ama yol ağının üzerinde olmalı. Gövde: `enlem` ve `boylam` (ikisi de zorunlu).

```
PUT https://api-production-c832bc00.up.railway.app/kapilar/kapiA
Content-Type: application/json
Authorization: Bearer TOKEN

{"enlem": 40.951631, "boylam": 29.393178}
```

Cevap (200): güncellenen kapı ve en yakın yol (`GET /kapilar` ile aynı alanlar).

| Kod | Ne zaman |
|---|---|
| `404` | `{"detail":"Kapı bulunamadı"}` |
| `422` | Yol üzerinde değil: `{"detail":"Kapı yol ağının üzerinde değil (en yakın: Yol 23, 6.0 m; en fazla 3 m olabilir)"}`. `enlem`/`boylam` eksik ya da aralık dışında. |
| `503` | Yol dosyası okunamıyor |

---

### GET /kampus-siniri

**Yetki:** herkes. Kampüs sınırı, GeoJSON `FeatureCollection` (içinde tek `Polygon`). **Dikkat:** GeoJSON'da koordinat sırası `[boylam, enlem]`.

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/kampus-siniri`

```json
{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"ad":"İstanbul Okan Üniversitesi kampüs sınırı","kaynak":"OpenStreetMap way 246596928"},"geometry":{"type":"Polygon","coordinates":[[[29.3864611,40.9516061],[29.3872899,40.9500169]]]}}]}
```

Hata: `503` (sınır dosyası okunamıyor).

---

### GET /yol-agi

**Yetki:** herkes. Kampüs yol ağı ve özeti; yolları haritada çizmek için. Çizgiler **`[enlem, boylam]`** sırasında.

- Bütün yollar çift yönlü. Araç hızı 20 km/sa (süre = uzunluk / hız).
- Bir yolun ucu başka bir yola 3 m'den yakınsa iki yol bağlı sayılır. Uçlarından uzakta kesişen yollar bağlı **sayılmaz** (köprü veya alt geçit olabilir) ve `uyarilar`'a yazılır.
- Kutular ve kapılar en yakın yol üzerindeki noktaya bağlanır.

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/yol-agi`

```json
{"yol_sayisi":32,"toplam_uzunluk_m":3504.4,"arac_hizi_kmsa":20,"bagli_parca_sayisi":1,
 "ulasilamayan_yollar":{"kapiA":[],"kapiB":[]},"uyarilar":[],
 "yollar":[{"yol_no":1,"ad":"Yol 1","uzunluk_m":36.3,"cizgi":[[40.951631,29.393178],[40.951717,29.393068]]}]}
```

| Alan | Anlamı |
|---|---|
| `yol_sayisi`, `toplam_uzunluk_m` | Yol sayısı ve toplam uzunluk (metre) |
| `arac_hizi_kmsa` | Süre hesabında kullanılan hız |
| `bagli_parca_sayisi` | Ağ kaç kopuk parçadan oluşuyor. `1` ise her yol birbirine bağlı. |
| `ulasilamayan_yollar` | Her kapı için o kapıdan ulaşılamayan yol numaraları. Boş liste: her yola ulaşılıyor. |
| `uyarilar` | Bağlanmamış kesişmeler (yollar numarasıyla) |
| `yollar` | Her yolun numarası, adı, uzunluğu ve çizgisi (`[enlem, boylam]` listesi) |

Hata: `503` (yol dosyası okunamıyor).

---

### GET /rota

**Yetki:** herkes. Toplama aracının rotası: araç bir kapıdan girer, **toplanmalı** kutuları toplar, **aynı kapıdan** çıkar. Rota her istekte yeniden hesaplanır (0,5–1 sn).

- Süre, mesafe ve çizgi gerçek kampüs yollarından gelir. Araç hızı 20 km/sa.
- Rota **süreye göre** optimize edilir: her kapı için önce en yakın komşu yöntemiyle bir tur kurulur, sonra OR-Tools bu turu iyileştirir. Toplam süresi kısa olan kapı seçilir.
- Kutu, en yakın yol üzerindeki noktadan toplanır. Kutu ile yol arası (`yola_uzaklik_m`) araç süresine eklenmez.
- Yol dosyası okunamazsa kuş uçuşu kullanılır (`yontem: "kus_ucusu"`). İki nokta arasında yol yoksa sadece o ayak kuş uçuşu olur. İki durumda da `uyarilar`'da yazar.
- Pasif kutular rotaya girmez.

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/rota`

**Örnek cevap (200):** O an sadece `kutu6` toplanmalıydı.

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
| `cizgi` | Rotanın tamamı, **`[enlem, boylam]`** listesi |
| `karsilastirma.kapilar` | İki kapıdan yapılan rotaların toplamı, seçilen işaretli |
| `karsilastirma.en_yakin_komsu` | OR-Tools'tan önceki başlangıç turu; `ortools_iyilestirme_yuzde`: OR-Tools'un kazandırdığı süre (%) |

**Rota verimliliği** (hedef ≥ %30):
- `tum_kutular` (A): **bütün** aktif kutular (`veri yok` olanlar dahil), optimize rota.
- `sadece_toplanmali` (B): asıl rota.
- `sure_verimliligi_yuzde` = (A − B) / A × 100, süreye göre. `mesafe_verimliligi_yuzde` aynı hesabın mesafeyle yapılanı. `hedefe_ulasildi`: süre verimliliği ≥ %30 mu.
- `numara_sirasi`: bütün kutular numara sırasıyla (kutu1 → kutu10), üçüncü bilgi.
- Toplanacak kutu yoksa verimlilik alanları `null` olur. Bütün kutular toplanmalıysa %0 olur. Dönem ortalaması için `GET /rapor`.

Hata dönmez: yol dosyası okunamazsa bile 200 döner ve kuş uçuşu kullanılır.

---

### GET /analiz/saatlik

**Yetki:** herkes. Saatlere göre ortalama doluluk ve ortalama dolum hızı; atık oluşum örüntüsü (öğlen hızlı, gece yavaş).

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `tur` | Hayır | `profil` | `profil`: günün her saati (0–23) için tüm günlerin ortalaması. `seri`: her takvim saati için ayrı değer (ör. `2026-12-06T13:00`). |
| `kutu_id` | Hayır | Tüm kutular | Verilirse sadece o kutu |
| `gun` | Hayır | `14` | Son kaç gün, 1–365 |

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/analiz/saatlik?tur=profil&gun=14`

```json
{"donem":"saatlik","tur":"profil","gun":14,"kutu_id":null,"dolum_hizi_birimi":"puan/saat","veriler":[
  {"saat":3,"ortalama_doluluk":45.94,"ortalama_dolum_hizi":0.3,"kutu_sayisi":9},
  {"saat":12,"ortalama_doluluk":42.82,"ortalama_dolum_hizi":5.87,"kutu_sayisi":9},
  {"saat":20,"ortalama_doluluk":40.03,"ortalama_dolum_hizi":1.49,"kutu_sayisi":9}
]}
```

**`tur=seri` örneği:** `GET https://api-production-c832bc00.up.railway.app/analiz/saatlik?tur=seri&kutu_id=kutu6&gun=1`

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
| `ortalama_dolum_hizi` | puan/saat. Hesaplanamıyorsa `null` (ör. son saatte henüz sonraki ölçüm yok). |
| `kutu_sayisi` | O satıra verisi giren kutu sayısı |

Sadece verisi olan saatler listelenir. Hiç veri yoksa `veriler` boş liste.

| Kod | Ne zaman |
|---|---|
| `404` | `kutu_id` verilmiş ama kutu yok |
| `422` | `tur` `seri` ya da `profil` değil; `gun` 1–365 arası tam sayı değil |

---

### GET /analiz/gunluk

**Yetki:** herkes. Günlere göre ortalama doluluk ve dolum hızı (hafta içi / hafta sonu farkı). Parametreler ve hata kodları `/analiz/saatlik` ile aynı.

| `tur` | Ne döner |
|---|---|
| `profil` (varsayılan) | Haftanın her günü: `gun` (0 = Pazartesi … 6 = Pazar) ve `gun_adi` (`Pzt`, `Sal`, `Çar`, `Per`, `Cum`, `Cmt`, `Paz`) |
| `seri` | Her tarih için bir satır: `tarih` (`YYYY-MM-DD`). İlk ve son gün kısmi olabilir. |

`ortalama_dolum_hizi` burada da **puan/saat** birimindedir (günlük toplam değil).

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/analiz/gunluk`

```json
{"donem":"gunluk","tur":"profil","gun":14,"kutu_id":null,"dolum_hizi_birimi":"puan/saat","veriler":[
  {"gun":0,"gun_adi":"Pzt","ortalama_doluluk":41.25,"ortalama_dolum_hizi":2.65,"kutu_sayisi":9},
  {"gun":5,"gun_adi":"Cmt","ortalama_doluluk":41.52,"ortalama_dolum_hizi":1.13,"kutu_sayisi":9},
  {"gun":6,"gun_adi":"Paz","ortalama_doluluk":39.96,"ortalama_dolum_hizi":1.12,"kutu_sayisi":9}
]}
```

**`tur=seri` örneği:** `GET https://api-production-c832bc00.up.railway.app/analiz/gunluk?tur=seri&gun=3`

```json
{"donem":"gunluk","tur":"seri","gun":3,"kutu_id":null,"dolum_hizi_birimi":"puan/saat","veriler":[
  {"tarih":"2026-12-03","ortalama_doluluk":47.7,"ortalama_dolum_hizi":1.48,"kutu_sayisi":9},
  {"tarih":"2026-12-04","ortalama_doluluk":44.53,"ortalama_dolum_hizi":2.7,"kutu_sayisi":9}
]}
```

---

### GET /analiz/dolum-hizi

**Yetki:** herkes. Kutular ortalama dolum hızına göre, **en hızlı dolan önce**. Verisi olmayan kutular (`ortalama_dolum_hizi: null`) sonda. Pasifler dahil bütün kutular listelenir (`aktif` alanıyla).

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `gun` | Hayır | `14` | Son kaç gün, 1–365 |

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/analiz/dolum-hizi`

```json
{"gun":14,"dolum_hizi_birimi":"puan/saat","kutular":[
  {"kutu_id":"kutu10","ad":"Sanal Kutu 10","gercek":0,"aktif":true,"ortalama_dolum_hizi":3.53,"sira":1},
  {"kutu_id":"kutu9","ad":"Sanal Kutu 9","gercek":0,"aktif":true,"ortalama_dolum_hizi":3.2,"sira":2},
  {"kutu_id":"kutu1","ad":"Kutu 1","gercek":1,"aktif":true,"ortalama_dolum_hizi":null,"sira":10}
]}
```

Hata: `422` (`gun` 1–365 arası tam sayı değil).

---

### GET /rapor

**Yetki:** herkes. Dönem raporu: ölçüm ve toplama sayıları, taşma oranı, tur başına rota verimliliği, çevresel ve ekonomik etki ve sistem çalışma süresi. Sanal kutuların verileri simülasyondur. ~2 sn sürer.

| Ad | Zorunlu | Varsayılan | Değer |
|---|---|---|---|
| `gun` | Hayır | `14` | Son kaç gün, 1–365 |
| `detay` | Hayır | `false` | `true` ise her turun listesi (`turlar.liste`) de döner |

**Nasıl hesaplanır:**
- **Güncel ayarlarla:** `ayarlar` alanında kullanılan eşik ve tur saatleri yazar. Ayar değişirse eski turlar da yeni ayarlara göre yeniden kurulur.
- **Toplama:** Sensör düşüşü (art arda iki ölçüm arasında en az 50 puan) ve "toplandı" butonu birleşik sayılır; eşleşme penceresi içindeyse tek toplamadır. `toplamalar` içinde durumlara göre dağılım (`dogrulandi`, `sensor`, `dogrulanmadi`) da verilir.
- **Taşma** (hedef ≤ %5):
  - `kutu_gun_orani_yuzde` **ana rakamdır**: ölçümü olan (kutu, gün) çiftlerinin yüzde kaçında en az bir ölçüm %100'e ulaştı.
  - `tasma_suresi_orani_yuzde`: kutular gözlenen sürenin yüzde kaçında taşmış hâldeydi. 2 saatten uzun ölçüm boşlukları katılmaz.
- **Turlar:** Tur kaydı tutulmaz; turlar dönemdeki planlı tur saatlerinden (ayarlardan, varsayılan 08:00 ve 16:00) yeniden kurulur.
  - Her turda kutunun durumuna, tur anına kadar (o an dahil) gelen son ölçüme bakılır. Bu ölçüm tam tur anında yazılmış bir toplama düşüşüyse, ondan önceki dolu değer kullanılır.
  - Toplanmalı kutu olmayan tur **boş tur** sayılır; o turda araç tura çıkmaz. **Ortalama verimlilik sadece dolu turlardan hesaplanır**, boş tur sayısı ayrıca verilir.
  - Her turda A (bütün kutular) ve B (sadece toplanmalı) `GET /rota` ile aynı yöntemle hesaplanır. Turlar sadece sensör ölçümlerinden kurulur.
  - Pasif kutu sadece pasif yapılmadan önceki turlarda sayılır. `kutular` listesinde pasifler de `aktif: false` ile durur.
  - Kutuların ve yolların **bugünkü** hâli kullanılır (geçmiş konumlar saklanmıyor).
- **Toplamlar:** `optimize`: dolu turların rotalarının toplamı. `tum_kutular` ve `numara_sirasi`: her planlı turda araç bütün kutulara gitseydi. `cevre_ve_maliyet` bu km'lerden hesaplanır.
- **Çalışma süresi** (hedef ≥ %99):
  - `api`: API açıkken dakikada bir "çalışıyorum" kaydı yazılır. Oran, açık kalınan sürenin döneme bölünmesidir (ilk kayıttan itibaren). API çökerse en fazla 1 dakika kayıp sayılır.
  - `veri_surekliligi`: gerçek kutularda 60 saniyelik dilimlerin yüzde kaçında ölçüm geldi (ilk ölçümden itibaren). Sensör, ağ ve API'yi birlikte ölçer.

**Çevresel ve ekonomik etki (`cevre_ve_maliyet`):** Dönemin toplam km'si yakıta/enerjiye, CO₂e'ye ve TL'ye çevrilir. `senaryolar` içinde üç anahtar var:

| Senaryo | Araç | Rota |
|---|---|---|
| `mevcut` | KUBA Pikap 200 MAX (benzinli) | Her planlı turda bütün kutular |
| `akilli_rota` | KUBA Pikap 200 MAX (benzinli) | Sadece toplanmalı kutular, dolu turlar |
| `onerilen` | KEYU KYHW04-1 (elektrikli) | Sadece toplanmalı kutular, dolu turlar |

Her senaryonun alanları:

| Alan | Birim | Anlamı |
|---|---|---|
| `arac`, `rota` | – | Araç adı; `tum_kutular` ya da `sadece_toplanmali` |
| `km` | km | Dönemdeki toplam yol |
| `yakit_l` | L | Benzin; sadece `mevcut` ve `akilli_rota`'da var |
| `enerji_kwh` | kWh | Elektrik; sadece `onerilen`'de var (`yakit_l` yerine) |
| `co2e_kg` | kg CO₂e | Emisyon |
| `maliyet_tl` | TL | Sadece yakıt/enerji maliyeti |
| `tasarruf.co2e_yuzde`, `tasarruf.maliyet_yuzde` | % | `mevcut`'a göre azalma. `mevcut`'ta `tasarruf` `null`; km 0 ise yüzdeler `null` |
| `yillik` | aynı birimler | `km`, `yakit_l`/`enerji_kwh`, `co2e_kg`, `maliyet_tl`: dönem sonucu × 365 / `gun` |

Bölümün diğer alanları: `varsayimlar` (her sabit için `ad`, `deger`, `birim`, `kaynak`), `notlar` (metin listesi; panelde sonuçların altında gösterilmeli) ve `uyarilar` (metin listesi, boş olabilir). Bir kutunun ölçümleri dönemi kapsamıyorsa ya da rota kuş uçuşu hesaplandıysa `uyarilar`'da yazar; doluysa sonuçların yanında gösterin, tasarruf yanlış çıkmış olabilir.

```json
"cevre_ve_maliyet":{"senaryolar":{
  "mevcut":{"arac":"KUBA Pikap 200 MAX (benzinli)","rota":"tum_kutular","km":71.36,"yakit_l":2.497,"co2e_kg":5.744,"maliyet_tl":193.08,"tasarruf":null,"yillik":{"km":1860.33,"yakit_l":65.112,"co2e_kg":149.757,"maliyet_tl":5033.78}},
  "akilli_rota":{"arac":"KUBA Pikap 200 MAX (benzinli)","rota":"sadece_toplanmali","km":35.54,"yakit_l":1.244,"co2e_kg":2.861,"maliyet_tl":96.18,"tasarruf":{"co2e_yuzde":50.2,"maliyet_yuzde":50.2},"yillik":{"km":926.68,"yakit_l":32.434,"co2e_kg":74.598,"maliyet_tl":2507.46}},
  "onerilen":{"arac":"KEYU KYHW04-1 (elektrikli)","rota":"sadece_toplanmali","km":35.54,"enerji_kwh":5.971,"co2e_kg":2.854,"maliyet_tl":35.41,"tasarruf":{"co2e_yuzde":50.3,"maliyet_yuzde":81.7},"yillik":{"km":926.68,"enerji_kwh":155.683,"co2e_kg":74.416,"maliyet_tl":923.2}}},
 "varsayimlar":[{"ad":"Benzin fiyatı (vergiler dahil)","deger":77.31,"birim":"TL/L","kaynak":"..."}],
 "notlar":["..."],"uyarilar":[]}
```

**Örnek istek:** `GET https://api-production-c832bc00.up.railway.app/rapor?detay=true`

**Örnek cevap (200):** 10 kutudan 2'si ve 28 turdan 2'si (biri boş tur) gösteriliyor. `cevre_ve_maliyet` yukarıda ayrıca verildi.

```json
{"donem":{"gun":14,"baslangic":"2026-11-22T23:42:04","bitis":"2026-12-06T23:42:04"},"not":"Sanal kutuların (gercek = 0) verileri simülasyondur.",
 "ayarlar":{"esik":70,"tur_saatleri":[8,16],"not":"Güncel ayarlarla hesaplandı: eski turlar da bugünkü eşik ve tur saatlerine göre kurulur."},
 "olcumler":{"toplam":3057,"gercek":0,"sanal":3057},
 "toplamalar":{"toplam":78,"gercek":0,"sanal":78,"dogrulandi":0,"sensor":78,"dogrulanmadi":0,"eslesme_dk":15,"tanim":"Sensör düşüşü (...) ve 'toplandı' butonu, 15 dk içindeyse tek toplama. ..."},
 "tasma":{"kutu_gun_orani_yuzde":8.73,"tasan_kutu_gun":11,"kutu_gun":126,"tasma_suresi_orani_yuzde":0.47,"hedef_yuzde":5,"hedefe_ulasildi":false,"tanim":"..."},
 "kutular":[
  {"kutu_id":"kutu1","gercek":1,"aktif":true,"olcum_sayisi":0,"toplama_sayisi":0,"tasan_kutu_gun":0,"kutu_gun":0,"tasma_suresi_orani_yuzde":null},
  {"kutu_id":"kutu10","gercek":0,"aktif":true,"olcum_sayisi":343,"toplama_sayisi":12,"tasan_kutu_gun":9,"kutu_gun":14,"tasma_suresi_orani_yuzde":3.18}],
 "turlar":{"tur_saatleri":[8,16],"esik":70,"yontem":"yol_agi","uyarilar":[],"planli_tur_sayisi":28,"dolu_tur_sayisi":26,"bos_tur_sayisi":2,"ortalama_toplanan_kutu":3.0,"ortalama_sure_verimliligi_yuzde":45.6,"ortalama_mesafe_verimliligi_yuzde":45.6,"hedef_yuzde":30,"hedefe_ulasildi":true,
  "toplam":{"optimize":{"sure_sn":6485.6,"mesafe_m":36031.8},"tum_kutular":{"sure_sn":12843.6,"mesafe_m":71355.2},"numara_sirasi":{"sure_sn":29660.4,"mesafe_m":164782.8}},
  "tum_kutular_rotasi":{"kapi_id":"kapiA","kutu_sayisi":10,"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4,"sira":["kutu10","kutu1","kutu8","kutu3","kutu6","kutu2","kutu5","kutu7","kutu9","kutu4"]},
  "numara_sirasi_rotasi":{"kapi_id":"kapiA","kutu_sayisi":10,"toplam_sure_sn":1059.3,"toplam_mesafe_m":5885.1,"sira":["kutu1","kutu2","kutu3","kutu4","kutu5","kutu6","kutu7","kutu8","kutu9","kutu10"]},
  "not":"...",
  "liste":[
   {"zaman":"2026-11-23T08:00:00","bos_tur":true,"toplanmali_kutular":[],"tum_kutular":{"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4},"sadece_toplanmali":null,"sure_verimliligi_yuzde":null,"mesafe_verimliligi_yuzde":null},
   {"zaman":"2026-11-23T16:00:00","bos_tur":false,"toplanmali_kutular":["kutu6","kutu9","kutu10"],"tum_kutular":{"toplam_sure_sn":458.7,"toplam_mesafe_m":2548.4},"sadece_toplanmali":{"kapi_id":"kapiA","toplam_sure_sn":292.7,"toplam_mesafe_m":1626.0,"sira":["kutu10","kutu6","kutu9"]},"sure_verimliligi_yuzde":36.2,"mesafe_verimliligi_yuzde":36.2}]},
 "calisma_suresi":{"hedef_yuzde":99,"api":{"olcum_baslangici":"2026-12-06T23:39:27","sure_yuzde":98.73,"kesinti_sayisi":1,"en_uzun_kesinti_sn":2},"api_hedefe_ulasildi":false,"veri_surekliligi":[{"kutu_id":"kutu1","ilk_olcum":null,"sure_yuzde":null,"not":"Henüz ölçüm yok"}],"not":"..."}}
```

Hata: `422` (`gun` 1–365 arası tam sayı değil, `detay` `true`/`false` değil). Yol dosyası okunamazsa hata dönmez: turlar kuş uçuşu ile hesaplanır ve `turlar.uyarilar`'da yazar.

---

### GET /simulator

**Yetki:** yönetici (bütün `/simulator` uç noktaları gibi; toplayıcı `403`, girişsiz `401`).

Simülasyon API'nin içinde çalışır, kimsenin bilgisayarı açık kalmak zorunda değil. Sadece **aktif sanal kutular** dolar; gerçek kutuya (`kutu1`) hiç yazmaz.

```json
{"calisiyor":true,"hiz":60,"otomatik_tur":true,"aralik_sn":5,
 "baslangic":"2026-12-28T14:00:00","sim_saati":"2026-12-29T02:00:00","otomatik_durma":"2026-12-28T16:00:00",
 "kutular":{"kutu2":33.1,"kutu3":67.6}}
```

| Alan | Anlamı |
|---|---|
| `calisiyor` | Çalışmıyorken `false`, diğer alanlar `null`, `kutular` boş |
| `hiz` | Simülasyon saatinin hızı (1 = gerçek saat, 60 = 1 gerçek dakika 1 simülasyon saati) |
| `otomatik_tur` | Ayarlardaki tur saatlerinde (simülasyon saatine göre) kendiliğinden tur |
| `aralik_sn` | Ölçüm yazma aralığı: hız 1'de 60 sn, hızlıda 5 sn |
| `sim_saati` | Simülasyon saati (dolum ve turlar buna göre) |
| `otomatik_durma` | Hız 1'den büyükse 2 saat sonra kendiliğinden durur; hız 1'de `null` |
| `kutular` | Sanal kutuların anlık doluluğu |

- API yeniden başlarsa (yeni sürüm yayını dahil) simülasyon durur.
- Çalışırken pasif yapılan kutu bırakılır; geri açılan ya da yeni eklenen sanal kutu bir sonraki adımda katılır.

---

### POST /simulator/baslat

**Yetki:** yönetici. Gövde isteğe bağlı (gövdesiz de olur):

| Alan | Varsayılan | Değer |
|---|---|---|
| `hiz` | `1` | 1–120. Sunum için 60. |
| `otomatik_tur` | `true` | `false`: tur sadece `POST /simulator/tur` ile |

```
POST https://api-production-c832bc00.up.railway.app/simulator/baslat
Content-Type: application/json
Authorization: Bearer TOKEN

{"hiz": 60}
```

Cevap `200`, durum. Zaten çalışıyorsa `409` `{"detail":"Simülasyon zaten çalışıyor"}`, `hiz` aralık dışında `422`.

**Hızlı simülasyon verisi analizleri bozar** (kayıtların zamanını gerçek saat yazar, dolum hızlı olur). Gösterimden sonra `POST /simulator/gecmis` ile veriyi yenile.

---

### POST /simulator/durdur

**Yetki:** yönetici. Cevap `200`, durum. Çalışmıyorsa da `200`.

---

### POST /simulator/tur

**Yetki:** yönetici. Eşik ve üstü sanal kutuları hemen boşaltır.

```json
{"toplanan":[{"kutu_id":"kutu4","once":75.0,"sonra":2.7}]}
```

Simülasyon çalışmıyorsa `409` `{"detail":"Simülasyon çalışmıyor"}`.

---

### POST /simulator/gecmis

**Yetki:** yönetici. Sanal kutuların ölçümlerini silip son 14 günün saatlik verisini yeniden üretir. Gerçek kutuya dokunmaz. Canlı simülasyon açıksa önce durdurulur. Birkaç saniye sürebilir.

```json
{"silinen":3139,"yazilan":3111,"toplama":78,"tasma":15,"kutu_sayisi":9,"pasif_atlanan":[],
 "baslangic":"2026-12-06T23:00:00","bitis":"2026-12-20T23:00:00","durdurulan_canli":true}
```

| Alan | Anlamı |
|---|---|
| `silinen`, `yazilan` | Silinen eski ve yazılan yeni sanal ölçüm sayısı |
| `toplama`, `tasma` | Üretilen veride toplama ve taşma olayı sayısı |
| `kutu_sayisi`, `pasif_atlanan` | Veri üretilen sanal kutu sayısı; pasif olduğu için atlananlar (onların eski verisi de silinir) |
| `durdurulan_canli` | Canlı simülasyon açıktı ve durduruldu mu |

---

### POST /olcum

**Yetki:** ESP32 anahtarı (`X-API-Key` başlığı) ya da yönetici girişi. ESP32 (ve simülatör) kullanır; panelin normalde ihtiyacı yok.

| Alan | Zorunlu | Değer |
|---|---|---|
| `kutu_id` | Evet | Var olan, aktif bir kutu |
| `doluluk` | Evet | 0–100 arası sayı (ondalık olabilir) |

Zamanı sunucu yazar; gövdede başka alan (ör. `zaman`) gönderilirse yok sayılır.

```
POST https://api-production-c832bc00.up.railway.app/olcum
Content-Type: application/json
X-API-Key: ANAHTAR

{"kutu_id": "kutu1", "doluluk": 45.5}
```

Cevap (201):

```json
{"id":19950,"kutu_id":"kutu1","doluluk":45.5,"zaman":"2026-12-06T19:49:50"}
```

| Kod | Ne zaman |
|---|---|
| `401` | ESP32 anahtarı yok ya da yanlış, yönetici girişi de yok: `{"detail":"ESP32 anahtarı (X-API-Key) ya da yönetici girişi gerekli"}` |
| `403` | Token var ama kullanıcı yönetici değil |
| `404` | `{"detail":"Kutu bulunamadı"}` |
| `409` | `{"detail":"Kutu pasif"}` |
| `422` | `doluluk` 0'dan küçük ya da 100'den büyük, sayı değil ya da yok; `kutu_id` eksik; JSON bozuk |
