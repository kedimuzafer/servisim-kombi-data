# Servisim Kombi Hata Kodlari

Public veri deposu. Servisim uygulamasinin kombi ariza kodlari, marka logolari ve teknik bilgi setleri buradan yayinlanir.

## Dagitim

- Kaynak repo: `https://github.com/kedimuzafer/servisim-kombi-data`
- CDN tabani: `https://cdn.jsdelivr.net/gh/kedimuzafer/servisim-kombi-data@main/`

## Ana Dosyalar

- `VERSION`: veri seti surumu
- `manifest.json`: guncel dosya listesi, boyutlar, hashler ve CDN URL'leri
- `index.json`: ust katalog
- `search-index.json`: arama icin duz indeks
- `markalar/index.json`: slug -> logo dosyasi

## Ornek URL'ler

- `https://cdn.jsdelivr.net/gh/kedimuzafer/servisim-kombi-data@main/VERSION`
- `https://cdn.jsdelivr.net/gh/kedimuzafer/servisim-kombi-data@main/manifest.json`
- `https://cdn.jsdelivr.net/gh/kedimuzafer/servisim-kombi-data@main/search-index.json`

## Guncelleme Akisi

1. Veri degisikliginden sonra `VERSION` guncellenir.
2. `python3 scripts/generate_manifest.py --owner kedimuzafer --repo servisim-kombi-data --ref main` calistirilir.
3. Degisiklikler commit edilip GitHub'a push edilir.
4. Uygulama acilista `manifest.json` veya `VERSION` kontrol ederek yeni veriyi indirir.
