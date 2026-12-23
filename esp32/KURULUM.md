# ESP32 sensör kurulumu

Gerçek kutu (`kutu1`) için ESP32 + HC-SR04 kodu. ESP32 doluluğu ölçer ve telefonun hotspot'u üzerinden buluttaki API'ye HTTPS ile gönderir (`POST /olcum`). Genel tanıtım için [README](../README.md), API ve bulut için [docs/YONETIM.md](../docs/YONETIM.md).

## Dosyalar

| Dosya | İçerik |
|---|---|
| `atik_sensor/atik_sensor.ino` | Ana kod: ölçüm, Wi-Fi, HTTPS gönderim, deep sleep |
| `atik_sensor/ayarlar.h` | Pinler, kutu derinliği, kutu kimliği, gönderim aralığı, demo modu, deep sleep |
| `atik_sensor/gizli.example.h` | `gizli.h` için boş şablon |
| `atik_sensor/gizli.h` | Wi-Fi adı/şifresi, API adresi, ESP32 anahtarı. **Git'e girmez**, herkes kendi kopyasını doldurur. |
| `atik_sensor/sertifika.h` | Let's Encrypt kök sertifikaları (HTTPS doğrulaması için, gizli değil) |

## Donanım ve bağlantı

- Kart: **ESP-32U** (ESP32-WROOM-32U, harici antenli).
- Sensör: **HC-SR04**, 5V ile beslenir.

| HC-SR04 | ESP32 | Not |
|---|---|---|
| VCC | VIN (5V) | Kart USB'den ya da 5V kaynaktan beslenirken VIN'de ~5V olur |
| GND | GND | |
| TRIG | GPIO5 | 3,3V tetik HC-SR04 için yeterli |
| ECHO | GPIO18 | **Voltaj bölücü üzerinden** (aşağıda) |

### ECHO voltaj bölücü

HC-SR04 5V ile beslendiği için ECHO çıkışı 5V verir. ESP32 pinleri en çok 3,3V kaldırır, ECHO doğrudan bağlanırsa pin zarar görebilir.

```
HC-SR04 ECHO ──[ 1 kΩ ]──┬── GPIO18
                          │
                       [ 2 kΩ ]
                          │
                         GND
```

GPIO18'deki gerilim: 5V × 2k / (1k + 2k) ≈ 3,3V.

### Anten

ESP-32U'da kart üstünde anten **yok**. Harici antenin U.FL konnektörüne takılı olması şart: antensiz Wi-Fi ya hiç bağlanmaz ya da çok zayıf çeker. Konnektör küçük ve hassas; dik bastırarak tak, kabloyu çekiştirme.

### Sensörün yerleşimi

Sensör kapağın iç tarafına, kutunun ortasına, aşağı bakacak şekilde takılır. Kutu duvarlarından yeterince uzak olmalı (ses konisi yaklaşık 15°), yoksa yankı duvardan döner.

## Gizli bilgiler (`gizli.h`)

1. `atik_sensor/gizli.example.h` dosyasını aynı klasörde `gizli.h` adıyla kopyala (repoda zaten sahte değerli bir kopya varsa üzerine yaz).
2. Değerleri doldur:

| Alan | Değer |
|---|---|
| `WIFI_ADI`, `WIFI_SIFRE` | Telefon hotspot'unun adı ve şifresi |
| `API_ADRESI` | `https://api-production-c832bc00.up.railway.app` (sonunda `/` yok) |
| `ESP32_ANAHTARI` | Railway → servis `api` → Variables → `ATIK_ESP32_ANAHTARI` (yerel API için `api_anahtari_esp32.txt`) |

- `gizli.h` `.gitignore`'da (`esp32/**/gizli.h`), commit'e girmez. Anahtarı şablona, başka bir dosyaya, mesaja ya da ekran görüntüsüne koyma.
- `gizli.h` yoksa derleme "gizli.h yok" hatasıyla durur.

## Telefon hotspot'u

- ESP32 sadece **2,4 GHz** Wi-Fi'a bağlanır.
  - iPhone: Ayarlar → Kişisel Erişim Noktası → **"Uyumluluğu En Üst Düzeye Çıkar"** açık.
  - Android: Hotspot ayarlarında bant **2,4 GHz**.
