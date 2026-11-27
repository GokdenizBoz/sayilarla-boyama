# CLAUDE.md

Bu dosya, bu klasörde çalışırken Claude'un uyacağı kuralları içerir.

## Proje
- Python projesi: "Sayılarla Boyama", pygame ile yazılmış zentangle tarzı sayılarla boyama oyunu.
- Dağıtım: `tools/build.ps1` ile PyInstaller exe + Inno Setup kurulum dosyası; GitHub Releases'te yayınlanır.
- Ortam: Windows 11, PowerShell.

## İletişim
- Yanıtlar Türkçe, kısa ve öz olsun. Uzun açıklama yapma, doğrudan işi yap.
- Kod, değişken/fonksiyon adları, yorumlar ve commit mesajları İngilizce.

## Python kuralları
- Python 3.12+ kullan.
- Sanal ortam: `.venv` (`python -m venv .venv`, etkinleştirme: `.venv\Scripts\Activate.ps1`).
- Bağımlılıkları `requirements.txt` dosyasında tut.
- PEP 8'e uy; fonksiyon imzalarında type hint kullan.
- Gizli bilgileri (API anahtarı, şifre) koda yazma; `.env` dosyasında tut ve `.env`'i asla commit'leme.

## Testler
- Yazılan her yeni fonksiyon/özellik için `pytest` ile test ekle.
- Testler `tests/` klasöründe, dosya adları `test_*.py`.
- Testleri çalıştır: `python -m pytest`
- İşi bitmiş saymadan önce testlerin geçtiğini doğrula.

## Klasör yapısı
- `src/` — uygulama kodu
- `tests/` — testler
