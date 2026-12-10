# ⛽ Yakıt ve Şarj Atlası

Türkiye'deki **16.997 akaryakıt ve elektrikli araç şarj istasyonunu** (**8.461 akaryakıt**, **8.536 şarj noktası**) canlı konumuna, gidiş yönüne ve güzergâhına göre listeleyen tek sayfalık web uygulaması. Yolda giderken "bana en yakın istasyon hangisi, hangisi önümde, yolumda hızlı şarj veya LPG var mı?" sorularının cevabını verir.

**Canlı site:** https://cisey.github.io/akaryakit-istasyonlari/

## Ne yapar?

- **Canlı konum takibi:** Konumun sürekli izlenir, liste ilerledikçe kendini günceller.
- **📍 Yakın:** İstasyonları mesafeye göre, en yakından başlayarak sıralar.
- **🧭 Önümde:** Gittiğin yönü algılar, sadece önünde kalan istasyonları gösterir. Yön, yaklaşık 30 metre ilerleyince bulunur.
- **🛣️ Güzergâh (yol üstü radar):** Nereye gideceğini yaz, yolun ±1/2/3 km'sindeki istasyonları sırayla ve "kaç km ileride" bilgisiyle listeler. Yolun sağında mı solunda mı olduğunu da yazar. Marka veya özellik seçersen (örneğin sadece LPG veya DC hızlı şarj), o özelliğin 60 km'den uzun süre bulunmadığı yerleri ⚠️ ile uyarır. Konum açıksa geçtiğin istasyonlar listeden düşer.
- **🔍 Keşfet:** Konumdan bağımsız arama. İl ve ilçe seç, istasyon adı/il/ilçe/marka yaz; marka ve özellik filtreleriyle birlikte çalışır. Seçime uyan LPG / şarj / market / yıkama sayısını gösterir. Harita görünümü istasyonları kümeleyerek (yakınlaştırdıkça açılır) tüm Türkiye'yi gösterir.
- **📚 81 İl & 900 İlçe Sayfaları (`rehberler/`):** Üst soldaki **☰** açılır menüsünden tüm illere ve ilçelere özel sabit sayfalara doğrudan ulaşabilir, il/ilçe bazında yakıt & şarj istasyonlarını filtreleyip haritada görebilirsin.
- **Yön oku:** Her istasyonun yanındaki ok, istasyonun sana göre nerede kaldığını gösterir (önünde, sağında, solunda, arkanda).
- **Tahmini varış:** Hızın 10 km/s'in üzerindeyse istasyona kaç dakikada varacağını yazar.
- **Yol tarifi:** Tek dokunuşla Google Haritalar'da navigasyon başlatır.
- **⚡ Şarj istasyonları:** Akaryakıt istasyonlarının yanında 170 şarj ağının (ZES, Eşarj, Trugo, WAT, Voltrun…) **8.536 şarj noktası** da yer alır. Filtrelerdeki "⛽ Akaryakıt / ⚡ Şarj istasyonları / Hepsi" seçimiyle hangisini görmek istediğini seçersin (varsayılan akaryakıt; şarj verisi yalnızca ihtiyaç duyulduğunda lazy-load ile indirilir). Şarj noktalarının **6.864'ünde (%80+)** **DC hızlı (3.875)** / **AC (3.804)** soket tipi, **5.392'sinde** kW güç bilgisi ve varsa ağın ücret sayfasına bağlantı görünür. Seçtiğin şarj ağı bir sonraki açılışta hatırlanır. **Not:** AC/DC ve kW bilgileri operatör ve konum eşleştirmesiyle derlendiği için tahmini olabilir; yola çıkmadan operatörün uygulamasından teyit et.
- **Filtreler:** Marka, LPG, ⚡ şarj, 🛒 market, 🚿 yıkama, DC hızlı, AC ve mesafe (2 km'den "Tümü"ne). Seçimlerin sonraki açılışta hatırlanır.
- **Harita görünümü:** İstasyonları marka renkleriyle haritada gösterir. Haritadan bir nokta seçerek o bölgenin çevresine de bakabilirsin.
- **Çevrimdışı çalışır ve ana ekrana eklenir (PWA):** Açılışta yalnızca aktif türün verisi indirilir ve önbelleğe alınır; şarj listesini açtığında veya uygulamayı kurduğunda o da telefonda saklanır. İnternet çekmeyen yerde de konumuna en yakın istasyonlar listelenir. Sayfanın üstündeki "📲 Ana ekrana ekle" düğmesiyle uygulama gibi kurulur.
- **Açık / koyu tema.**

## Kapsanan markalar

Akaryakıt: Opet, Petrol Ofisi, Shell, TotalEnergies, Aytemiz, Alpet, Sunpet, M Oil, TPPD, Kadoil — **8.461 istasyon**.

Şarj: 170 şarj ağı (ZES, Eşarj, Trugo, WAT, Voltrun, Sharz.net, Astor ve diğerleri) — **8.536 şarj noktası** (**Toplam 16.997 istasyon**).

## Nasıl kullanılır?

1. Siteyi aç, **"📍 Canlı Konumumu Kullan"** düğmesine dokun.
2. Tarayıcı konum izni isterse **izin ver**.
3. Liste otomatik gelir. Yol tarifi için istasyonun yanındaki **"Yol tarifi"** düğmesine dokun.
4. Marka veya özellik seçmek için **"⚙️ Filtreler"** düğmesini kullan.

Konum izni vermek istemezsen **"🗺️ Haritadan Nokta Seç"** ile haritada bir yere dokunarak da bakabilirsin.

> 💡 En doğru sonuç telefondadır. Bilgisayar tarayıcıları konumu Wi-Fi üzerinden tahmin eder, bu yüzden yaklaşık bir nokta verir ve "Önümde" modu çalışmaz (hareket algılanamaz).

## Dosyalar

| Dosya | Açıklama |
|---|---|
| `index.html` | Uygulamanın kendisi. Açılışta varsayılan olarak yalnızca `istasyonlar_yakit.json` dosyasını okur; şarj seçildiğinde `istasyonlar_sarj.json` dosyasını isteğe bağlı (lazy-load) yükler. |
| `istasyonlar_yakit.json` | 8.461 akaryakıt istasyonunun listesi (~1,1 MB ham / ~211 KB gzip). |
| `istasyonlar_sarj.json` | 170 ağdaki 8.536 elektrikli şarj noktasının listesi; DC/AC, kW ve tarife bağlantısı içerir (~1,6 MB ham / ~249 KB gzip). |
| `sw.js`, `manifest.webmanifest`, `icon-*.png` | Çevrimdışı çalışma ve ana ekrana ekleme için gerekli PWA dosyaları. |
| `hakkinda.html` | Uygulama içi açıklama sayfası. |
| `rehberler/` | 81 il ve 900 ilçe için bağımsız akaryakıt & şarj sayfası, il/ilçe dizini (`index.html`), `dizin.json`, ortak `rehber.css` ve `rehber.js`. |
| `rehber_uret.py` | `istasyonlar_yakit.json` ve `istasyonlar_sarj.json` verisinden `rehberler/`, `sitemap.xml` ve `robots.txt` dosyalarını üreten betik. |
| `temizle_ilce.py` | İl/ilçe adlarını resmi listeye göre normalize eden, boş il/ilçeleri en yakın istasyonlardan tamamlayan ve tekrar/hatalı kayıtları temizleyen veri hazırlama betiği. |
| `LICENSE` | MIT açık kaynak lisansı. |

## Gizlilik

Konum bilgin yalnızca kendi tarayıcında işlenir, hiçbir sunucuya gönderilmez ve kaydedilmez. Tarayıcıda sadece tema, seçili marka/ağ ve mesafe tercihin saklanır.

## Bilinen sınırlar

- **Şarj verisi kısmen eksik olabilir.** Şarj noktalarının ~%80'inde DC/AC soket tipi ve ~%63'ünde güç (kW) bilgisi mevcuttur; kalan kayıtlarda bu alanlar kaynak veride yer almamaktadır.
- **Fiyat bilgisi yok.** Veride anlık akaryakıt/şarj birim fiyatı bulunmadığı için sıralama konuma göre yapılır (şarj istasyonlarında operatör tarife sayfasına bağlantı verilir).
- **Veri sabittir.** Yeni açılan veya kapanan istasyonlar otomatik yansımaz. Veriyi güncellemek için `istasyonlar_yakit.json` veya `istasyonlar_sarj.json` dosyasını değiştirmen yeterli, `index.html`'e dokunmak gerekmez.
- **Çalışma saatleri yok.** İstasyonun açık olup olmadığı bilinmez.
- **Çevrimdışıyken harita karoları gelmez.** Liste çalışır, harita görünümünde zemin görüntüsü olmaz (nokta ve istasyonlar yine de görünür).
- **Güzergâh için internet gerekir.** Yol çizgisi OSRM, yer arama OpenStreetMap Nominatim servisinden alınır.
- **İlk açılış internet ister.** Liste telefona ilk açılışta indirilir.
- Konum özelliği sadece güvenli bağlantıda (`https`) çalışır; GitHub Pages bunu sağlar.

## Teknik not ve Lisans

Tek dosyalık, bağımlılıksız bir HTML/JavaScript uygulamasıdır. Harita için [Leaflet](https://leafletjs.com/) ve [OpenStreetMap](https://www.openstreetmap.org/) kullanılır. Mesafeler kuş uçuşu (haversine) hesaplanır. Proje [MIT Lisansı](LICENSE) ile lisanslanmıştır.