- Telefonun mobil verisi açık olmalı ve kotası olmalı.
- Ağ adında ve şifrede Türkçe karakter kullanmamak daha güvenli.

## Ayarlar (`ayarlar.h`)

| Ayar | Varsayılan | Ne yapar |
|---|---|---|
| `KUTU_ID` | `"kutu1"` | API'deki kutu kimliği |
| `KUTU_DERINLIGI_CM` | `21.0` | Sensörden boş kutunun dibine mesafe (kalibrasyon, aşağıda) |
| `MIN_MESAFE_CM` | `3.0` | Bundan yakın ölçümler %100 sayılır |
| `DEMO_MODU` | `0` | `0`: 30 sn'de bir gönderim. `1`: 5 sn'de bir (sunum) |
| `DEEP_SLEEP` | `0` | `1`: her ölçümden sonra kart uyur (pil tasarrufu). `0`: hep uyanık (demo, seri monitör) |
| `TRIG_PIN`, `ECHO_PIN` | `5`, `18` | Sensör pinleri |

**Ölçüm:** Her ölçümde 5 okuma alınır, yankı gelenlerin ortancası kullanılır. Doluluk = (derinlik − mesafe) / derinlik × 100; sonuç 0–100 arasına sıkıştırılır, 1 ondalığa yuvarlanır. Mesafe 3 cm'den azsa %100 sayılır. Beş okumanın hiçbirinde yankı yoksa ölçüm gönderilmez, seri monitöre "SENSÖR HATASI" yazılır.

**Deep sleep açıkken:** Kart her uyanışta Wi-Fi'a yeniden bağlanır (birkaç saniye), ölçer, gönderir ve kalan süre kadar uyur. Seri monitör her uyanışta kısa süre açık kalır.

## Derleme ve yükleme

### Arduino IDE

