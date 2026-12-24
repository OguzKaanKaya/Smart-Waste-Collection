# P13 – Akıllı Kampüs Atık Toplama: Proje Özeti ve API Planı

Bu dosya, Claude Code için proje bağlamıdır. Önceki sohbetin özeti; API'yi bu klasörde, buradaki plana göre adım adım yapıyoruz.

## 1. Bağlam
- Ben Oğuz, İstanbul Okan Üniversitesi Bilgisayar Mühendisliği öğrencisiyim.
- Proje: **P13 – Smart Campus Waste Collection (Akıllı Kampüs Atık Toplama)**, Mühendislik Tasarımı dersi, 10 haftalık.
- Ekip (9 kişi): 3 bilgisayar, 2 yazılım, 2 mekatronik, 1 otomotiv, 1 endüstri mühendisi. Çevre ve elektrik-elektronik mühendisi yok.
- Şu an prototip (donanım) arkadaşlarda hazırlanıyor. Ben ve ekip **API'yi** yapıyoruz, sonra prototiple bağlayacağız.

## 2. Afişte istenenler (Türkçe)

**Amaç:** Çöp kutularının doluluk seviyesini gerçek zamanlı izleyen, toplama rotalarını optimize eden ve geri dönüşümü destekleyen bir akıllı atık toplama sistemi tasarlamak ve uygulamak.

**Sistem akışı:** Doluluğu algılar (ultrasonik sensör) → veri gönderir (IoT ağı: LoRa/4G/5G) → analiz eder ve rota optimize eder (bulut/yapay zekâ) → gösterge paneli sunar (web/mobil) → toplama araçlarını yönlendirir.

**Beklenen çıktılar:**
1. Akıllı atık toplama sisteminin çalışan prototipi
2. Çöp kutusu doluluk seviyesinin gerçek zamanlı izlenmesi
3. Rota optimizasyonu ve toplama planlaması
4. Operasyon ve raporlama için web/mobil gösterge paneli
5. Atık oluşum örüntülerinin analizi
6. Çevresel ve ekonomik etki değerlendirmesi
7. Kullanım kılavuzu ve teknik dokümantasyon
8. Final proje raporu ve sunumu

**Temel faydalar:** Optimize rotalar, düşük maliyet, temiz kampüs, geri dönüşüm desteği, gerçek zamanlı izleme ve uyarılar, veriye dayalı planlama ve raporlama, ölçeklenebilirlik, disiplinler arası çalışma.

**Örnek performans göstergeleri:**
- Toplama rotası verimliliği ≥ %30
- İşletme maliyetinde azalma ≥ %25
- Taşan kutu oranı ≤ %5
- Geri dönüşüm oranında artış ≥ %20
- Kullanıcı memnuniyeti ≥ %85
- Sistem çalışma süresi ≥ %99
- Geri ödeme süresi 2–4 yıl

**İlgili BM hedefleri:** 11, 12, 13, 15.

**Takvim (10 hafta):** 1) Problem tanımı ve araştırma, 2) Gereksinim analizi ve konsept tasarım, 3) Detaylı tasarım ve prototipleme, 4) Test ve doğrulama, 5) Performans analizi ve iyileştirme, 6) Final raporu ve sunum.

**Afişteki disiplinler:** Elektrik-Elektronik, Makine, Bilgisayar, Çevre, Endüstri. Bilgisayar mühendisliği payı: IoT ve bulut entegrasyonu, veri analitiği, web/mobil uygulama, rota optimizasyonu, UI/UX.

