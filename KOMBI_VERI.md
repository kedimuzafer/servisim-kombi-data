# Kombi Hata Kodları Veritabanı

## Genel Bilgi

| | |
|---|---|
| **Versiyon** | 1.0.0 (VERSION dosyasına bak) |
| **Toplam Marka** | 46 |
| **Toplam Model** | 310 |
| **Toplam Arıza Kodu** | 1634 |
| **Kaynak** | Üretici servis kılavuzları (ManualsLib, resmi servis siteleri) |
| **Son Güncelleme** | 2026-03-26 |

## Klasör Yapısı

```
kombi-hata-kodlari/
├── VERSION                          ← Versiyon numarası (ör: 1.0.0)
├── index.json                       ← Tüm markaların listesi
├── search-index.json                ← 1634 arıza kodu, arama için flat liste
├── KOMBI_VERI.md                    ← Bu doküman, context + yapılacaklar
├── markalar/
│   ├── index.json                   ← slug → logo dosyası eşleşmesi
│   ├── airfel.png
│   ├── alarko.png
│   └── ...  (45 logo, 200x200 PNG)
├── kombiler/
│   ├── airfel/
│   │   ├── index.json               ← Airfel model listesi
│   │   ├── dialog.json              ← Model detay + arıza kodları
│   │   └── ...
│   ├── baymak/   (29 model)
│   ├── demirdokum/  (23 model)
│   └── ...  (45 marka toplamda)
└── teknik-bilgiler/
    └── teknik-bilgiler/
        ├── kombi-gaz-basinc-degerleri.json
        ├── demirdokum-atron-oda-termostati-parametre.json
        └── ...
```

## Veri Formatı

### search-index.json (arama için)
```json
[
  {
    "marka": "AIRFEL",
    "model": "Dialog",
    "marka_slug": "airfel",
    "model_slug": "dialog",
    "kod": "E1",
    "aciklama": "Alev kesintisi sorunu"
  }
]
```

### kombiler/{marka}/{model}.json (detay)
```json
{
  "marka": "AIRFEL",
  "model": "Dialog",
  "slug": "dialog",
  "ariza_kodu_sayisi": 6,
  "ariza_kodlari": [
    { "kod": "E1", "aciklama": "Alev kesintisi sorunu" }
  ],
  "ham_icerik": "Airfel Dialog E1 Arıza Kodu : Alev kesintisi sorunu..."
}
```

## Versiyonlama

- `VERSION` dosyasındaki numara değiştiğinde veri güncellenmiş demektir
- GitHub'da bu dosyayı izleyerek güncelleme algılanabilir
- Uygulama başlangıçta GitHub'daki VERSION'ı kendi VERSION'ı ile karşılaştırır
- Farklıysa yeni `search-index.json` indirilir

### Güncelleme Akışı (yapılacak)
```
GitHub VERSION değişti
        ↓
App VERSION kontrolü yapar (startup veya arka plan)
        ↓
Farklıysa → search-index.json indir
        ↓
Local storage / SQLite güncelle
        ↓
Kullanıcıya bildir (opsiyonel)
```

## Yapılacaklar (Sıradaki Adımlar)

### 1. Veri Kalitesi
- [ ] Parser'ı gözden geçir — bazı modellerde kod parse edilemeyebilir
- [ ] `ham_icerik` alanından parse edilemeyen kayıtları manuel kontrol et
- [ ] Eksik modeller var mı kontrol et (yeni markalar çıkabilir)
- [ ] Şofbenler kategorisini ayrıca ele al (kombi ile karışmasın)

### Missing / Eksik Görseller
- [ ] `sofbenler` için kategori görseli veya fallback logo kararı ver
- [ ] `teknik-bilgiler` için kategori görseli veya fallback logo kararı ver
- [ ] `markalar/index.json` içinde bulunan ama ana marka listesinde yer almayan `blyss` ve `emko` logolarının kullanılacağı yeri netleştir
- [ ] Şofbenler altındaki hala eksik özel marka/model görsellerini araştır: `armoni`, `dias`, `gold-therm`, `opex`, `sunfire-micro`

### Bulunan / Eşlenen Görseller
- [x] `termoteknik` logosu resmi kaynaktan eklendi (`termoteknik.com`)
- [x] `daxom` logosu resmi kaynaktan eklendi (`daxom.com`)
- [x] `berussa` logosu resmi kaynaktan eklendi (`berussaisi.com.tr`)
- [x] `ECA` varyasyonları (`eca-22-hs-11`, `eca-phoenix`, `eca-hgw-11`) mevcut `e-c-a` logosuna aliaslandı
- [x] Şofbenler altındaki açık marka eşleşmeleri aliaslandı: `arcelik-*`, `ariston-next-sft-14`, `baymak-bh11-bh13`, `beko-*`, `warmhaus-aquwa`, `daxom-yogusmali`, `berussa-*`

### 2. App Entegrasyonu
- [ ] `search-index.json` app'e nasıl yüklenecek kararlaştır (bundle mı, runtime download mı)
- [ ] Marka/model dropdown search UI yap
- [ ] Hata kodu arama: kullanıcı "E1" veya "alev" yazınca filtrele
- [ ] Marka → Model → Kodlar hiyerarşik navigasyon

### 3. Versiyonlama Sistemi
- [ ] GitHub raw URL'den VERSION oku (her app açılışında)
- [ ] Versiyon farklıysa arka planda search-index.json güncelle
- [ ] Güncelleme scripti yaz (yeni veri geldiğinde klasörü yeniden oluşturur)

### 4. İleride
- [ ] Yeni marka/model eklendiğinde otomatik scrape pipeline
- [ ] Arıza kodu → muhtemel yedek parça eşleştirmesi (ServisimApp entegrasyonu)
- [ ] Teknisyen yorumları / çözüm notları ekleme özelliği

## Bu Oturumda Tamamlananlar

- `markalar/` klasörü oluşturuldu ve temiz dosya isimleriyle logo seti hazırlandı.
- Tüm logolar `200x200` PNG formatında normalize edildi.
- `markalar/index.json` eklendi; logo seçimi için `slug -> dosya adı` map'i hazırlandı.
- Ana veri yapısı teyit edildi: `VERSION`, `index.json`, `search-index.json`, `kombiler/`, `teknik-bilgiler/`.
- `search-index.json` içinde toplam `1634` arıza kodu bulunuyor.
- Resmi kaynak taraması sonrası `termoteknik`, `daxom` ve `berussa` logoları eklendi; `ECA` varyasyonları ve bazı şofben model slug'ları mevcut marka logolarına aliaslandı.
- Hala logosuz bırakılan kategoriler: `sofbenler`, `teknik-bilgiler` (ikisi de kategori, marka değil).
- Hala doğrulanamayan özel adlar: `armoni`, `dias`, `gold-therm`, `opex`, `sunfire-micro`.
- Yetim logo/slug notu devam ediyor: `blyss` ve `emko` ana veri ağacında aktif karşılık bulmuyor.

## GitHub Raw URL'leri

```
VERSION:
https://raw.githubusercontent.com/{owner}/{repo}/main/kombi-hata-kodlari/VERSION

search-index.json:
https://raw.githubusercontent.com/{owner}/{repo}/main/kombi-hata-kodlari/search-index.json

Marka index:
https://raw.githubusercontent.com/{owner}/{repo}/main/kombi-hata-kodlari/index.json
```

> ⚠️ `{owner}` ve `{repo}` bilgilerini repo push edildikten sonra güncelle.
