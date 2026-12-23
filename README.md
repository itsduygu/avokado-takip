#Avokado Fiyat Takibi

Birkaç marketin herkese açık ürün sayfasından adet avokado fiyatını günde bir kez okuyan, sonucu JSON dosyasında biriktiren ve bir grafik sayfasında gösteren proje.

Kişisel ve eğitim amaçlı bir çalışmadır. Anılan marketlerle bir bağlantısı yoktur.


## Nasıl çalışır?

1. `takip.py` her market için önce sitenin **`robots.txt`** kurallarını kontrol eder. Ürün sayfası yasaklıysa o marketi atlar.
2. Yasak yoksa ürün sayfasını bir kez açar ve fiyatı okur (`requests` + `BeautifulSoup`).
3. Sonucu tarihle birlikte `data/avokado.json` dosyasına ekler.
4. `index.html` bu JSON'u okuyup Chart.js ile çizgi grafik çizer.

Bir market bozulsa ya da erişimi kapatsa bile diğerleri çalışmaya devam eder.

## Takip edilen marketler

Şok | Fiyat sayfa içinde okunur |
Happy Center | Fiyat şubeye göre değişebilir |
Pekdemir | Denizli merkezli bölgesel zincir, fiyatlar adrese göre değişebilir |

## Neden bazı marketler yok?

Projenin bir amacı da sitelerin kurallarına saygı göstermek. Aşağıdaki marketler bu yüzden dahil edilmedi:

- **A101:** Python'dan gelen istekleri engelliyor (HTTP 403). Engeli aşmaya çalışmadım.
- **Migros:** Kullanım koşulları otomatik araçlarla sayfa okumayı yasaklıyor.


## Etik ve hukuki notlar

- Günde yalnızca bir kez, yalnızca fiyat bilgisi okunur. Görsel, açıklama metni ya da marka içeriği kopyalanmaz.
- Bir market talep ederse takipten çıkarılır.

## Kurulum

```bash
git clone https://github.com/itsduygu/avokado-takip.git
cd avokado-takip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python takip.py
```

Grafiği yerelde görmek için:

```bash
python3 -m http.server 8000
```

Sonra tarayıcıda `http://localhost:8000` adresini aç. Veri azsa adresin sonuna `#ornek` ekleyerek örnek veriyle görünümü deneyebilirsin.

## Dosyalar

```
avokado-takip/
├── takip.py           # robots.txt kontrolü, fiyat okuma, JSON'a kayıt
├── index.html         # Chart.js ile grafik sayfası
├── data/avokado.json  # tarih + market fiyatları
├── requirements.txt
└── README.md
```

## Kullanılan teknolojiler

Python (`requests`, `beautifulsoup4`), HTML/CSS/JavaScript, Chart.js
