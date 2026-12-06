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
- Rota mesafesi ilk sürümde kuş uçuşu (Haversine). Gerçek yol ağı kullanılmadığı raporda belirtilecek.

## 4. Açık kararlar (ekiple konuşulacak)
- ESP32 veriyi API'ye nasıl gönderecek: doğrudan HTTP POST mu, MQTT mi? (HTTP daha basit, MQTT afişteki IoT ağına daha uygun.)
- "Taşma" tanımı: öneri doluluk %100. Ekip karar verecek.
- Depo (toplama aracının çıkış noktası) konumu.
- Sanal kutuların koordinatları (kampüs içinde yaklaşık 8–10 nokta).

## 5. Teknik mimari
ESP32 + ultrasonik sensör (HC-SR04) → Wi-Fi → (MQTT broker veya doğrudan HTTP) → Python backend → SQLite → REST API → web/mobil panel.

Veritabanı:
- `kutu`: kutu_id, ad, tür, enlem, boylam, gercek (1/0)
- `olcum`: id, kutu_id, doluluk (0–100), zaman (sunucu kayıt anında yazar)

## 6. API yol haritası (afişe göre)
1. **Hazırlık:** proje klasörü, sanal ortam, FastAPI + uvicorn. Dosyalar: `db.py`, `main.py`, `simulator.py`, `rota.py`. Eşik sabiti (%70).
2. **Veritabanı:** `kutu` ve `olcum` tabloları, `kutu1` (gerçek) kaydı, depo konumu ayarı.
3. **Ölçüm alma (`POST /olcum`):** doluluk 0–100 kontrolü, kutu var mı kontrolü, zaman sunucuda yazılır.
4. **Gerçek zamanlı izleme:** `GET /kutular` (son ölçüm, konum, durum: toplanmalı/normal), `GET /uyarilar` (%70 üstü kutular).
5. **Sahte kutular ve simülatör:** 8–10 sanal kutu, simülatör doluluğu yavaş yavaş artırır, %100'e yaklaşınca toplandı sayıp düşürür, kutular farklı hızda dolar.
6. **Geçmiş ve analiz:** `GET /kutular/{id}/gecmis`, saatlik ve günlük ortalama doluluk uç noktaları.
7. **Rota (`GET /rota`):** depo + toplanmalı kutular, Haversine mesafe matrisi, önce en yakın komşu, sonra OR-Tools; çıktı: kutu sırası ve toplam mesafe. Sabit rota (tüm kutular) ile optimize rota karşılaştırması → rota verimliliği (≥ %30 hedefi).
8. **Rapor (`GET /rapor`):** ölçüm sayısı, toplanan kutu sayısı, rota mesafeleri, taşma oranı, sistem çalışma süresi. Çevresel/ekonomik hesabı diğer mühendisler yapacak, API rakam sağlayacak.
9. **Web/mobil hazırlığı:** CORS, ağdaki arkadaşlara erişim, `/docs` sayfasını paylaşma.
10. **Prototiple bağlama:** HTTP veya MQTT (açık karar), o zamana kadar simülatör.
11. **Test ve dokümantasyon:** `/docs` ile test, sınır senaryoları (hatalı doluluk, olmayan kutu, tam %70, ölçüm gelmeyen kutu), README, mimari şema.

Sıra: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11

