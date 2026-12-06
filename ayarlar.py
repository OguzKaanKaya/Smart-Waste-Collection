# Proje genelindeki ayarlar burada tek yerde tutulur.

# Uyarı eşiği (%): doluluk bu değer ve üstündeyse kutu "toplanmalı" sayılır.
ESIK = 70

# Taşma (%): doluluk bu değere ulaşınca kutu taşmış sayılır.
TASMA = 100

# Toplama tanımı: art arda iki ölçüm arasında doluluk en az bu kadar puan düşerse "toplama" sayılır.
TOPLAMA_DUSUSU = 50

# Ölçüm gönderme aralığı (saniye). Simülatörün canlı modu gerçek hızda bu aralıkla gönderir.
# ESP32'nin gönderme aralığı belli olunca onunla eşitlenecek.
OLCUM_ARALIGI_SN = 60

# Toplama turlarının saatleri (simülatör kullanır): günde iki tur.
TOPLAMA_SAATLERI = (8, 16)

# SQLite veritabanı dosyası.
DB_YOLU = "atik.db"

# Kampüs sınırı (GeoJSON çokgen, koordinat sırası [boylam, enlem]). Sadece kutu konum kontrolü için.
SINIR_DOSYASI = "kampus_siniri.geojson"

# Kampüs yolları (GeoJSON çizgiler, her yolda yol_no ve ad). Aracın kullandığı yol ağı.
YOL_DOSYASI = "kampus_yollari.geojson"
# İki dosya her istekte kontrol edilir, değişmişse API yeniden başlatılmadan tekrar okunur.

# Kutu en yakın yola en fazla bu kadar uzak olabilir (metre); uzaksa POST/PUT 422 döner.
KUTU_YOL_MAKS_UZAKLIK_M = 30

# Kapı yol ağının üzerinde olmalı: en yakın yola en fazla bu kadar uzak olabilir (metre).
KAPI_YOL_MAKS_UZAKLIK_M = 3

# Kampüs kapıları (toplama aracı bir kapıdan girer, aynı kapıdan çıkar; "depo" yerine).
# Bu değerler sadece ilk kurulumda veritabanına yazılır; sonra PUT /kapilar/{kapi_id} ile değişir.
# (kapi_id, ad, enlem, boylam)
BASLANGIC_KAPILARI = [
    ("kapiA", "Kapı A", 40.951631, 29.393178),
    ("kapiB", "Kapı B", 40.950478, 29.392188),
]
