# Proje genelindeki ayarlar burada tek yerde tutulur.

import os

# Eşik, tur saatleri ve toplama eşleşme penceresi veritabanındaki "ayar" tablosunda tutulur
# (GET/PUT /ayarlar, sadece yönetici değiştirir). Buradaki değerler SADECE ilk kurulumda yazılır.
# Uyarı eşiği (%): doluluk bu değer ve üstündeyse kutu "toplanmalı" sayılır.
BASLANGIC_ESIK = 70
# Toplama turlarının saatleri: günde iki tur.
BASLANGIC_TUR_SAATLERI = (8, 16)
# "Toplandı" butonu ile sensör düşüşü bu kadar dakika içindeyse (önce ya da sonra) tek toplama sayılır.
BASLANGIC_TOPLAMA_ESLESME_DK = 15

# Taşma (%): doluluk bu değere ulaşınca kutu taşmış sayılır.
TASMA = 100

# Toplama tanımı: art arda iki ölçüm arasında doluluk en az bu kadar puan düşerse "toplama" sayılır.
TOPLAMA_DUSUSU = 50

# Ölçüm gönderme aralığı (saniye). Simülatörün canlı modu gerçek hızda bu aralıkla gönderir.
# ESP32'nin gönderme aralığı belli olunca onunla eşitlenecek.
OLCUM_ARALIGI_SN = 60

# SQLite veritabanı dosyası. Bulutta ATIK_DB_YOLU ortam değişkeniyle kalıcı diske verilir (/data/atik.db).
DB_YOLU = os.environ.get("ATIK_DB_YOLU", "atik.db")

# Bütün zamanlar bu saat diliminde tutulur (sunucunun saat diliminden bağımsız). Bkz. zaman.py.
SAAT_DILIMI = "Europe/Istanbul"

# Günlük yedek (yedek.py): her gün bu saatten sonra (SAAT_DILIMI) veritabanının bir kopyası alınır,
# veritabanının yanındaki "yedek" klasörüne yazılır, son YEDEK_SAYISI kopya tutulur.
YEDEK_SAATI = 3
YEDEK_SAYISI = 7

# Kampüs sınırı (GeoJSON çokgen, koordinat sırası [boylam, enlem]). Sadece kutu konum kontrolü için.
SINIR_DOSYASI = "kampus_siniri.geojson"

# Kampüs yolları (GeoJSON çizgiler, her yolda yol_no ve ad). Aracın kullandığı yol ağı.
YOL_DOSYASI = "kampus_yollari.geojson"
# İki dosya her istekte kontrol edilir, değişmişse API yeniden başlatılmadan tekrar okunur.

# Kutu en yakın yola en fazla bu kadar uzak olabilir (metre); uzaksa POST/PUT 422 döner.
KUTU_YOL_MAKS_UZAKLIK_M = 30

# Kapı yol ağının üzerinde olmalı: en yakın yola en fazla bu kadar uzak olabilir (metre).
KAPI_YOL_MAKS_UZAKLIK_M = 3

# Yol ağı: bir yolun ucu başka bir yola bu kadar (metre) yakınsa iki yol bağlı sayılır
# (geojson.io'da çizilen uçlar diğer yolun tam üstüne oturmayabiliyor).
UC_BAGLAMA_ESIGI_M = 3

# Toplama aracının ortalama hızı (km/sa). Süre = uzunluk / hız. Yol dosyasında hız bilgisi yok,
# bu yüzden şimdilik en kısa süreli yol = en kısa yol. Kuş uçuşu yedeğinde de bu hız kullanılır.
ARAC_HIZI_KMSA = 20

# OR-Tools'a her rota çözümü için verilen arama süresi (saniye). GET /rota'da 4 çözüm yapılır
# (2 kapı × "sadece toplanmalı" ve "bütün kutular"), yani istek yaklaşık 4 × bu kadar sürer.
ROTA_ARAMA_SURESI_SN = 0.2

# Afişteki hedef: toplama rotası verimliliği en az %30.
ROTA_VERIMLILIK_HEDEFI = 30

# Rapor (GET /rapor): her planlı tur için rota yeniden hesaplanır; hız için arama süresi daha kısa.
RAPOR_ARAMA_SURESI_SN = 0.05

# Afişteki hedefler: taşan kutu oranı en fazla %5, sistem çalışma süresi en az %99.
TASMA_HEDEFI = 5
CALISMA_HEDEFI = 99

# API açıkken bu aralıkla (saniye) "çalışıyorum" kaydı güncellenir (sistem çalışma süresi için).
CALISMA_KAYIT_ARALIGI_SN = 60

# CORS: API'yi hangi adreslerdeki web sayfaları çağırabilir. Geliştirme boyunca herkes ("*").
# Panelin adresi belli olunca buraya yazılıp daraltılabilir, ör. ["https://panel.ornek.com"].
CORS_IZINLI = ["*"]

# ESP32 anahtarı: POST /olcum bu başlıkta gönderilir (ESP32 ve simülatör). Git'e girmez:
# önce ortam değişkenine, yoksa dosyaya bakılır; ikisi de yoksa API ilk açılışta dosyayı oluşturur.
# (9c-2'de uygulama anahtarı kaldırıldı; web/mobil kullanıcı girişi kullanır.)
API_ANAHTARI_BASLIGI = "X-API-Key"
ESP32_ANAHTARI_DEGISKENI = "ATIK_ESP32_ANAHTARI"
ESP32_ANAHTARI_DOSYASI = "api_anahtari_esp32.txt"
# Aşama 9'daki tek anahtar dosyası; varsa açılışta ESP32 anahtar dosyası olarak adı değiştirilir.
ESKI_API_ANAHTARI_DOSYASI = "api_anahtari.txt"

# Kutu türleri (sabit liste, 9c-3). Mevcut kutular "genel".
KUTU_TURLERI = ("genel", "geri_donusum", "organik", "cam_metal")

# Kullanıcı girişi (kimlik.py): token geçerlilik süresi, hatalı giriş sınırı, en kısa şifre.
TOKEN_GECERLILIK_GUN = 7
GIRIS_DENEME_SINIRI = 5   # aynı kullanıcı adıyla art arda bu kadar hatalı denemeden sonra
GIRIS_BEKLEME_SN = 60     # bu kadar saniye beklenir (429)
SIFRE_MIN_UZUNLUK = 8

# Kampüs kapıları (toplama aracı bir kapıdan girer, aynı kapıdan çıkar; "depo" yerine).
# Bu değerler sadece ilk kurulumda veritabanına yazılır; sonra PUT /kapilar/{kapi_id} ile değişir.
# (kapi_id, ad, enlem, boylam)
BASLANGIC_KAPILARI = [
    ("kapiA", "Kapı A", 40.951631, 29.393178),
    ("kapiB", "Kapı B", 40.950478, 29.392188),
]
