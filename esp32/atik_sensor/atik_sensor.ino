// P13 Akıllı Kampüs Atık Toplama: kutu sensörü (ESP32 + HC-SR04)
//
// Her ölçümde HC-SR04'ten OKUMA_SAYISI okuma alır, yankı gelenlerin ortancasını mesafe sayar,
// doluluğa çevirir ve API'ye HTTPS ile gönderir:
//   POST {API_ADRESI}/olcum   X-API-Key: ESP32_ANAHTARI   {"kutu_id":"kutu1","doluluk":45.5}
// Zamanı sunucu yazar, ESP32 zaman göndermez. Kurulum: ../KURULUM.md

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <esp_sleep.h>

#include "ayarlar.h"
#include "sertifika.h"

#if __has_include("gizli.h")
#include "gizli.h"
#else
#error "gizli.h yok: gizli.example.h dosyasını aynı klasörde gizli.h adıyla kopyalayıp doldur (KURULUM.md)."
#endif

#if DEMO_MODU
const uint32_t GONDERIM_ARALIGI_MS = DEMO_ARALIK_SN * 1000UL;
#else
const uint32_t GONDERIM_ARALIGI_MS = NORMAL_ARALIK_SN * 1000UL;
#endif

// Deep sleep'te uyanışlar arasında korunur (kaçıncı ölçüm olduğunu loglamak için).
RTC_DATA_ATTR uint32_t olcumNo = 0;

// ---------------------------------------------------------------- Wi-Fi

uint32_t sonWifiDenemesi = 0;
bool wifiDenemedeMi = false;
bool wifiBagliydi = false;

// Bekletmeden Wi-Fi durumunu yönetir: bağlı değilse arada bir yeni bağlanma denemesi başlatır.
// Program bağlantıyı beklerken durmaz; ölçümler sürer, sadece gönderim atlanır.
bool wifiKontrol() {
  uint32_t simdi = millis();
  if (WiFi.status() == WL_CONNECTED) {
    if (!wifiBagliydi) {
      Serial.printf("[Wi-Fi] Bağlandı: %s, IP %s, sinyal %d dBm\n",
                    WIFI_ADI, WiFi.localIP().toString().c_str(), WiFi.RSSI());
      wifiBagliydi = true;
    }
    wifiDenemedeMi = false;
    return true;
  }
  if (wifiBagliydi) {
    Serial.println("[Wi-Fi] Bağlantı koptu, yeniden denenecek.");
    wifiBagliydi = false;
  }
  if (wifiDenemedeMi && simdi - sonWifiDenemesi < WIFI_BAGLANMA_SURESI_MS) {
    return false;  // deneme sürüyor
  }
  if (wifiDenemedeMi) {
    Serial.printf("[Wi-Fi] %lu sn içinde bağlanılamadı (ağ adı/şifre doğru mu, hotspot 2,4 GHz mi?).\n",
                  (unsigned long)(WIFI_BAGLANMA_SURESI_MS / 1000));
    wifiDenemedeMi = false;
  }
  if (sonWifiDenemesi == 0 || simdi - sonWifiDenemesi >= WIFI_TEKRAR_DENEME_MS) {
    Serial.printf("[Wi-Fi] \"%s\" ağına bağlanılıyor...\n", WIFI_ADI);
    WiFi.disconnect();
    WiFi.begin(WIFI_ADI, WIFI_SIFRE);
    sonWifiDenemesi = simdi == 0 ? 1 : simdi;
    wifiDenemedeMi = true;
  }
  return false;
}

// En çok sureMs boyunca bağlantıyı bekler (deep sleep modunda ve açılışta).
bool wifiBekle(uint32_t sureMs) {
  uint32_t bas = millis();
  while (millis() - bas < sureMs) {
    if (wifiKontrol()) return true;
    delay(200);
  }
  return wifiKontrol();
}

// ---------------------------------------------------------------- Sensör

// Tek okuma: cm cinsinden mesafe, yankı gelmezse -1.
float tekOkuma() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  unsigned long sure = pulseIn(ECHO_PIN, HIGH, YANKI_ZAMAN_ASIMI_US);
  if (sure == 0) return -1;
  return sure * 0.0343f / 2.0f;  // ses hızı ~343 m/s, gidiş-dönüş
}

