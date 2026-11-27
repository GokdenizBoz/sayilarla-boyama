# Sayılarla Boyama

Zentangle tarzı resimleri sayılarla boyadığın, sakin bir Windows oyunu.
*A calm, zentangle-style paint-by-number game for Windows.*

![Bitmiş resimlerden örnekler](docs/gallery.png)

## İndir ve oyna

Python ya da başka bir şey kurmana gerek yok.

1. **[Releases sayfasından](../../releases/latest)** son sürümü indir:
   - `SayilarlaBoyama-Setup-x.y.z.exe` — kurulum dosyası (önerilen). Yönetici izni istemez, masaüstüne kısayol ekler, Denetim Masası'ndan kaldırılabilir.
   - `SayilarlaBoyama-x.y.z-portable.zip` — kurulum istemeyen sürüm: zip'i aç, `SayilarlaBoyama.exe`'yi çalıştır.
2. Windows "Windows kişisel bilgisayarınızı korudu" uyarısı gösterirse **Ek bilgi → Yine de çalıştır**'a tıkla. Uygulama imzalı olmadığı için bu uyarı çıkar.

Gereksinim: Windows 10/11, 64 bit.

## Nasıl oynanır

- Aşağıdan bir renk seç: o renkle boyanacak bölgeler griye döner.
- Bölgeye tıkla ya da basılı tutup **sürükleyerek** birden çok bölgeyi boya.
- **Fare tekerleği** yakınlaştırır, **sağ tık / sürükleme** kaydırır.
- **Bul (H)** en zor bulunan bölgeyi gösterir, **Ctrl+Z** geri alır, **1–9** renk seçer, **F11** tam ekran.
- Resim bitince boyanışını **tekrar izleyebilir** ya da **4K PNG** olarak kaydedebilirsin (`Resimler › Sayılarla Boyama`).

![Boyama ekranı](docs/play.png)

## Neler var

- 6 kategoride 27 resim: manzaralar, sakin mekanlar, hayvanlar, çiçekler, mandalalar, desenler — her biri 350–1000 bölge.
- **Yeni üret:** her tıklamada yepyeni bir mandala ya da desen.
- **Resimlerim:** kendi fotoğraflarını `Belgeler\Sayılarla Boyama\Resimlerim` klasörüne koy; desenli bir boyamaya dönüşür.
- **Bugün** sekmesi (günün resmi, yarım kalanlar) ve **Galeri** (bitirdiklerin).
- Her yakınlaştırmada keskin çizgiler, kâğıt dokusu, dolma animasyonu, sakin arka plan müziği ve sesler (hepsi kodla üretilir).
- Ayarlar: ses seviyeleri, vurgu rengi, numara boyutu, renk körlüğü için renk simgeleri.

İlerlemen otomatik kaydedilir (`%LOCALAPPDATA%\SayilarlaBoyama`).

## Geliştiriciler için

Python 3.12+ gerekir.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python main.py          # oyunu çalıştır
python -m pytest        # testler
.\tools\build.ps1       # exe + zip + kurulum dosyası (dist/)
```

Kurulum dosyası için [Inno Setup 6](https://jrsoftware.org/isinfo.php) gerekir; yoksa betik sadece zip üretir.

Kod yapısı (`src/zenpaint/`):

| Dosya | Görev |
| --- | --- |
| `tangle.py` | Zentangle desen motoru (şeritler, pullar, petekler, sarmallar…) |
| `scenes/` | Hazır resimler ve rastgele üreticiler |
| `puzzle.py` | Resmi numaralı bölgelere ayırma, önbellek biçimi |
| `raster.py` | Her yakınlaştırmada keskin çizim ve 4K dışa aktarma |
| `session.py` | Boyama, geri alma, ipucu mantığı |
| `audio.py` | Sentezlenen müzik ve sesler |
| `game.py`, `menu.py`, `play.py`, `ui.py` | Pygame arayüzü |

## Lisans

[MIT](LICENSE)
