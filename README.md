# 📚 Öğrenci ve Ödev Takip & Sınav Sistemi

FastAPI, SQLAlchemy ve Tailwind CSS kullanılarak geliştirilmiş; güvenlik, rol yönetimi ve girdi doğrulama özellikleri ile donatılmış modern bir eğitim takip ve ödev yönetim web uygulamasıdır.

## 🚀 Öne Çıkan Özellikler

- **Rol Tabanlı Yetkilendirme (RBAC):** Admin, Öğretmen ve Veli rolleri ile katı yetki kontrolü.
- **Güvenli Kimlik Doğrulama:** `bcrypt` ile şifrelerin güvenli bir şekilde hashlenerek saklanması.
- **Sıfır Hardcoded Sır (Environment Variables):** Hassas yönetici bilgileri `.env` dosyası üzerinden yönetilir; kod içinde asla düz metin şifre barındırmaz.
- **Güvenlik Başlıkları (Security Headers):** Clickjacking ve XSS saldırılarına karşı koruma katmanı (`X-Frame-Options`, `X-Content-Type-Options` vb.).
- **Girdi Doğrulama & Anlık Uyarılar:** Hatalı veya eksik veri girişlerinde kullanıcıyı bilgilendiren modern JavaScript/UI uyarıları.
- **Yanlış Soru Havuzu & Özel Test Üretimi:** Öğrencilerin yanlış yaptığı soruları tek havuzda toplayıp bunlardan özel testler oluşturabilme.

---

## 🛠️ Kullanılan Teknolojiler

- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy
- **Veritabanı:** SQLite
- **Şifreleme:** Bcrypt
- **Şablon Motoru:** Jinja2 Templates
- **Frontend & Tasarım:** Tailwind CSS

---

## Kurulum

```bash
git clone https://github.com/ebrudi/ogrenci-takip-sistemi.git
cd ogrenci-takip-sistemi
python -m venv .venv
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`

```bash
pip install -r requirements.txt
```

Çalıştırmadan önce `main.py` ve `database.py` içindeki ortam değişkenlerini inceleyip kendi `.env` dosyanızı oluşturun. Gizli bilgileri Git'e eklemeyin.

```bash
uvicorn main:app --reload
```

Yerel adres: http://127.0.0.1:8000

Bağımlılıkların kurulabilirliği ve güvenlik özellikleri güncel ortamda ayrıca doğrulanmalıdır.
