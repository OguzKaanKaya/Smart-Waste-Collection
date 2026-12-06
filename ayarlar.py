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

# Depo (toplama aracının çıkış noktası) konumu.
# GEÇİCİ: kampüsün yaklaşık konumu, ekip karar verince güncellenecek.
DEPO_ENLEM = 40.9470
DEPO_BOYLAM = 29.3790
