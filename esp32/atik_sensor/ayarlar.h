// Kutu sensörü ayarları. Gizli bilgiler (Wi-Fi, API adresi, anahtar) burada değil, gizli.h'de.

#pragma once

// ---- Pinler (ESP32-WROOM-32U) ----
#define TRIG_PIN 5    // HC-SR04 TRIG
#define ECHO_PIN 18   // HC-SR04 ECHO (voltaj bölücü üzerinden: ECHO -> 1kΩ -> GPIO18 -> 2kΩ -> GND)

// ---- Kutu ----
#define KUTU_ID "kutu1"             // API'deki kutu kimliği (gerçek kutu)
#define KUTU_DERINLIGI_CM 30.0f     // Sensörden boş kutunun dibine mesafe (boş kutuda kalibre et, KURULUM.md)
#define MIN_MESAFE_CM 3.0f          // Bundan yakın ölçümler %100 sayılır (HC-SR04 çok yakını ölçemez)

// ---- Ölçüm ----
#define OKUMA_SAYISI 5              // Her ölçümde alınan okuma; ortancası kullanılır
#define OKUMA_ARASI_MS 60           // Okumalar arası bekleme (önceki yankı sönsün)
#define YANKI_ZAMAN_ASIMI_US 30000  // Yankı bekleme süresi (~5 m). Gelmezse okuma geçersiz.

// ---- Gönderim aralığı ----
// DEMO_MODU 1: 5 sn'de bir (sunum). 0: 30 sn'de bir (normal kullanım).
#define DEMO_MODU 0
#define NORMAL_ARALIK_SN 30
#define DEMO_ARALIK_SN 5

// ---- Deep sleep ----
// 1: her ölçümden sonra kart aralık süresince uyur (pil tasarrufu; her uyanışta Wi-Fi'a yeniden bağlanır).
// 0: kart hep uyanık kalır (demo ve seri monitörden izleme için).
#define DEEP_SLEEP 0

// ---- Bağlantı ----
#define WIFI_BAGLANMA_SURESI_MS 15000   // Tek bir bağlanma denemesinde en çok bu kadar beklenir
#define WIFI_TEKRAR_DENEME_MS 10000     // Bağlantı yoksa denemeler arası en az bu kadar beklenir
#define HTTP_ZAMAN_ASIMI_MS 10000       // HTTPS isteği için en uzun bekleme

#define SERI_HIZ 115200