## 3. Verilen kararlar
- Prototipte **1 gerçek kutu**, tür: **genel atık** (afişte 4 tür var ama prototip tek).
- Rota ve analiz için diğer kutular **sahte (sanal) veriyle simüle edilecek**. Veritabanında her kutu `gercek` / `sanal` diye işaretlenecek. Raporda sahte kutuların simülasyon olduğu belirtilecek.
- **Uyarı eşiği: %70 (varsayılan).** Doluluk eşik ve üstü olunca kutu "toplanmalı" durumuna geçer ve toplayıcılar uyarılır. **9c'den itibaren** eşik, tur saatleri ve toplama eşleşme penceresi veritabanındaki `ayar` tablosunda (`GET`/`PUT /ayarlar`, sadece yönetici); `ayarlar.py`'deki `BASLANGIC_*` değerleri sadece ilk kurulumda yazılır. Ayar geçmişi tutulmaz, rapor güncel ayarlarla hesaplanır ve bunu yazar.
- Teknoloji: **Python, FastAPI, SQLite**. Rota için OR-Tools.
- ~~Rota mesafesi ilk sürümde kuş uçuşu (Haversine).~~ **Değişti (Aşama 7):** Rota "Google Maps mantığında", gerçek kampüs yollarında ve **süreye göre** optimize edilir. Mesafe de verilir, rota her istekte yeniden hesaplanır, yol çizgisi (koordinat listesi) döner. Yol ağı kurulamazsa ya da bir kutuya yol bulunamazsa kuş uçuşuna dönülür ve cevapta belirtilir.
- **Yol ağı:** OSMnx kullanılmıyor (OSM'de kampüs içi yollar eksikti). Oğuz'un geojson.io'da düzenlediği `kampus_yollari.geojson` kullanılır. 32 yol, ~3,5 km, hepsi `highway=service`, hepsi çift yönlü, her yolda `yol_no` ve `ad` ("Yol 7"). Raporlarda ve uyarılarda yollar **bu numarayla** anılır. Ağ her açılışta dosyadan kurulur; dosya değişince yeniden okunur. Yollar sınırda kesilmez, dosyadaki hâli kullanılır. Araç **bütün yollara ulaşabilmeli**; depodan (kapıdan) ulaşılamayan yol varsa uyarı verilir (7b).
- **Kampüs sınırı:** `kampus_siniri.geojson` (OSM way 246596928, 29 köşe, ~13,2 ha). **Sadece kutuların konum kontrolü** için kullanılır.
- **Depo yerine kapılar:** Araç bir kapıdan girer, kutuları toplar, **aynı kapıdan** çıkar. İki kapı: Kapı A (40.951631, 29.393178; Yol 1–2 birleşimi) ve Kapı B (40.950478, 29.392188; Yol 12'nin dış ucu). Rota her seferinde ikisini de dener, kısa olanı seçer. Kapılar sınır kontrolünden muaf ama yol ağının üzerinde olmalı.
- Araç hızı 20 km/sa (dosyada hız bilgisi yok; bu yüzden şimdilik en kısa süre = en kısa mesafe). Kütüphaneler: `shapely` (konum), `networkx` (yol ağı), OR-Tools (7c).
- Rota verimliliği: ana karşılaştırma "tüm kutular optimize" (A, **"veri yok" dahil**) vs "sadece toplanmalı optimize" (B); numara sırasıyla rota üçüncü bilgi.
- **Boş turlar** (toplanmalı kutu yok) verimlilik ortalamasına **girmez**. Ortalama sadece tura çıkılan turlardan hesaplanır, boş tur sayısı ayrıca yazılır. `/rota` da boşken verimliliği `null` döner.
- Rapordaki turlar planlı tur saatlerinden yeniden kurulur. Kutu durumu için tur anına kadar (dahil) son ölçüm alınır. O ölçüm tam tur anında yazılmış bir toplama düşüşüyse ondan önceki ölçüm alınır.
  - Oğuz önce "kesin önceki ölçüm" demişti. Geçmiş veride bu kural 5/28 turu yanlış kuruyordu, bu kural 28/28 doğru kuruyor. Oğuz bu kuralı seçti.
- Taşma oranı: ana rakam kutu-gün oranı, ikinci rakam taşmada geçen süre oranı.
- Çalışma süresi: API "çalışıyorum" kaydı (dakikada bir) ve gerçek kutunun veri sürekliliği.
- **Güvenlik:** GET'ler açık. Yazma işlemleri kullanıcı girişi ister (9c-2: yönetici/toplayıcı, token). `POST /olcum` ESP32 anahtarıyla (`X-API-Key`) ya da yönetici girişiyle. (Aşama 9'daki uygulama anahtarı 9c-2'de kaldırıldı.) Anahtar ve token'lar git'e girmez; web/mobilde token güvenli depoda, `.env`'de sadece API adresi. CORS geliştirme boyunca herkese açık (`"*"`).
- **Aşama 9c kararları (Oğuz, 2026-12-20):** mevcut GET'ler açık, sadece yeni yönetici uç noktaları giriş ister. Roller: yönetici, toplayıcı. Token 7 gün. Uygulama anahtarı 2. adımda kalkar (**yayından önce Oğuz'a haber ver**, ekibe söyleyecek); ESP32 anahtarı kalır. İlk yönetici: Oğuz kendi terminalinde komutla oluşturacak (şifre ekrana yalnız onda düşsün). Kutu türleri sabit: `genel`, `geri_donusum`, `organik`, `cam_metal`. Silme = pasif yapma. "Toplandı" + sensör düşüşü eşleşme penceresi DB ayarında (15 dk). Öneriler kabul: giriş deneme sınırı, pasif kutuyu geri açma, panelden elle tur, hızlı simülasyonun 2 saatte durması. Plan ve uç nokta taslağı README'de.
- **Prototip bağlantısı:** ESP32 Wi-Fi ile telefona (hotspot), telefon 4G/5G ile buluta bağlanır. Analiz ve rota bulutta. Yapay zekâ ve güneş enerjisi kapsam dışı.

## 4. Açık kararlar (ekiple konuşulacak)
- ESP32 veriyi API'ye nasıl gönderecek: doğrudan HTTP POST mu, MQTT mi? (HTTP daha basit, MQTT afişteki IoT ağına daha uygun.)
- "Taşma" tanımı: öneri doluluk %100. Ekip karar verecek.

## 5. Teknik mimari
ESP32 + ultrasonik sensör (HC-SR04) → Wi-Fi → (MQTT broker veya doğrudan HTTP) → Python backend → SQLite → REST API → web/mobil panel.

Veritabanı:
- `kutu`: kutu_id, ad, tür, enlem, boylam, gercek (1/0)
- `olcum`: id, kutu_id, doluluk (0–100), zaman (sunucu kayıt anında yazar)
- `kapi`: kapi_id, ad, enlem, boylam (araç giriş/çıkış noktaları, depo yerine)
- `calisma`: id, baslangic, son (API'nin açık olduğu aralıklar; sistem çalışma süresi için)

## 6. API yol haritası (afişe göre)
1. **Hazırlık:** proje klasörü, sanal ortam, FastAPI + uvicorn. Dosyalar: `db.py`, `main.py`, `simulator.py`, `rota.py`. Eşik sabiti (%70).
2. **Veritabanı:** `kutu` ve `olcum` tabloları, `kutu1` (gerçek) kaydı, depo konumu ayarı.
3. **Ölçüm alma (`POST /olcum`):** doluluk 0–100 kontrolü, kutu var mı kontrolü, zaman sunucuda yazılır.
4. **Gerçek zamanlı izleme:** `GET /kutular` (son ölçüm, konum, durum: toplanmalı/normal), `GET /uyarilar` (%70 üstü kutular).
5. **Sahte kutular ve simülatör:** 8–10 sanal kutu, simülatör doluluğu yavaş yavaş artırır, %100'e yaklaşınca toplandı sayıp düşürür, kutular farklı hızda dolar.
6. **Geçmiş ve analiz:** `GET /kutular/{id}/gecmis`, saatlik ve günlük ortalama doluluk uç noktaları.
7. **Rota (`GET /rota`):** üç alt adım.
   - **7a – Konum yönetimi:** `kampus_siniri.geojson`, `POST /kutular`, `PUT /kutular/{id}`, `GET /kapilar`, `PUT /kapilar/{id}`, `GET /kampus-siniri`. Kutu sınır dışında veya yola 30 m'den uzaksa 422.
   - **7b – Yol ağı:** `kampus_yollari.geojson`'dan ağ (networkx), uçlar 3 m içinde bağlanır, süre/mesafe matrisi, yol çizgisi, kuş uçuşu yedeği, ulaşılamayan yol uyarısı.
   - **7c – Rota:** kapı + toplanmalı kutular, en yakın komşu + OR-Tools (süreye göre), iki kapıdan kısa olanı, verimlilik karşılaştırması (≥ %30 hedefi).
8. **Rapor (`GET /rapor`):** ölçüm sayısı, toplanan kutu sayısı, rota mesafeleri, taşma oranı, sistem çalışma süresi, çevresel ve ekonomik etki (`cevre_ve_maliyet`).
9. **Web/mobil hazırlığı:** CORS, ağdaki arkadaşlara erişim, `/docs` sayfasını paylaşma.
   - **9b – Bulut:** API'yi buluta taşıma (herkes aynı canlı veriyi her yerden görsün). Önce araştırma ve öneri, kurulum Oğuz'un onayıyla.
10. **Prototiple bağlama:** HTTP veya MQTT (açık karar), o zamana kadar simülatör.
11. **Test ve dokümantasyon:** `/docs` ile test, sınır senaryoları (hatalı doluluk, olmayan kutu, tam %70, ölçüm gelmeyen kutu), README, mimari şema.

Sıra: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 9b (bulut) → 10 → 11

## 7. Şu anki durum
Ayrıntılar dokümanlarda ve commit mesajlarında: `README.md` (tanıtım, mimari), `docs/WEB_MOBIL.md` (ekranlar, uç nokta özeti ve referans, değer yazımları), `docs/YONETIM.md` (yerel kurulum, Railway, yedek, ESP32 anahtarı, simülatör, sunum listesi). Burada sadece özet ve koddan çıkarılamayan notlar var.

**Tamamlanan aşamalar (hepsi test edildi ve commitlendi):**
- **1–2:** FastAPI iskeleti, `ayarlar.py` (tüm sabitler tek yerde), SQLite tabloları (`db.py`).
- **3–4:** `POST /olcum` (zamanı sunucu yazar), `GET /kutular`, `GET /uyarilar`. Durum hesabı tek yerde: `durum.py`. Son ölçüm zamana göre, eşitlikte `id`'ye göre.
- **5:** `simulator.py`: 9 sanal kutu (`kutu2`–`kutu10`). `gecmis` modu 14 günlük veriyi DB'ye doğrudan yazar. `canli` modu `POST /olcum` ile gönderir (`--hiz` sadece gösterim için, sonra `gecmis` ile sıfırlanmalı; `t` + Enter ile elle tur).
- **6:** `analiz.py`: geçmiş, saatlik/günlük profil ve seri, dolum hızı sıralaması.
- **7:** `konum.py` (sınır, kutu/kapı konum kontrolü), `yol_agi.py` (networkx, süre/mesafe/çizgi matrisi, `GET /yol-agi`), `rota.py` (en yakın komşu + OR-Tools, iki kapı, verimlilik, `GET /rota`). OR-Tools gerçek veride Held-Karp ile aynı (kesin) sonucu buldu.
- **8:** `rapor.py` (`GET /rapor`), `calisma.py` (çalışma süresi kaydı). Çevre ve maliyet aşağıda.
- **9:** CORS (`CORS_IZINLI = ["*"]`), API anahtarları (`anahtar.py`, `ayarlar.API_ANAHTARLARI`): POST/PUT `X-API-Key` ister (401), GET açık. ESP32: `ATIK_ESP32_ANAHTARI` / `api_anahtari_esp32.txt`; uygulama: `ATIK_UYGULAMA_ANAHTARI` / `api_anahtari_uygulama.txt` (ortam değişkeni önce; git'te yok; eksik dosyayı API ilk açılışta oluşturur; eski `api_anahtari.txt` ESP32 dosyasına taşınır; her istekte yeniden okunur). Simülatör `--anahtar` verilmezse ESP32 anahtarını kullanır, 401'de durur. İki anahtar testleri (2026-12-20): ikisi de 201, yanlış 401, biri değişince diğeri çalışıyor, eski dosya taşınıyor, ortam değişkeni önceliği. README'ye Windows/Mac kurulum, ağdan erişim, telefon/Android emülatörü bölümü eklendi.
  - Testler (geçici kopyada, IP üzerinden): anahtarsız/yanlış/doğru, 4 yazma uç noktası, GET'ler açık, anahtar dosyası yokken 503, yeniden başlatmadan anahtar değişimi, ortam değişkeni önceliği, CORS preflight (`x-api-key` başlığı izinli) ve 401 cevabında CORS başlığı, `/docs`'ta Authorize, simülatör doğru/yanlış/eksik anahtar.
  - Oğuz telefondan test etti: güvenlik duvarı kuralından sonra `/docs` açılıyor. **Aşama 9 tamam.**

**Raporda kullanılacak sonuçlar (14 günlük simülasyon, 2026-12-07):**
- 28 tur (26 dolu, 2 boş). **Ortalama süre verimliliği %45,6** (hedef ≥%30 geçildi). Optimize 36,0 km, tüm kutular 71,4 km, numara sırası 164,8 km.
- Taşma kutu-gün **%8,73** (hedef ≤%5 tutmadı, çoğu kutu10'da). Taşma süresi oranı %0,47.
- Yol mesafesi kuş uçuşunun ortalama 1,68 katı (kutu4–kutu8: 150 m → 868 m; Yol 11 ile 19 arasında gerçekte geçiş yok, Oğuz onayladı).
- Raporda yazılacak sınırlamalar: kavşakta yavaşlama/geri dönüş yok, hız her yolda aynı, taşma dönemlerinde dolum hızı biraz düşük çıkar, sanal kutular simülasyondur.

**Notlar:**
- Kutu ve kapı koordinatları kesin (Oğuz onayladı). Dosyadaki bütün yollar araca uygun.
- Harita/Leaflet sayfası (`rota_goster.py`) Oğuz istemedi, geri alındı (yerelde `yedek-550cd61` dalı). Tekrar ekleme.
- Oğuz kendi API'sini 8000 portunda `uvicorn main:app --reload` ile çalıştırıyor. Testler geçici kopyada veya başka portta yapılmalı, gerçek `atik.db`'ye dokunulmamalı.
- Aşama 10 için: kısa aralıklı ölçümlerde sensör gürültüsü dolum hızını şişirebilir (9 sn arayla %45,5 → %46 = 200 puan/saat). ESP32 bağlanınca kontrol edilmeli. Mesafe (cm) → yüzde dönüşümünü ESP32 yapacak.
- Simülatör: `canli` kutuları API ile ekler (buluta karşı çalışır); `gecmis` DB'ye doğrudan yazar, bulutta `railway ssh` ile çalıştırılır.

**Aşama 10 (ESP32 kodu, 2026-12-23, kartla test edildi):**
- Kod `esp32/atik_sensor/` (`atik_sensor.ino`, `ayarlar.h` pinler/derinlik/aralık/`KUTU_ID`/`DEMO_MODU`/`DEEP_SLEEP`, `sertifika.h`). Kurulum ve bağlantı: `esp32/KURULUM.md`.
- **`gizli.h`** (Wi-Fi, API adresi, ESP32 anahtarı) git'te yok (`esp32/**/gizli.h`); şablon `gizli.example.h`. Gerçek anahtarı hiçbir dosyaya yazma, Oğuz kendisi doldurur. Repodaki yerel `gizli.h` sahte değerli (derleme için).
- Donanım: ESP-32U (WROOM-32U, harici anten), HC-SR04 VIN 5V, TRIG GPIO5, ECHO GPIO18 (1k/2k bölücü), derinlik 21 cm (boş kutuda ölçüldü). 5 okumanın ortancası, <3 cm = %100, hiç yankı yoksa gönderilmez. 30 sn (demo 5 sn), sabit aralık, Wi-Fi kopunca kilitlenmeden yeniden dener, deep sleep varsayılan kapalı.
- HTTPS `setCACert`, `setInsecure` yok. Railway zinciri 2026-12'de değişti: `YE2 → Root YE → ISRG Root X2 → ISRG Root X1`; bu yüzden `sertifika.h`'de dört Let's Encrypt kökü (X1, X2, YE, YR) var.
- Derleme: `arduino-cli` (winget `ArduinoSA.CLI`, `C:\Program Files\Arduino CLI`), çekirdek `esp32:esp32`, FQBN `esp32:esp32:esp32`. `arduino-cli compile --fqbn esp32:esp32:esp32 esp32/atik_sensor`, yükleme `upload -p COMx`. Yükleme Oğuz "kart takılı" deyince; canlı API'ye Claude test ölçümü göndermez, ilk gönderimi Oğuz yapar.
- API uyumu: veri sürekliliği 60 sn dilim (`OLCUM_ARALIGI_SN = 60`, Oğuz 60'ta kalsın dedi), 30 sn gönderimle uyumlu. Kartla denerken bakılacak: kapak açıkken tek bir yanlış %100 ölçümü raporda taşma/toplama sayılabilir (şimdilik önlem yok).

**Çevresel ve ekonomik etki (2026-12-24, commitlendi, HENÜZ YAYINDA DEĞİL; push ve deploy Oğuz'un onayıyla):**
- `/rapor` → `cevre_ve_maliyet`: `mevcut` (KUBA + tüm kutular), `akilli_rota` (KUBA + sadece toplanmalı), `onerilen` (KEYU elektrikli + sadece toplanmalı). Km'ler `turlar.toplam`'dan, yeni rota hesabı yok. Sabitler ve kaynaklar `ayarlar.CEVRE_VARSAYIMLARI` (değerleri Oğuz verdi).
- `uyarilar`: ölçümü dönemi kapsamayan kutu varsa yazar (bayat veride turlar boş sayılıp tasarruf şişiyor). `kutu1`'in 14 günlük verisi olmadığı sürece bu uyarı çıkar, normaldir.
- Testler: `test_rapor.py` (repodaki ilk kalıcı testler), `python -m unittest`. Eski ve yeni `/rapor` aynı veriyle karşılaştırıldı, mevcut alanlar aynı.
- Sonuç (bulut verisi, `gecmis` 2026-12-24'te yenilendi, 14 gün): 71,36 → 35,54 km. Tasarruf `akilli_rota` CO2e ve TL %50,2; `onerilen` CO2e %50,3, TL %81,7. Yıllık yakıt/enerji 5034 → 2507 → 923 TL.
- Sunumda sorulabilir: KEYU, CO2e'yi KUBA'ya göre neredeyse hiç düşürmüyor (km başına ikisi de ~0,080 kg); CO2e kazancı rotadan, KEYU'nun farkı TL'den.

**Sunum öncesi yapılacaklar** (tam liste `docs/YONETIM.md`'de):
- **27 Aralık 2026:** bulutta `kutu1` test verisi temizlenecek ve aynı seferde `gecmis` bir kez daha çalıştırılacak. `gecmis` gerçek kutuya (`gercek = 1`) dokunmaz (koddan ve bulutta doğrulandı), yani `kutu1` temizliği ayrı bir iştir. Sonra `/rapor` kontrol edilip rapordaki/sunumdaki rakamlar güncellenecek.

**9b tamamlandı (Railway Hobby).** **Aşama 9c tamamlandı (2026-12-20)**: giriş, roller, ayarlar, kutu düzenleme/pasif, toplandı, simülatör yönetimi; adımlar 0–5 hepsi yayında ve bulutta test edildi. **Aşama 10 tamamlandı (2026-12-23)**: ESP32 kartla test edildi, kutu derinliği 21 cm (yukarıda). **Sıradaki iş: Aşama 11** (test ve dokümantasyon). **Sunum: 28 Aralık 2026.**
- 9c-1 (ayarlar): `ayar` tablosu, `GET /ayarlar` (açık), `PUT /ayarlar` (geçici olarak `X-API-Key`; 2. adımda yönetici). durum/rota/rapor/simülatör ayarları DB'den okur, CLI `canli` her adımda `GET /ayarlar`. Testler: 11 doğrulama hatası 422, anahtarsız 401, eşik 30 → uyarı 1→7 ve rota 7 durak, tur saatleri [8,12,16] → rapor 28→42 tur, gecmis DB ayarıyla (tur 10, eşik 60) toplamalar 10:10'da. Yayından önce bulut yedeği `yedek/bulut-9c-oncesi.db` (yerelde, git'te yok).
- 9c-2 (giriş/roller): `kimlik.py` (scrypt şifre özeti, rastgele token + SHA-256 özeti DB'de, 7 gün, 5 hatalı denemede 60 sn kilit (bellekte), `giris_gerekli`/`yonetici_gerekli`, `/olcum` için ESP32 anahtarı ya da yönetici). Tablolar `kullanici` (silinmez, pasif), `oturum`. Uç noktalar: `/giris`, `/cikis`, `/ben`, `/ben/sifre`, `/kullanicilar` (GET/POST/PUT). Rol/aktif/şifre değişince oturumlar kapanır; son aktif yönetici pasif/toplayıcı yapılamaz (409). `anahtar.py` sadece ESP32 (`ATIK_ESP32_ANAHTARI` / `api_anahtari_esp32.txt`); uygulama anahtarı kalktı. `kullanici.py olustur|sifirla|liste` (rastgele şifre bir kez yazılır). Simülatör `canli` artık kutu eklemez (yönetici işi), eksikse `gecmis` çalıştırmayı söyler. Testler bulut yedeği kopyasında: rol/yetki matrisi, son yönetici, şifre değiştirme, çıkış, süre dolması, 5 hata → 429 ve 61 sn sonra açılma, DB'de düz şifre/token yok, OpenAPI'de iki şema.
  - Yayında (2026-12-20, `783710f`): Railway'den `ATIK_UYGULAMA_ANAHTARI` silindi (Oğuz paylaşmamıştı). Bulut testi: GET'ler açık, girişsiz yazma 401, ESP32 anahtarıyla ölçüm 201 (test ölçümü silindi). Oğuz ilk yöneticiyi kendi terminalinde açtı ve şifresini değiştirdi (bulutta 1 aktif yönetici).
- 9c-3 (kutu düzenleme/pasif): `kutu` tablosuna `aktif`, `pasif_zamani` (eski DB'ye ALTER ile). `ayarlar.KUTU_TURLERI` (422 dışı). `PUT /kutular/{id}` ad/tür/konum (konum ikisi birlikte), `DELETE` = pasif, `POST /kutular/{id}/aktif`, `GET /kutular?pasif=true`. Pasif kutu: `/kutular`, `/uyarilar`, `/rota`, simülatörde yok; `POST /olcum` 409; geçmiş ve dolum hızında var (`aktif: false`). Rapor: pasif kutu sadece `pasif_zamani`'ndan önceki turlarda (A ve numara rotası tur başına o turdaki kutularla, kümeye göre önbellekli); veri sürekliliği pasif anına kadar. Geri açınca `pasif_zamani` silinir (geçmiş tutulmuyor). `gecmis` pasif kutuya veri üretmez; `canli` pasifleri atlar, çalışırken pasif olanı (409) bırakır. Testler bulut yedeği kopyasında geçti (geçiş, 422/404/403/401/409, rapor turları, dolu pasif kutu uyarı/rotada yok, simülatör). Yayında (`ff92b3d`), öncesinde bulut yedeği `/data/yedek/elle-9c3-oncesi.db`. Oğuz iki sınırlamayı (geri açılan kutu tüm turlarda sayılır, `gecmis` pasif kutunun verisini siler) sunum için kabul etti.
- 9c-4 (toplandı): `toplama_bildirimi` tablosu (sadece basışlar) + `olcum(zaman)` indeksi. `toplama.py` eşleştirmeyi sorgu anında yapar: buton, düşüşün iki ölçümü arasındaysa uzaklık 0, değilse en yakın ölçüme; pencere içindeyse en yakın düşüşe bağlanır; bağlanmayan butonlar ilk butondan itibaren pencere içinde gruplanır. `POST /kutular/{id}/toplandi` (giriş, pasif 409), `GET /toplamalar` (yönetici; gun/durum/kutu_id), `/kutular`'da `son_toplama` (24 sa). Rapor toplama sayısı birleşik listeden (dağılım + `eslesme_dk`); turlar yine sadece sensörden. `simulator_bosaltti` 5. adıma kadar hep false. Testler: 13 sentetik eşleştirme senaryosu; API'de buton→sonra düşüş (dogrulanmadi→dogrulandi), düşüş→buton, iki toplayıcı tek toplama, hatalar, filtreler, rapor buton yokken eski formülle aynı (78). Yayında (`913c9fc`), öncesinde bulut yedeği `/data/yedek/elle-9c4-oncesi.db`. Bulut testleri (Oğuz'un yönetici hesabıyla, `kutu2`): buton→düşüş dogrulandi, ikinci basış aynı toplama, son_toplama, rapor 78→79→78, hatalar; test ölçümleri ve butonlar silindi. 2. ve 3. adımın yönetici testleri de bulutta geçti, `kutu2` eski hâlinde.
- 9c-5 (simülatör yönetimi): `sim_sunucu.py` (API içinde iş parçacığı, `simulator.py`'deki dolum kuralları, ölçümleri DB'ye doğrudan yazar, her adımda aktif sanal kutuları yeniden okur, listede olmayan sanal kutu ortalama hızla dolar). `GET /simulator`, `POST /simulator/baslat|durdur|tur|gecmis` (yönetici). Hız 1: 60 sn aralık, süresiz; hız > 1: 5 sn aralık, 2 saatte kendiliğinden durur. `toplandi` sanal kutuda simülasyon açıksa kutuyu boşaltır (`simulator_bosaltti`). `gecmis_uret(yazdir)` sonuç sözlüğü döner. API kapanırken simülasyon durur. Testler bulut yedeği kopyasında: yetkiler, 409/422, 11 sn'de 18 ölçüm (kutu1'e 0), toplandı→boşaltma dogrulandi, çalışırken pasif/geri açma, durdurunca yazma yok, gecmis canlıyı durdurur; saat ileri alınarak otomatik tur, tur kapalıyken tur yok, 2 saatte durma. Yayında (`306d185`), öncesinde bulut yedeği `/data/yedek/elle-9c5-oncesi.db`. Bulut testleri (Oğuz'un hesabıyla) geçti; sonunda `POST /simulator/gecmis` çalıştı (28 tur, 25 dolu, verimlilik %43,6), test butonu silindi, kutu1'de ölçüm yok, pasif kutu yok, ayarlar varsayılan (70, [8,16], 15), oturum kapatıldı.
- Not: `railway ssh` bazen "can't verify your SSH key right now" diyor (Railway tarafında geçici); biraz bekleyip tekrar denemek yetiyor.
- Railway kuralları (Oğuz): SQLite kalıcı diskte (volume), API anahtarı Railway ortam değişkeninde (repoda değil), serverless/uyku modu **kapalı**, Railway'in ücretli AI asistanı (Agent) **kullanılmayacak**. Kurulum CLI ile (Oğuz `railway login` yaptı). Harcama limitini Oğuz ayarladı.
- Onaylanan kod işleri: saat dilimi kodda `Europe/Istanbul`, simülatörün bulut veritabanına yazabilmesi, günlük yedek.
- 9b durumu (2026-12-20):
  - Kod (`b155124`): `zaman.py` (İstanbul saati), `ATIK_DB_YOLU`, `yedek.py` (03:00'ten sonra günlük, son 7), simülatör `canli` kutuları API ile ekler, `railway.json`. Yerelde test edildi.
  - Railway: proje `p13-atik`, servis `api` (kaynak GitHub master, **otomatik dağıtım kapalı**: Oğuz elle yayınlamayı seçti. Yayın: push + `railway redeploy --from-source --yes`. Sadece git'teki dosyalar gider (doğrulandı). `railway up` kullanılmayacak, yerel klasörü yükler. Railway'in GitHub uygulamasına repo erişimi verilirse otomatik dağıtım açılabilir, dikkat.), bölge EU West (Amsterdam), 1 kopya, uyku kapalı. Disk `api-volume` → `/data`. Değişkenler: `ATIK_DB_YOLU=/data/atik.db`, `TZ=Europe/Istanbul`, `ATIK_ESP32_ANAHTARI` ve `ATIK_UYGULAMA_ANAHTARI` (rastgele, sadece Railway'de; ESP32 anahtarı eski `ATIK_API_ANAHTARI`'nın değeri).
  - Adres: https://api-production-c832bc00.up.railway.app. Sertifika Let's Encrypt, zincir ISRG Root X1'e çıkıyor (ESP32'ye X1 gömülecek).
  - Bulut testleri geçti: HTTPS GET'ler, 401/201, ölçüm zamanı İstanbul saati, restart sonrası veri kalıyor, yedek `/data/yedek`'te, yerelden `canli` buluta 9 kutuyu ekledi. Bellek ~64 MB (en çok 207 MB).
  - Oğuz SSH anahtarı ekledi. Bulutta `gecmis` çalıştırıldı (28 tur, 25 dolu, verimlilik %44,9). `kutu1`'e testte yazılan ölçüm silindi (`kutu1` "veri yok"). Sunucu UTC'deyken `simdi()` İstanbul saati veriyor. Yedek listeleme/indirme çalışıyor (`railway volume files --volume api-volume ...`).
  - Canlı simülatör bulutta sürekli çalıştırılmaz (Oğuz'un kararı); veri güncel olmalıysa bulutta `gecmis` yeniden çalıştırılır. `docs/YONETIM.md`'de "Bulut" bölümü ve "Sunumdan önce yapılacaklar" listesi var.
  - Git Bash'te Railway komutlarında `/data` gibi yollar için `MSYS_NO_PATHCONV=1` gerekli (yoksa `C:/Program Files/Git/data` olur).
  - `railway.json` (Config as Code) eskidi, 2027-01-01'e kadar çalışıyor. Sunum 28 Aralık 2026 olduğu için şimdilik taşınmadı; **sunumdan sonra gerekirse** `railway config migrate --lang py` ile taşınacak (değişkenler `unmanaged`, anahtar dosyaya girmemeli).

## 8. Benimle çalışma tercihlerim
- Türkçe, samimi konuş. Cevaplar kısa-orta uzunlukta olsun, çok uzun olmasın (ayrıntı istersem söylerim).
- Haritayı ve planı **sadece afişteki gereksinimlere göre** çıkar, kendi yorumunu ekleme. Afişte olmayan bir şey önereceksen bunu açıkça "öneri" diye belirt.
- **Ben istemeden kod yazma, dosya oluşturma veya komut çalıştırma.** Önce o adımda ne yapacağımızı açıkla, onay verince uygula.
- Adım adım ilerle: bir aşama bitip test edilmeden sonrakine geçme.
- Kurulum sorularını (Python sürümü, işletim sistemi vb.) gereksiz yere sorma.
- Her aşama bitip test edilince **sormadan** CLAUDE.md'deki "Şu anki durum" bölümünü güncelle ve o aşamayı commit'le.