## 7. Şu anki durum
- **Aşama 1 tamamlandı ve test edildi:** `venv` (Python 3.13), `fastapi` + `uvicorn` kuruldu (`requirements.txt`). Dosyalar: `ayarlar.py` (`ESIK = 70`), `main.py` (`GET /` → `{"durum": "çalışıyor"}`), `db.py` / `simulator.py` / `rota.py` (boş iskelet), `.gitignore` (`venv/`, `atik.db`, `__pycache__/`). `GET /` ve `/docs` 200 döndü. Git deposu kuruldu ve commitlendi.
- **Aşama 2 tamamlandı ve test edildi:** `ayarlar.py`'ye `DB_YOLU`, `DEPO_ENLEM`, `DEPO_BOYLAM` eklendi. `db.py`: `baglanti()` (foreign_keys açık) ve `tablolari_olustur()` (`kutu`, `olcum` tabloları + `kutu1` kaydı, tekrar çalışınca kayıt çoğalmaz). CHECK kısıtları: doluluk 0–100, gercek 0/1; `olcum.kutu_id` yabancı anahtar. `main.py` açılışta tabloları oluşturur. Depo ve `kutu1` koordinatları **geçici**, Oğuz haritada kontrol edecek.
- **Aşama 3 tamamlandı ve test edildi:** `POST /olcum` (gövde: `kutu_id`, `doluluk`) → 201 ve kaydedilen ölçüm. Pydantic ile doluluk 0–100 kontrolü (aralık dışı / sayı değil / eksik alan → 422), olmayan kutu → 404 "Kutu bulunamadı". `zaman` sunucu yazar (yerel saat, ISO, saniye); gövdede gelen `zaman` yok sayılır. `db.py`'ye `kutu_var_mi()` ve `olcum_ekle()` eklendi. Test ölçümleri silindi.
- Not: API doluluk yüzdesi alıyor; mesafe (cm) → yüzde dönüşümünü ESP32 tarafı yapacak (prototip ekibine iletilecek).
- **Aşama 4 tamamlandı ve test edildi:** `GET /kutular` (her kutu + son ölçümün `doluluk`/`zaman` + `durum`) ve `GET /uyarilar` (sadece "toplanmalı" kutular). Son ölçüm **zamana göre** bulunur, eşitlikte `id`'ye bakılır (simülatör geçmiş tarihli veri yazabilir). Bunun için `db.py`'ye `kutulari_son_olcumle_getir()` eklendi (ROW_NUMBER, LEFT JOIN). Durum hesabı tek yerde: yeni `durum.py` → `durum_hesapla()` (≥ `ESIK` → "toplanmalı", altı → "normal", ölçüm yok → "veri yok") ve `kutulari_durumla_getir()`. `/kutular`, `/uyarilar` ve ileride rota bunu kullanacak. Testler: ölçüm yok, %50, tam %70, çoklu ölçüm, geçmiş tarihli kayıt, aynı zamanlı kayıt. Hepsi geçti.
- Not: `zaman` ISO metni olarak sıralanıyor. Simülatör de aynı formatı (`YYYY-MM-DDTHH:MM:SS`) kullanmalı.
- `kutu1`'in 14 deneme ölçümü Oğuz'un isteğiyle silindi. `kutu1` şu an "veri yok" durumunda.
- **Aşama 5 tamamlandı ve test edildi.** Verilen kararlar:
  - 9 sanal kutu (`kutu2`–`kutu10`, "Sanal Kutu N", tür "genel", `gercek = 0`). Koordinatlar **GEÇİCİ**: depo çevresinde, kutular (kutu1 dahil) birbirinden 100–399 m uzakta.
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
- Sıradaki iş: Aşama 7 (rota: `GET /rota`, Haversine, en yakın komşu + OR-Tools, sabit rota karşılaştırması).

## 8. Benimle çalışma tercihlerim
- Türkçe, samimi konuş. Cevaplar kısa-orta uzunlukta olsun, çok uzun olmasın (ayrıntı istersem söylerim).
- Haritayı ve planı **sadece afişteki gereksinimlere göre** çıkar, kendi yorumunu ekleme. Afişte olmayan bir şey önereceksen bunu açıkça "öneri" diye belirt.
- **Ben istemeden kod yazma, dosya oluşturma veya komut çalıştırma.** Önce o adımda ne yapacağımızı açıkla, onay verince uygula.
- Adım adım ilerle: bir aşama bitip test edilmeden sonrakine geçme.
- Kurulum sorularını (Python sürümü, işletim sistemi vb.) gereksiz yere sorma.
- Her aşama bitip test edilince **sormadan** CLAUDE.md'deki "Şu anki durum" bölümünü güncelle ve o aşamayı commit'le.