1. Dosya → Tercihler → "Ek Kart Yöneticisi URL'leri": `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
2. Araçlar → Kart → Kart Yöneticisi → **esp32** (Espressif Systems) paketini kur.
3. `esp32/atik_sensor/atik_sensor.ino` dosyasını aç.
4. Araçlar → Kart → esp32 → **ESP32 Dev Module**. Port: kartın COM portu.
5. Yükle. Seri monitörü **115200** baud ile aç.

### arduino-cli

Proje klasöründe (bir kez):

```
arduino-cli config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32
```

Derleme, yükleme, seri monitör (`COM5` yerine kendi portun):

```
arduino-cli compile --fqbn esp32:esp32:esp32 esp32/atik_sensor
arduino-cli upload --fqbn esp32:esp32:esp32 -p COM5 esp32/atik_sensor
arduino-cli monitor -p COM5 -c baudrate=115200
```

Port listesi: `arduino-cli board list`.

### Port görünmüyorsa (sürücü)

Kartın USB çipine göre sürücü gerekir. Aygıt Yöneticisi → "Bağlantı noktaları (COM ve LPT)" altında kart görünmüyor ya da "Bilinmeyen aygıt" diyorsa:
- **CP210x** (Silicon Labs): "CP210x USB to UART Bridge VCP Drivers"
- **CH340/CH341** (WCH): "CH341SER"

Kablonun **veri kablosu** olduğundan emin ol; bazı USB kabloları sadece şarj eder.

### "Connecting......" da takılırsa

Yükleme sırasında `Connecting........_____` yazıp duruyorsa: kartın **BOOT** tuşunu basılı tut, "Connecting" yazısı gelince bırakma, yükleme yüzdesi başlayınca bırak. Yükleme bitince **EN** (RST) tuşuna bir kez bas.

## Seri monitör

Örnek çıktı:

```
=== P13 Atık Sensörü ===
Kutu: kutu1 | Derinlik: 21 cm | Aralık: 30 sn (normal) | Deep sleep: kapalı
API: https://api-production-c832bc00.up.railway.app/olcum
[Wi-Fi] "Hotspot" ağına bağlanılıyor...
[Wi-Fi] Bağlandı: Hotspot, IP 172.20.10.3, sinyal -52 dBm
[Ölçüm #1] Mesafe: 12.4 cm (5/5 okuma geçerli) -> Doluluk: %41.0
[Gönderim] Başarılı: HTTP 201 (kaydedildi), 1840 ms
```

| Mesaj | Anlamı / yapılacak |
|---|---|
| `HTTP 201` | Ölçüm kaydedildi. `GET /kutular`'da `kutu1` güncellenir. |
| `HTTP 401` | ESP32 anahtarı yanlış: `gizli.h`'deki `ESP32_ANAHTARI`'yı kontrol et |
| `HTTP 404` | `KUTU_ID` API'de yok |
| `HTTP 409` | Kutu panelden pasif yapılmış; yönetici geri açmalı |
| `bağlantı hatası (-1 ...)` | İnternet yok, adres yanlış ya da sertifika doğrulanamadı |
| `SENSÖR HATASI` | Hiç yankı yok: kablolar, VIN 5V, TRIG/ECHO pinleri, voltaj bölücü |
| `[Wi-Fi] ... bağlanılamadı` | Ağ adı/şifre, 2,4 GHz, anten takılı mı |

## Karşılaşılan sorunlar

Kartla ilk testte (2026-12-23) çıkan sorunlar ve çözümleri:

**Yükleme "Unable to verify flash chip connection" ile koptu.** Varsayılan yükleme hızında (921600) bağlantı kopuyordu, 115200 ile yüklendi (`COM5` yerine kendi portun):

```
arduino-cli compile --fqbn esp32:esp32:esp32 esp32/atik_sensor
arduino-cli upload --fqbn esp32:esp32:esp32:UploadSpeed=115200 -p COM5 esp32/atik_sensor
```

Arduino IDE'de: Araçlar → Upload Speed → 115200.

**MAC adresi `00:00:00:00:00:00` göründü.** Yükleme hızı düşürüldükten sonra düzeldi (115200 ile ilk yüklemede hâlâ sıfır görünüyordu). Wi-Fi sorunsuz bağlandı.

**Wi-Fi bağlanmadı (iPhone hotspot).** iPhone'da şifresiz hotspot açılamıyor, WPA ayarı da ESP32 ile sorun çıkarabiliyor. Çözüm: Android telefondan **2,4 GHz, şifresiz** hotspot açıldı, `gizli.h`'de `WIFI_SIFRE` boş (`""`) bırakıldı. Ağ adında Türkçe karakter olmamalı.

**"SENSÖR HATASI" (yankı yok).** Sensör yerde duruyordu (önü kapalı ya da boşluğa bakıyor). 20–30 cm uzaktaki düz bir yüzeye doğru tutulunca düzeldi. Kutuya takılıyken sorun olmaz, sensör dibe bakar.

## Boş kutuda kalibrasyon

1. Sensörü kutuya son yerine tak, kutuyu **boşalt**.
2. Seri monitörde birkaç ölçümün `Mesafe` değerine bak (ör. `21.0 cm`).
3. `ayarlar.h`'de `KUTU_DERINLIGI_CM`'yi bu değere ayarla, yeniden yükle. Boş kutu %0'a yakın görünmeli.
4. Kutuya bilinen yükseklikte bir şey koyup (ör. yarısına kadar) doluluğun mantıklı çıktığına bak.

Ölçümler sürekli birkaç cm oynuyorsa sensörün duvara değil dibe baktığını kontrol et.

## Güç (pil)

Pil türü henüz belli değil; belli olunca bu bölüm güncellenecek.

- HC-SR04 **5V** ister; pil 5V vermiyorsa (ör. tek 18650 = 3,7V) yükseltici (boost) dönüştürücü gerekir. 5V, VIN pinine ve sensörün VCC'sine gider.
- ESP32 Wi-Fi ile gönderim anında kısa süreli yüksek akım çeker (birkaç yüz mA). Zayıf kaynakla kart gönderim sırasında yeniden başlayabilir.
- Pilde uzun çalışma için `DEEP_SLEEP 1` kullan. Powerbank kullanılırsa: bazı powerbank'ler çekilen akım çok düşünce (deep sleep) kendiliğinden kapanır.
- USB'den ve pilden **aynı anda** besleme yapmadan önce kartın şemasına bak.
