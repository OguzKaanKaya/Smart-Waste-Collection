# P13 – Akıllı Kampüs Atık Toplama

İstanbul Okan Üniversitesi kampüsü için akıllı atık toplama sistemi. Çöp kutularının doluluğu gerçek zamanlı izlenir, eşiği geçen kutular için toplayıcılar uyarılır, toplama aracının rotası kampüs yollarında optimize edilir ve operasyon bir web/mobil panelden yönetilir. Toplanan veri atık oluşum örüntülerinin analizi ve dönem raporu (rota verimliliği, taşma oranı, sistem çalışma süresi) için kullanılır.

Bu repo sistemin **API**'sidir (Python, FastAPI, SQLite).

## Parçalar nasıl bağlanıyor

```
Çöp kutusu                 Telefon              Bulut (Railway)                 Panel
ESP32 + ultrasonik  ──►  Wi-Fi hotspot  ──►  API + veritabanı  ◄──────►  Web / mobil uygulama
sensör (HC-SR04)          (4G/5G)            durum, uyarı, rota,          (yönetici, toplayıcı)
                                              analiz, rapor
```

1. **Kutu:** ESP32, ultrasonik sensörle doluluğu ölçer, yüzdeye çevirir.
2. **Bağlantı:** ESP32 telefonun Wi-Fi hotspot'una bağlanır; telefon 4G/5G ile internete çıkar.
3. **Bulut:** ESP32 ölçümü HTTPS ile API'ye gönderir (`POST /olcum`). API ölçümü kaydeder, kutunun durumunu hesaplar (eşik varsayılan %70), uyarıları, rotayı, analizleri ve raporu üretir.
4. **Panel:** Web ve mobil uygulama API'den veriyi okur (harita, uyarılar, rota, analiz, rapor). Toplayıcılar "toplandı" bildirir, yöneticiler kutuları, kullanıcıları, ayarları ve simülasyonu yönetir.

Prototipte **bir gerçek kutu** (`kutu1`) var. Rota ve analiz için diğer kutular (`kutu2`–`kutu10`) **sanal**dır; verileri simülatörle üretilir ve her yerde `gercek: 0` diye işaretlidir.

## Adresler

- **API:** https://api-production-c832bc00.up.railway.app
- **Deneme sayfası (bütün uç noktalar, "Try it out"):** https://api-production-c832bc00.up.railway.app/docs

## Dokümanlar

| Dosya | Kimin için | İçerik |
|---|---|---|
| [docs/WEB_MOBIL.md](docs/WEB_MOBIL.md) | Web ve mobil paneli yapanlar | Panel ekranları, bütün uç noktaların özet tablosu, giriş ve roller, değer yazımları, ayrıntılı referans |
| [docs/YONETIM.md](docs/YONETIM.md) | API'yi çalıştıran ve yöneten kişiler | Yerel kurulum, ağdan erişim ve güvenlik duvarı, ESP32 anahtarı, Railway, yayınlama, yedekler, simülatör komutları, sunum hazırlığı |

## Kısaca

- Okuma (`GET`) giriş gerektirmez. Yazma işlemleri kullanıcı girişi ister (`POST /giris` → `Authorization: Bearer TOKEN`).
- İki rol var: **yönetici** (her şey) ve **toplayıcı** (okuma ve "toplandı"). Hesapları yönetici açar.
- ESP32 ölçümleri kendi anahtarıyla gönderir (`X-API-Key`).

## Klasör yapısı

| Dosya | Ne yapar |
|---|---|
| `main.py` | Uç noktalar |
| `ayarlar.py` | Sabitler (eşiğin başlangıç değeri, saat dilimi, yetki ayarları vb.) |
| `db.py` | Veritabanı tabloları ve sorgular |
| `durum.py` | Kutu durumu (eşiğe göre) |
| `kimlik.py`, `kullanici.py` | Kullanıcı girişi ve roller; hesap komutları |
| `anahtar.py` | ESP32 anahtarı |
| `konum.py`, `yol_agi.py`, `rota.py` | Kampüs sınırı, yol ağı, rota optimizasyonu (OR-Tools) |
| `analiz.py`, `rapor.py`, `toplama.py` | Analizler, dönem raporu, "toplandı" eşleştirmesi |
| `simulator.py`, `sim_sunucu.py` | Sanal kutu simülatörü (komut satırı ve API içi) |
| `calisma.py`, `yedek.py`, `zaman.py` | Çalışma süresi kaydı, günlük yedek, İstanbul saati |
| `kampus_siniri.geojson`, `kampus_yollari.geojson` | Kampüs sınırı ve yollar |
