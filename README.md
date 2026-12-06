# Selçuk Üniversitesi Teknoloji Fakültesi — Açık Ders Notu & Kaynak Dayanışma Platformu

**Topluma Hizmet Uygulamaları** dersi kapsamında geliştirilmiş; öğrencilerin kayıt veya üyelik zorunluluğu olmadan anonim biçimde ders notu yükleyebildiği, tam sayfa PDF olarak inceleyebildiği, indirebildiği, puanlayabildiği ve eksik notlar için istek açabildiği ücretsiz, reklamsız ve açık kaynaklı akademik dayanışma platformudur.

---

## Temel Özellikler

- **Üyelik Gerektirmeyen Anonim Paylaşım:** Öğrenciler hesap açmadan Bologna müfredatından ders seçerek not yükleyebilir ve indirebilir.
- **Yalnızca PDF Standardı + Çoklu PDF (20 Dosyaya Kadar, Maks. 25 MB) & Toplu ZIP İndirme:** Platformda yalnızca `.pdf` belgeleri kabul edilir ve depolanır. Öğrenciler tek bir PDF yükleyebileceği gibi haftalık slaytlar/notlar için **tek seferde en fazla 20 PDF** (toplam maks. **25 MB**) yükleyebilir; birden fazla PDF içeren kaynaklar tek tıkla **ZIP arşivi** veya dosya dosya indirilebilir.
- **Sitede Tam PDF Okuyucu (PDF.js) & İlk Sayfa Küçük Resmi:** Notlar indirilmeden önce kartlarda ilk sayfa önizlemesi ve sayfa sayısı görünür; detay sayfasında ve önizleme modalında tüm sayfalar kaydırılabilir PDF okuyucuyla incelenir.
- **Bologna Ders Kataloğu & Aranabilir Ders Seçici:** Teknoloji Fakültesi bölümlerinin 1–4. sınıf Bologna müfredatıyla Türkçe karakter duyarsız anlık ders arama.
- **Kart Görünümü (4'lü Kompakt) + Liste Görünümü + Sayfalama:** Önizlemeli 4'lü kart ızgarası veya hızlı taranabilen kompakt liste görünümü arasında geçiş.
- **Anonim Not İstek Panosu (`/not-istekleri`):** Eksik notlar için istek açma, *"Ben de Arıyorum"* oylaması ve doğrudan isteğe bağlı not yükleme (admin onayladığında istek otomatik karşılandı işaretlenir).
- **Kapsamlı Yönetici Moderasyon Paneli (`/admin`):**
  - PDF içeriğinin tamamını indirmeden sitede inceleyip tek tıkla onaylama,
  - Yüklenen notların başlık, bölüm, ders kodu/adı, sınıf ve sınav türünü düzenleme,
  - Şikayet nedenlerini görüntüleme ve incelenen şikayetleri temizleme,
  - Yorum ve istek moderasyonu, CSRF ve brute-force giriş koruması.
- **SHA-256 Mükerrer Dosya Engeli:** Aynı PDF belgesinin sisteme tekrar tekrar yüklenmesini önler.
- **Aydınlık & Karanlık Tema:** Tercihi tarayıcıda saklayan gece çalışma dostu karanlık mod.

---

## Yerel Kurulum ve Çalıştırma

```bash
# 1. Sanal ortam oluşturun ve paketleri yükleyin
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt

# 2. İsteğe bağlı çevre değişkenlerini ayarlayın (.env.example referans alınabilir)
# Varsayılan yerel admin şifresi: selfsite (ADMIN_PASSWORD ile değiştirilebilir)

# 3. Veritabanını ve mevcut PDF meta verilerini hazırlayın
python init_db.py

# 4. Uygulamayı başlatın
python app.py
```

Tarayıcıda `http://127.0.0.1:5000` adresini açabilirsiniz.

### Testleri Çalıştırma

```bash
pytest -v
```

---

## Ücretsiz ve Kalıcı Canlıya Alma Rehberi (Render + Supabase)

Render'ın ücretsiz web servisinde yerel disk geçici olduğu için canlı ortamda yüklenen PDF'lerin ve veritabanının silinmemesi adına **Supabase (Ücretsiz PostgreSQL + Storage)** kullanılması önerilir:

1. **Supabase Projesi Oluşturma (`supabase.com`):**
   - Yeni bir ücretsiz proje oluşturun.
   - **Project Settings → Database → Connection string (URI / Transaction Pooler)** bağlantısını kopyalayın (`DATABASE_URL`).
   - **Storage → New Bucket** ile `notes` adında **Private** bir kova (bucket) oluşturun.
   - **Project Settings → API** bölümünden `Project URL` (`SUPABASE_URL`) ve `service_role` anahtarını (`SUPABASE_SERVICE_KEY`) alın.
2. **Render Web Servisi (`render.com`):**
   - GitHub reposunu bağlayın (`render.yaml` ayarları otomatik tanınır).
   - **Environment Variables** altına şu değerleri ekleyin:
     - `SECRET_KEY`: Rastgele güçlü bir anahtar
     - `ADMIN_PASSWORD`: Güçlü yönetici şifreniz
     - `DATABASE_URL`: Supabase PostgreSQL bağlantı adresiniz
     - `SUPABASE_URL`: `https://<proje-id>.supabase.co`
     - `SUPABASE_SERVICE_KEY`: Supabase `service_role` anahtarı
     - `SUPABASE_BUCKET`: `notes`
   - Deploy tamamlandığında `init_db.py` tabloları otomatik oluşturur ve hem veritabanı hem de yüklenen tüm PDF'ler kalıcı olarak saklanır.