// OKUMA_SAYISI okuma alır, geçerli olanların ortancasını döner. Hiç yankı yoksa -1.
float mesafeOlc(int &gecerliSayi) {
  float okumalar[OKUMA_SAYISI];
  gecerliSayi = 0;
  for (int i = 0; i < OKUMA_SAYISI; i++) {
    float m = tekOkuma();
    if (m > 0) okumalar[gecerliSayi++] = m;
    delay(OKUMA_ARASI_MS);
  }
  if (gecerliSayi == 0) return -1;
  // Küçük dizi: eklemeli sıralama
  for (int i = 1; i < gecerliSayi; i++) {
    float x = okumalar[i];
    int j = i - 1;
    while (j >= 0 && okumalar[j] > x) {
      okumalar[j + 1] = okumalar[j];
      j--;
    }
    okumalar[j + 1] = x;
  }
  int orta = gecerliSayi / 2;
  return (gecerliSayi % 2) ? okumalar[orta] : (okumalar[orta - 1] + okumalar[orta]) / 2.0f;
}

// Doluluk (%) = (derinlik - mesafe) / derinlik * 100, 0-100 arası, 1 ondalık.
float dolulukHesapla(float mesafe) {
  float d;
  if (mesafe < MIN_MESAFE_CM) {
    d = 100.0f;
  } else {
    d = (KUTU_DERINLIGI_CM - mesafe) / KUTU_DERINLIGI_CM * 100.0f;
  }
  d = constrain(d, 0.0f, 100.0f);
  return roundf(d * 10.0f) / 10.0f;
}

// ---------------------------------------------------------------- Gönderim

const char *kodAciklamasi(int kod) {
  switch (kod) {
    case 201: return "kaydedildi";
    case 401: return "ESP32 anahtarı yanlış ya da eksik (gizli.h)";
    case 403: return "yetki yok";
    case 404: return "kutu bulunamadı (KUTU_ID doğru mu?)";
    case 409: return "kutu pasif (panelden geri açılmalı)";
    case 422: return "API değeri kabul etmedi";
    case 429: return "çok fazla istek";
    default: return kod >= 500 ? "sunucu hatası" : "beklenmeyen cevap";
  }
}

// Ölçümü gönderir, HTTP kodunu döner (bağlantı hatasında negatif).
int olcumGonder(float doluluk) {
  WiFiClientSecure istemci;
  istemci.setCACert(KOK_SERTIFIKALAR);  // sertifika doğrulanır; setInsecure kullanılmıyor

  HTTPClient http;
  http.setConnectTimeout(HTTP_ZAMAN_ASIMI_MS);
  http.setTimeout(HTTP_ZAMAN_ASIMI_MS);

  String adres = String(API_ADRESI) + "/olcum";
  if (!http.begin(istemci, adres)) {
    Serial.printf("[Gönderim] Adres açılamadı: %s\n", adres.c_str());
    return -1;
  }
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-API-Key", ESP32_ANAHTARI);

  char govde[96];
  snprintf(govde, sizeof(govde), "{\"kutu_id\":\"%s\",\"doluluk\":%.1f}", KUTU_ID, doluluk);

  uint32_t bas = millis();
  int kod = http.POST((uint8_t *)govde, strlen(govde));
  uint32_t sure = millis() - bas;

  if (kod == 201) {
    Serial.printf("[Gönderim] Başarılı: HTTP 201 (%s), %lu ms\n", kodAciklamasi(kod), (unsigned long)sure);
  } else if (kod > 0) {
    String cevap = http.getString();
    if (cevap.length() > 200) cevap = cevap.substring(0, 200) + "...";
    Serial.printf("[Gönderim] BAŞARISIZ: HTTP %d (%s), %lu ms. Cevap: %s\n",
                  kod, kodAciklamasi(kod), (unsigned long)sure, cevap.c_str());
  } else {
    Serial.printf("[Gönderim] BAŞARISIZ: bağlantı hatası (%d: %s). Sertifika, internet ya da adres sorunu olabilir.\n",
                  kod, http.errorToString(kod).c_str());
  }
  http.end();
  return kod;
}

