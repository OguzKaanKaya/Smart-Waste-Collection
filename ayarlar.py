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

# Çevresel ve ekonomik etki (rapor.py, "cevre_ve_maliyet"). Fiyat ya da araç değişirse sadece burası güncellenir;
# değer, birim ve kaynak raporun "varsayimlar" listesinde aynen yayınlanır.
CEVRE_VARSAYIMLARI = {
    # KUBA Pikap 200 MAX (benzinli triportör, kampüsteki mevcut araç). YAKLAŞIK: KUBA'nın resmî değeri yok;
    # benzer 150 cc benzinli kargo triportörlerin üretici değeri 3,2–3,5 L/100 km. Erişim: Aralık 2026.
    "kuba_tuketim": {
        "ad": "KUBA Pikap 200 MAX yakıt tüketimi (yaklaşık)", "deger": 3.5, "birim": "L/100 km",
        "kaynak": "Benzer 150 cc benzinli kargo triportörün üretici değeri (3,2–3,5 L/100 km): "
                  "https://protruecn.en.made-in-china.com/product/FSsxgBNdewVP/China-150cc-Gasoline-Cargo-Tricycle-with-EEC.html"},
    # IPCC 2006 varsayılan değeri, motor benzini.
    "benzin_co2e": {
        "ad": "Benzin emisyon faktörü", "deger": 2.30, "birim": "kg CO2e/L",
        "kaynak": "IPCC 2006 varsayılan değeri (motor benzini): "
                  "https://greencalculus.com/data/ipcc-fuel-combustion-factors/"},
    # 24 Aralık 2026, İstanbul Avrupa yakası, vergiler dahil.
    "benzin_fiyati": {
        "ad": "Benzin fiyatı (vergiler dahil)", "deger": 77.31, "birim": "TL/L",
        "kaynak": "İstanbul Avrupa yakası, 24 Aralık 2026: https://fiyatinedir.net/akaryakit-zam-24-aralik-2026/"},
    # KEYU KYHW04-1 (elektrikli çöp aracı). Hesap: 72 V × 140 Ah ≈ 10,08 kWh batarya / 60 km menzil. Üretici
    # "60 km'den fazla" dediği için üst sınır; şarj kaybı hariç. Erişim: Aralık 2026.
    "keyu_tuketim": {
        "ad": "KEYU KYHW04-1 enerji tüketimi (üst sınır, şarj kaybı hariç)", "deger": 16.8, "birim": "kWh/100 km",
        "kaynak": "Hesap: 72 V × 140 Ah ≈ 10,08 kWh batarya, menzil 60 km'den fazla: "
                  "https://keyumotor.en.made-in-china.com/product/AGORBiYbYacl/China-Keyu-Chinese-Manufacturer-Side-Loading-Garbage-Truck-Tricycle-Electric-Garbage-Truck.html "
                  "ve https://keyumotor.com/products_18/189.html"},
    # 2022 verisi, dağıtım hattından bağlı tüketim noktası.
    "elektrik_co2e": {
        "ad": "Şebeke elektriği emisyon faktörü", "deger": 0.478, "birim": "kg CO2e/kWh",
        "kaynak": "Enerji ve Tabii Kaynaklar Bakanlığı, 2022 Üretim/Tüketim Emisyon Faktörleri "
                  "(dağıtım hattından bağlı tüketim noktası)"},
    # EPDK 4 Nisan 2026 tarifesi, ticarethane (Kamu ve Özel Hizmetler), AG tek zamanlı, vergiler HARİÇ.
    "elektrik_fiyati": {
        "ad": "Elektrik fiyatı (vergiler hariç)", "deger": 5.93, "birim": "TL/kWh",
        "kaynak": "EPDK 4 Nisan 2026 tarifesi, ticarethane (Kamu ve Özel Hizmetler), AG tek zamanlı: "
                  "https://gesatlasi.com.tr/veri/elektrik-tarifeleri/2026"},
}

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
