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
- **Uyarı eşiği: %70.** Doluluk %70 ve üstü olunca kutu "toplanmalı" durumuna geçer ve toplayıcılar uyarılır. Eşik kodda tek bir sabitte tutulacak.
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
8. **Rapor (`GET /rapor`):** ölçüm sayısı, toplanan kutu sayısı, rota mesafeleri, taşma oranı, sistem çalışma süresi. Çevresel/ekonomik hesabı diğer mühendisler yapacak, API rakam sağlayacak.
9. **Web/mobil hazırlığı:** CORS, ağdaki arkadaşlara erişim, `/docs` sayfasını paylaşma.
10. **Prototiple bağlama:** HTTP veya MQTT (açık karar), o zamana kadar simülatör.
11. **Test ve dokümantasyon:** `/docs` ile test, sınır senaryoları (hatalı doluluk, olmayan kutu, tam %70, ölçüm gelmeyen kutu), README, mimari şema.

Sıra: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11

## 7. Şu anki durum
- **Aşama 1 tamamlandı ve test edildi:** `venv` (Python 3.13), `fastapi` + `uvicorn` kuruldu (`requirements.txt`). Dosyalar: `ayarlar.py` (`ESIK = 70`), `main.py` (`GET /` → `{"durum": "çalışıyor"}`), `db.py` / `simulator.py` / `rota.py` (boş iskelet), `.gitignore` (`venv/`, `atik.db`, `__pycache__/`). `GET /` ve `/docs` 200 döndü. Git deposu kuruldu ve commitlendi.
- **Aşama 2 tamamlandı ve test edildi:** `ayarlar.py`'ye `DB_YOLU`, `DEPO_ENLEM`, `DEPO_BOYLAM` eklendi. `db.py`: `baglanti()` (foreign_keys açık) ve `tablolari_olustur()` (`kutu`, `olcum` tabloları + `kutu1` kaydı, tekrar çalışınca kayıt çoğalmaz). CHECK kısıtları: doluluk 0–100, gercek 0/1; `olcum.kutu_id` yabancı anahtar. `main.py` açılışta tabloları oluşturur. (Depo ve `kutu1`'in o zamanki koordinatları 7a'da değişti; depo yerine kapılar geldi.)
- **Aşama 3 tamamlandı ve test edildi:** `POST /olcum` (gövde: `kutu_id`, `doluluk`) → 201 ve kaydedilen ölçüm. Pydantic ile doluluk 0–100 kontrolü (aralık dışı / sayı değil / eksik alan → 422), olmayan kutu → 404 "Kutu bulunamadı". `zaman` sunucu yazar (yerel saat, ISO, saniye); gövdede gelen `zaman` yok sayılır. `db.py`'ye `kutu_var_mi()` ve `olcum_ekle()` eklendi. Test ölçümleri silindi.
- Not: API doluluk yüzdesi alıyor; mesafe (cm) → yüzde dönüşümünü ESP32 tarafı yapacak (prototip ekibine iletilecek).
- **Aşama 4 tamamlandı ve test edildi:** `GET /kutular` (her kutu + son ölçümün `doluluk`/`zaman` + `durum`) ve `GET /uyarilar` (sadece "toplanmalı" kutular). Son ölçüm **zamana göre** bulunur, eşitlikte `id`'ye bakılır (simülatör geçmiş tarihli veri yazabilir). Bunun için `db.py`'ye `kutulari_son_olcumle_getir()` eklendi (ROW_NUMBER, LEFT JOIN). Durum hesabı tek yerde: yeni `durum.py` → `durum_hesapla()` (≥ `ESIK` → "toplanmalı", altı → "normal", ölçüm yok → "veri yok") ve `kutulari_durumla_getir()`. `/kutular`, `/uyarilar` ve ileride rota bunu kullanacak. Testler: ölçüm yok, %50, tam %70, çoklu ölçüm, geçmiş tarihli kayıt, aynı zamanlı kayıt. Hepsi geçti.
- Not: `zaman` ISO metni olarak sıralanıyor. Simülatör de aynı formatı (`YYYY-MM-DDTHH:MM:SS`) kullanmalı.
- `kutu1`'in 14 deneme ölçümü Oğuz'un isteğiyle silindi. `kutu1` şu an "veri yok" durumunda.
- **Aşama 5 tamamlandı ve test edildi.** Verilen kararlar:
  - 9 sanal kutu (`kutu2`–`kutu10`, "Sanal Kutu N", tür "genel", `gercek = 0`). (O zamanki koordinatlar kampüs dışındaydı; 7a'da kampüs içine taşındı.)
  - `ayarlar.py`'ye eklenenler: `TASMA = 100`, `TOPLAMA_DUSUSU = 50` (toplama = art arda iki ölçüm arasında en az 50 puan düşüş; ayrı tablo yok), `TOPLAMA_SAATLERI = (8, 16)`.
  - Günde iki tur (08:00 ve 16:00). Turda doluluğu ≥ `ESIK` olan kutular %0–5'e iner; boşaltma ölçümü geçmiş modda tur saatinden 10 dk sonra, canlı modda aynı zaman damgasıyla yazılır. Turlar arasında kutu %100'e ulaşırsa taşar ve 100'de kalır.
  - Dolma hızı: her kutunun temel hızı farklı (saatte 1,5–6 puan) × saat katsayısı (gece 0,1, öğlen 2,0) × hafta sonu 0,4 × rastgele sapma (0,7–1,3).
  - Geçmiş mod veritabanına `db.py` üzerinden doğrudan yazar (geçmiş tarihli veri için). Canlı mod ESP32 gibi **`POST /olcum` ile API üzerinden** gönderir, zamanı sunucu yazar.
- `db.py`'ye eklenenler: `kutu_ekle_veya_guncelle()` (upsert, koordinat değişince tekrar çalıştırmak yeter), `sanal_olcumleri_sil()`, `olcumleri_toplu_ekle()`. `olcum_ekle()` zaman almaz, zamanı her zaman sunucu yazar.
- `ayarlar.py`: `OLCUM_ARALIGI_SN = 60`. Canlı modun gerçek hızdaki gönderme aralığı. ESP32'nin aralığı belli olunca eşitlenecek.
- `simulator.py` kullanımı:
  - `python simulator.py gecmis`: Son 14 günün saatlik verisini üretir (~3100 ölçüm). Önce sanal kutuların eski ölçümlerini siler, `kutu1`'e dokunmaz.
  - `python simulator.py canli`:
    - API açık olmalı. Başlangıç doluluğunu `GET /kutular`'dan alır, gerçek hızda `OLCUM_ARALIGI_SN` aralıkla gönderir.
    - Turlar gerçek saatte (08:00, 16:00) yapılır.
    - API başlangıçta kapalıysa hata verip çıkar. Çalışırken kapanırsa uyarı yazar ve devam eder.
    - Parametreler: `--aralik`, `--api` (varsayılan `http://127.0.0.1:8000`).
  - `--hiz K`: **Sadece gösterim için.**
    - Simülatör kendi simülasyon saatini tutar. Saat başlatıldığı andaki gerçek saatten başlar ve K kat hızlı akar (60: 1 gerçek dk = 1 sim saati).
    - Dolumdaki saat/gün etkisi ve otomatik turlar bu saate göre işler.
    - Dolum saat sınırlarında bölünerek hesaplanır (`donem_dolumu`).
    - Varsayılan aralık 5 sn olur. Terminalde `[Sim Pzt 16:00]` etiketi görünür, ekrana uyarı yazılır.
    - Kayıt zamanını yine sunucu yazar, bu yüzden analizi bozar. Gösterimden sonra `gecmis` ile sıfırlanmalı (README'de yazılı).
    - `--hiz 1`'de simülasyon saati gerçek saatle aynıdır.
  - `--otomatik-tur acik|kapali` (varsayılan `acik`).
  - Çalışırken **`t` + Enter** ile hemen elle tur yapılır (arka plan thread'i + `threading.Event`, aralık beklenmez). Tur çıktısı: `TOPLAMA (elle|otomatik): kutu3 %87 → %2`.
  - Otomatik ve elle tur aynı `toplama_turu()` fonksiyonunu kullanır. `tur_gecti_mi` artık aradaki tüm günlere bakıyor.
  - README'deki sunum komutu: `python simulator.py canli --hiz 60`. `--otomatik-tur kapali` "turu sadece elle yapmak istersen" diye alternatif olarak yazılı.
- `README.md` (taslak) oluşturuldu: çalıştırma, simülatör kullanımı, gösterim sonrası sıfırlama adımı. Tam hâli Aşama 11'de yazılacak.
- Test sonuçları:
  - Tekrar çalıştırınca veri çoğalmıyor.
  - Toplamaların hepsi ≥ 50 puan (en küçüğü ~66) ve sadece tur saatlerinde.
  - Taşmış saatlik ölçüm oranı ~%1.
  - Saatlik ortalama artış: gece 0,3, öğlen ~5,8. Hafta içi 2,7, hafta sonu 1,1. Yani örüntü belirgin.
  - `tur_gecti_mi` sınır testleri geçti.
  - Canlı mod (API üzerinden):
    - Zamanları sunucu yazıyor, gelecek tarihli kayıt yok.
    - Varsayılan aralık 60 sn, `--hiz` kullanılınca 5 sn ve uyarı çıkıyor.
    - Zorla tur testinde boşaltma çalıştı.
    - API kapalı senaryoları (başlangıçta ve çalışırken) beklendiği gibi çalıştı.
    - `donem_dolumu` saat ve hafta sonu bölme testleri geçti. Çok günlü `tur_gecti_mi` testi geçti.
    - `t` + Enter ile elle tur, `--aralik 10` beklemeden hemen yapılıyor.
    - Otomatik tur simülasyon saatindeki 08:00'da yapıldı. `kapali` iken hiç yapılmadı.
    - `--hiz 1`'de gerçek zaman etiketi gösteriliyor. Girdi kapalıyken (EOF) çökme yok.
  - Veritabanında şu an 14 günlük temiz sanal geçmiş var, `kutu1`'de ölçüm yok.
- `/kutular` numara sırasıyla sıralanıyor (`kutu1`, `kutu2`, …, `kutu10`).
- **Aşama 6 tamamlandı ve test edildi.** Uç noktalar:
  - `GET /kutular/{kutu_id}/gecmis?baslangic=&bitis=`:
    - Varsayılan son 24 saat. Ölçümler zaman, eşitlikte id sırasıyla döner.
    - Olmayan kutu → 404. `baslangic > bitis` → 422.
    - Saat dilimli tarih (`Z`) yerel saate çevrilir.
  - `GET /analiz/saatlik` ve `GET /analiz/gunluk`:
    - Parametreler: `tur=seri|profil` (varsayılan `profil`), `kutu_id`, `gun` (varsayılan 14, 1–365).
    - Profil: saatlikte günün her saati (0–23), günlükte haftanın her günü (Pzt–Paz). Seri: her takvim saati veya tarihi.
    - Her satırda `ortalama_doluluk`, `ortalama_dolum_hizi` (puan/saat) ve `kutu_sayisi` var.
  - `GET /analiz/dolum-hizi?gun=14`: Kutuları ortalama dolum hızına göre sıralar (en hızlı önce, verisi olmayanlar sonda, `sira` alanıyla).
- Hesaplar `analiz.py`'de (Aşama 8'deki rapor da bunu kullanacak). `db.py`'ye `olcumleri_getir()` eklendi.
  - Ortalama doluluk: Önce her kutunun kendi ortalaması, sonra kutular arasında ortalama.
  - Dolum hızı: Kutu bazında toplam artış / toplam süre, sonra kutular arasında ortalama. Ölçüm çifti, ilk ölçümün saatine yazılır.
  - Dolum hızında hesaba katılmayan çiftler:
    - Toplama (≥ `TOPLAMA_DUSUSU` düşüş).
    - İlk ölçüm `TASMA` ise. Taşma dönemlerinde hız biraz düşük çıkar, raporda belirtilmeli.
    - 2 saatten uzun aralık (`MAKS_OLCUM_ARALIGI`, veri kesintisi).
    - Süresi sıfır olan çiftler.
- Testler:
  - El hesaplı küçük veri setiyle tüm ortalamalar, filtreler ve hariç tutma kuralları doğrulandı.
  - 14 günlük simülasyon verisinde örüntü net:
    - Saatlik dolum hızı gece 0,3, sabah ~2,4, öğlen ~5,8, akşam ~1,5.
    - Günlük dolum hızı hafta içi ~2,7, hafta sonu ~1,1.
    - Dolum hızı sıralaması simülatördeki temel hızlarla aynı (en hızlı kutu10, en yavaş kutu2).
  - Ortalama doluluk tur saatlerinden sonra düşüyor (09:00 ve 17:00 en düşük). Bu yüzden örüntüyü dolum hızı daha iyi gösteriyor.
- `README.md`'ye **API Referansı** bölümü eklendi (web/mobil ekibi için).
  - Giriş: adres, `/docs`, durumlar ve %70 eşiği, zaman formatı, dolum hızında hesaba katılmayanlar, hata formatı.
  - Uç nokta başına: parametreler, gerçek veriden örnek istek ve cevap, hata kodları.
  - Örnekler çalışan API'ye karşı otomatik doğrulandı: 11 JSON bloğu geçerli, 9 GET ve 1 POST örneği, 16 hata durumu. `POST` örneği yedek üzerinde denendi, veritabanı geri yüklendi.
  - **Yeni uç nokta eklenince veya değişince bu bölüm de güncellenmeli.**
- Not (Aşama 10 için): Kısa aralıklı ölçümlerde sensör gürültüsü dolum hızını şişirebilir. README örneği hazırlanırken 9 sn arayla gönderilen %45,5 → %46 ölçümleri `kutu1` için 200 puan/saat verdi. ESP32 bağlanınca gerçek veride kontrol edilmeli.
- **Aşama 7a tamamlandı ve test edildi (konum yönetimi):**
  - Yeni `konum.py`: sınır ve yol dosyalarını okur (shapely), dosya değişince (değişme zamanına bakarak) yeniden okur. Mesafeler metre (kampüs çevresinde düzleme izdüşüm; Haversine ile farkı ≤0,1 m).
  - `ayarlar.py`: `DEPO_ENLEM/BOYLAM` kaldırıldı. Yerine `SINIR_DOSYASI`, `YOL_DOSYASI`, `KUTU_YOL_MAKS_UZAKLIK_M = 30`, `KAPI_YOL_MAKS_UZAKLIK_M = 3`, `BASLANGIC_KAPILARI` (sadece ilk kurulumda yazılır).
  - `db.py`: `kapi` tablosu; `kutu_getir`, `kutu_ekle` (sadece ekler, varsa dokunmaz), `kutu_konum_guncelle`, `kapilari_getir`, `kapi_getir`, `kapi_konum_guncelle`. `kutu_ekle_veya_guncelle` kaldırıldı.
  - Uç noktalar:
    - `POST /kutular` → 201. Gövde: `kutu_id` (harf/rakam/_/-), `ad`, `enlem`, `boylam`, `tur` ("genel"), `gercek` (false). Hatalar: 409 (aynı id), 422 ("Konum kampüs sınırı dışında" / "Konum en yakın yoldan 30 m'den uzak (en yakın: Yol 11, 49.6 m)").
    - `PUT /kutular/{kutu_id}` (sadece konum): 404, 422.
    - `GET /kapilar`, `PUT /kapilar/{kapi_id}` (sınırdan muaf, yola ≤3 m; 404, 422).
    - `GET /kampus-siniri` (GeoJSON olduğu gibi).
    - Cevaplarda `en_yakin_yol` (`yol_no`, `ad`, `mesafe_m`).
    - Sınır/yol dosyası yok ya da bozuksa konum kullanan uç noktalar 503 döner, diğerleri çalışır.
  - Açılışta ve dosya değişince kurallara uymayan kutu/kapı için terminale "Konum uyarısı" yazılır.
  - Simülatör artık kutuyu sadece yoksa ekler; API'den değiştirilen konumun üzerine yazmaz.
  - Kutular kampüs içine taşındı (`PUT` ile; ölçümler korundu). **Koordinatlar kesin, Oğuz onayladı**: yol kenarında (~6 m), en kısa kutu arası 107 m (kutu5–kutu10). Kutu → en yakın yol: kutu1 Yol 23, kutu2 Yol 15, kutu3 Yol 19, kutu4 Yol 11, kutu5 Yol 15, kutu6 Yol 15, kutu7 Yol 4, kutu8 Yol 19, kutu9 Yol 5, kutu10 Yol 31.
  - Testler: 21 uç nokta testi (geçerli/409/422 sınır dışı/422 yola uzak/yol üstü ama sınır dışı/biçim hataları/404/kapı muafiyeti), dosya yeniden okuma, bozuk/eksik dosya (503) ve geri dönüş, `yol_no` tekrarı, sınırın tam üstündeki nokta (içeride), sıfırdan veritabanı, simülatörün konumu korumaması. Hepsi geçti.
  - README API Referansı'na konum kuralları, 409/503 ve 5 yeni uç nokta eklendi.
- Yol dosyası analizi (7b için): 1 m eşikte ağ tek parça. 26 "kesişme" aslında uçların 0,1–1,4 m taşması. Çıkmaz uçlar gerçek (Yol 32: ağaçlar var). Yol 1, 2 ve 12'nin 83 m'si sınır dışında (kapılara giden kısım), kesilmeyecek.
- **Aşama 7b tamamlandı ve test edildi (yol ağı):**
  - Yeni `yol_agi.py` (networkx). Ağ `kampus_yollari.geojson`'dan kurulur, dosya değişince yeniden kurulur. Gerçek ağ: 214 düğüm, 248 kenar, tek parça, kurulum ~20 ms.
  - Kurulum kuralları:
    - Ardışık iki köşe arası bir kenar. Uzunluk metre, süre = uzunluk / `ARAC_HIZI_KMSA` (20). Bütün yollar çift yönlü.
    - Uç başka bir yola `UC_BAGLAMA_ESIGI_M` (3 m) içindeyse o yol bölünüp bağlanır. Gerçek ağda 54 bağlantı, toplam 19,4 m, en uzunu 1,27 m.
    - Ortadan, ortak köşe olmadan kesişen yollar bağlanmaz, uyarı verilir. Gerçek ağda yok.
  - `konum.py`: `metreye` (public), `dereceye`, `yol_verisi` eklendi. Yollar artık tek parça `LineString` olmalı.
  - `matris(noktalar)`, 7c için:
    - Her nokta çifti için en kısa süreli yol (Dijkstra). Dönenler: `sure_sn`, `mesafe_m`, `cizgi` (`[enlem, boylam]` listesi) ve `kus_ucusu` matrisleri, her nokta için `yol_no` ve `yola_uzaklik_m`.
    - Nokta en yakın yoldaki izdüşümüne bağlanır, kutu–yol arası süreye eklenmez.
    - Yol dosyası okunamazsa bütün matris kuş uçuşu (`yontem: "kus_ucusu"`, `uyari`). Yol yoksa sadece o ayak kuş uçuşu.
    - 12 nokta ~35 ms.
  - `GET /yol-agi`: yol sayısı, toplam uzunluk (3504,4 m), hız, bağlı parça sayısı, kapı başına ulaşılamayan yollar, uyarılar, yollar (`[enlem, boylam]` çizgileri).
  - Açılışta ve dosya değişince terminale "Yol ağı uyarısı" yazılır (bağlanmamış kesişme, "Yol 33 ulaşılamıyor (başlangıç: Kapı A)").
  - Testler, hepsi geçti:
    - El hesaplı küçük ağ: 1 m boşluk bağlandı, ortadan kesişme bağlanmadı ve uyarıldı, kopuk yol uyarıldı, ulaşılamayan noktaya kuş uçuşu kullanıldı, aynı kenarda iki nokta.
    - Gerçek ağ (2 kapı ve 10 kutu): matris simetrik, süre = mesafe / hız, üçgen eşitsizliği sağlanıyor, kuş uçuşundan kısa yol yok. Çizgi yolların üstünde (en fazla 0,37 m sapma, bağlantı boşlukları), çizgi uzunluğu mesafeye eşit. Bağımsız bir Dijkstra ile aynı sonuç.
    - API: `/yol-agi`, dosyaya kopuk ve kesişen yol eklenince uyarılar, bozuk dosyada 503 ve kuş uçuşuna dönüş, geri yükleme.
  - Gözlem: yol mesafesi kuş uçuşunun ortalama 1,68 katı. En uç durum kutu4–kutu8: kuş uçuşu ~150 m, yol 868 m (oran 5,8).
    - Oğuz onayladı: Yol 11 ile Yol 19 arasında gerçekte de geçiş yok.
    - Hesaplanan güzergâh Yol 11 → 4 → 15 → 6 → 30 → 23 → 21 → 7 → 9 → 19 (868 m). Oğuz'un tarif ettiği Yol 4 → 15 → 9 → 19 güzergâhı 1133 m.
    - Oğuz onayladı: dosyadaki **bütün yollar araca uygun**, `"arac": false` işaretine şimdilik gerek yok.
  - README: koordinat sırası tablosu (API alanları ve çizgiler `[enlem, boylam]`, GeoJSON `[boylam, enlem]`) ve `GET /yol-agi` eklendi.
  - Raporda belirtilecek sınırlamalar: kavşakta yavaşlama ve geri dönüş manevrası hesaba katılmıyor, hız her yolda aynı.
- **Aşama 7c tamamlandı ve test edildi (rota):**
  - `rota.py` (iskeletin yerine):
    - `en_yakin_komsu` → `ortools_iyilestir` (yönlendirilmiş yerel arama, başlangıç olarak en yakın komşu turu, süre 0,1 sn hassasiyetle). 0–2 durakta OR-Tools çalıştırılmaz.
    - Her kapı için çözülür, toplam süresi kısa olan kapı seçilir (eşitlikte ilk kapı). Optimizasyon süreye göre.
  - `ortools==9.15.6755` kuruldu. `ayarlar.py`: `ROTA_ARAMA_SURESI_SN = 0.2`, `ROTA_VERIMLILIK_HEDEFI = 30`.
  - `GET /rota` (parametresiz, her istekte yeniden, ~0,5–1 sn):
    - Rota: kapı, `duraklar` (sıra, doluluk, `yola_uzaklik_m`, varışa kadar süre/mesafe), `ayaklar` (`kus_ucusu` işaretli), `cizgi` (`[enlem, boylam]`), `uyarilar`, `yontem`.
    - Toplanacak kutu yoksa `mesaj: "Toplanacak kutu yok"` ve boş rota.
    - `karsilastirma`: iki kapının toplamları, en yakın komşu turu, `ortools_iyilestirme_yuzde`.
    - `verimlilik`: A = `tum_kutular` (**"veri yok" dahil**, Oğuz'un kararı: bugünkü düzende araç her kutuya gider), B = `sadece_toplanmali` (asıl rota), `sure_verimliligi_yuzde` = (A−B)/A×100, `mesafe_verimliligi_yuzde`, `hedefe_ulasildi` (≥ %30), üçüncü bilgi `numara_sirasi`. Toplanacak kutu yoksa verimlilik %100, hepsi doluysa %0.
  - Testler, hepsi geçti:
    - **OR-Tools, Held-Karp (kesin çözüm) ile karşılaştırıldı:** gerçek veride 44 durum (2 kapı × alt kümeler, 3–10 kutu) ve 30 rastgele 10 duraklı matris, hepsinde kesin en iyi tur bulundu. En yakın komşu tek başına ortalama %4–9, en çok %31 uzun.
    - Senaryolar (doluluk taklit edilerek): veri yok, hepsi %50, tam %70, 2 kutu, "veri yok" kutularla karışık, hepsi dolu, yol dosyası yok (kuş uçuşu ve uyarı). Toplamlar tutarlı, kapı seçimi doğru.
    - Kapı B sadece kutu4, kutu7 ve kutu9 için daha yakın. Sadece bu kutular doluyken Kapı B seçiliyor, test edildi.
    - API: `GET /rota` 200, 0,49 sn, iki istek aynı sonucu veriyor.
  - Şu anki veride (sadece kutu6 toplanmalı): rota Kapı A → kutu6 → Kapı A, 155,9 sn / 866 m. Bütün kutular 458,7 sn / 2548 m, numara sırası 1059 sn / 5885 m. Süre verimliliği %66.
  - README: `GET /rota` bölümü (alanlar, verimlilik tanımı) eklendi.
- **Aşama 7 tamamlandı.**
- (Bir ara `rota_goster.py` (Leaflet haritası) eklendi. Oğuz bunu istemedi; proje ve GitHub b994deb'ye döndürüldü. Yerelde `yedek-550cd61` dalında duruyor.)
- **Aşama 8 tamamlandı ve test edildi (rapor):**
  - Yeni `rapor.py`, `GET /rapor?gun=14&detay=false`. Bölümler:
    - `olcumler`: toplam/gerçek/sanal.
    - `toplamalar`: ≥50 puan düşüş.
    - `tasma`: kutu-gün oranı (ana rakam, hedef ≤5), taşma süresi oranı.
    - `kutular`: kutu başına sayılar.
    - `turlar`: planlı tur sayısı, dolu ve boş tur sayısı, sadece dolu turlardan ortalama süre ve mesafe verimliliği, hedefe ulaşıldı mı (≥30), toplamlar (optimize / tüm kutular / numara sırası), A ve numara rotası. `detay=true` ile her turun listesi: zaman, boş tur mu, toplanmalı kutular, A, B, verimlilik.
    - `calisma_suresi`: API oranı ve kesintiler, gerçek kutuların veri sürekliliği (hedef ≥99).
  - Hız: `RAPOR_ARAMA_SURESI_SN = 0.05`. Aynı kutu kümesi bir kez çözülüyor, A bir kez hesaplanıyor. 14 günlük rapor ~1,9 sn.
  - Yeni `calisma.py`:
    - Açılışta `calisma` tablosuna aralık açar ve `CALISMA_KAYIT_ARALIGI_SN` (60) ile `son` alanını günceller (asyncio görevi; hata olursa uyarı yazar, durmaz). Kapanışta son kez günceller.
    - Oran ilk kayıttan itibaren hesaplanır. Bu süreç şu ana kadar açık sayılır, çakışan aralıklar birleştirilir.
  - `db.py`: `calisma` tablosu, `calisma_baslat`/`guncelle`/`kayitlari`, `ilk_olcum_zamani`. `ayarlar.py`: `RAPOR_ARAMA_SURESI_SN`, `TASMA_HEDEFI = 5`, `CALISMA_HEDEFI = 99`, `CALISMA_KAYIT_ARALIGI_SN = 60`.
  - `rota.py`: `en_iyi_tur`, `ozet`, `yuvarla`, `yuzde` dışa açıldı, arama süresi parametre oldu. `/rota` boşken verimlilik `null`, mesaj "Toplanacak kutu yok, tur gerekmiyor".
  - Testler, hepsi geçti:
    - Tur anı kuralı: canlı modda aynı saniyede dolu+boş ölçüm (dolu alınıyor), geçmiş modda 08:00 dolu / 08:10 boş, turdan önce gerçek bir toplama (boş alınıyor), ölçüm yok.
    - Gerçek veride yeniden kurulan 28 turun hepsi veride gerçekten boşaltılan kutularla aynı.
    - Optimallik: 24 farklı kutu kümesi ve A, 0,05 sn ile Held-Karp'la aynı sonucu verdi. Negatif verimlilik yok.
    - El hesaplı veri: ölçüm, toplama, kutu-gün, taşma süresi (%22,58), turlar, ortalamanın sadece dolu turlardan alınması, `detay`, veri sürekliliği (%66,67), API oranı (çakışan aralıklar, kesintiler, aktif süreç).
    - Kayıt döngüsü. API uç noktası: 200, `detay`, `gun` 0/366 ve `detay=belki` → 422.
  - 14 günlük simülasyon sonucu:
    - 28 tur, 26 dolu, 2 boş. Ortalama toplanan kutu 3,0. **Ortalama süre verimliliği %45,6 (hedef %30 geçildi).**
    - Toplam: optimize 36,0 km, tüm kutular 71,4 km, numara sırası 164,8 km.
    - Taşma kutu-gün %8,73 (hedef ≤%5 geçilmedi, çoğu kutu10'da: 14 günün 9'u). Süre oranı %0,47. 78 toplama.
    - Bir turda (6 kutu) verimlilik %0: kalan 4 kutu zaten yol üstünde, Held-Karp ile doğrulandı.
  - Not: Oğuz 8000 portunda `uvicorn main:app --reload` çalıştırıyordu. Çalışma kaydı 2026-12-06 23:39'da başladı. Test sunucusunun (8001) kaydı silindi.
  - README: `GET /rapor` bölümü eklendi, `/rota` boş tur açıklaması güncellendi.
- Sıradaki iş: Aşama 9 (web/mobil hazırlığı: CORS, ağdaki arkadaşlara erişim, `/docs` paylaşımı).

## 8. Benimle çalışma tercihlerim
- Türkçe, samimi konuş. Cevaplar kısa-orta uzunlukta olsun, çok uzun olmasın (ayrıntı istersem söylerim).
- Haritayı ve planı **sadece afişteki gereksinimlere göre** çıkar, kendi yorumunu ekleme. Afişte olmayan bir şey önereceksen bunu açıkça "öneri" diye belirt.
- **Ben istemeden kod yazma, dosya oluşturma veya komut çalıştırma.** Önce o adımda ne yapacağımızı açıkla, onay verince uygula.
- Adım adım ilerle: bir aşama bitip test edilmeden sonrakine geçme.
- Kurulum sorularını (Python sürümü, işletim sistemi vb.) gereksiz yere sorma.
- Her aşama bitip test edilince **sormadan** CLAUDE.md'deki "Şu anki durum" bölümünü güncelle ve o aşamayı commit'le.