// ---------------------------------------------------------------- Ölçüm döngüsü

void olcumYap() {
  olcumNo++;
  int gecerli = 0;
  float mesafe = mesafeOlc(gecerli);
  if (mesafe < 0) {
    Serial.printf("[Ölçüm #%lu] SENSÖR HATASI: %d okumanın hiçbirinde yankı yok (kablolar, TRIG/ECHO pinleri, 5V besleme?). Gönderilmedi.\n",
                  (unsigned long)olcumNo, OKUMA_SAYISI);
    return;
  }
  float doluluk = dolulukHesapla(mesafe);
  Serial.printf("[Ölçüm #%lu] Mesafe: %.1f cm (%d/%d okuma geçerli) -> Doluluk: %%%.1f\n",
                (unsigned long)olcumNo, mesafe, gecerli, OKUMA_SAYISI, doluluk);

  if (!wifiKontrol()) {
    Serial.println("[Gönderim] Wi-Fi bağlı değil, bu ölçüm gönderilmedi.");
    return;
  }
  olcumGonder(doluluk);
}

void uykuyaGec(uint32_t gecenMs) {
  uint32_t kalan = GONDERIM_ARALIGI_MS > gecenMs ? GONDERIM_ARALIGI_MS - gecenMs : 1000;
  Serial.printf("[Uyku] %lu ms deep sleep.\n\n", (unsigned long)kalan);
  Serial.flush();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  esp_sleep_enable_timer_wakeup((uint64_t)kalan * 1000ULL);
  esp_deep_sleep_start();
}

void setup() {
  Serial.begin(SERI_HIZ);
  delay(DEEP_SLEEP ? 50 : 500);

  pinMode(TRIG_PIN, OUTPUT);
  digitalWrite(TRIG_PIN, LOW);
  pinMode(ECHO_PIN, INPUT);

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);  // yeniden bağlanmayı wifiKontrol() yönetir

  if (olcumNo == 0) {
    Serial.println();
    Serial.println("=== P13 Atık Sensörü ===");
    Serial.printf("Kutu: %s | Derinlik: %.0f cm | Aralık: %lu sn (%s) | Deep sleep: %s\n",
                  KUTU_ID, KUTU_DERINLIGI_CM, (unsigned long)(GONDERIM_ARALIGI_MS / 1000),
                  DEMO_MODU ? "demo" : "normal", DEEP_SLEEP ? "açık" : "kapalı");
    Serial.printf("API: %s/olcum\n", API_ADRESI);
    if (strncmp(API_ADRESI, "https://", 8) != 0) {
      Serial.println("UYARI: API_ADRESI https:// ile başlamıyor.");
    }
  }

#if DEEP_SLEEP
  // Uyan, bağlan, ölç, gönder, uyu. loop() hiç çalışmaz.
  wifiBekle(WIFI_BAGLANMA_SURESI_MS);
  olcumYap();
  uykuyaGec(millis());  // uyanıştan beri geçen süre aralıktan düşülür
#else
  wifiBekle(WIFI_BAGLANMA_SURESI_MS);  // ilk ölçüm bağlantıyla gitsin diye kısa bekleme (en çok 15 sn)
#endif
}

uint32_t sonOlcum = 0;
bool ilkOlcum = true;

void loop() {
  wifiKontrol();
  uint32_t simdi = millis();
  if (ilkOlcum || simdi - sonOlcum >= GONDERIM_ARALIGI_MS) {
    // Sabit aralık: gönderimin süresi sonraki ölçümü kaydırmaz. Çok gecikildiyse (ör. uzun bağlantı) sıfırdan say.
    if (ilkOlcum || simdi - sonOlcum >= 2 * GONDERIM_ARALIGI_MS) {
      sonOlcum = simdi;
    } else {
      sonOlcum += GONDERIM_ARALIGI_MS;
    }
    ilkOlcum = false;
    olcumYap();
  }
  delay(20);
}
