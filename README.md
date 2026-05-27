<div align="center">

# Müfredat.ai

**Herhangi bir konuyu yapılandırılmış, pedagojik olarak tutarlı bir eğitim setine dönüştüren açık kaynak yapay zeka motoru.**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![SQLite](https://img.shields.io/badge/SQLite-yerel%20DB-003B57?logo=sqlite&logoColor=white)](https://sqlite.org)
[![License: MIT](https://img.shields.io/badge/Lisans-MIT-yellow)](LICENSE)

[Özellikler](#özellikler) · [Nasıl Çalışır](#nasıl-çalışır) · [Kurulum](#kurulum) · [Kullanım](#kullanım) · [API](#api-referansı) · [Katkı](#katkı)

</div>

---

## Nedir?

Müfredat.ai, **Curriculum Intelligence Engine** — müfredat zekası motorudur.

Konu ne olursa olsun: sinema yazarlığı, yazılım geliştirme, tıp eğitimi, hukuk hazırlık... Müfredat.ai içeriği alır, analiz eder, pedagojik boşlukları bulur ve yapılandırılmış bir eğitim seti üretir. Her yeni versiyon, bir öncekiyle **skor karşılaştırmasıyla** kıyaslanır — sistem kendini geliştirdikçe neden daha iyi olduğunu gösterir.

```
Herhangi bir Müfredat Yapısı
        ↓
   [ Analiz Ajanı ]          Pedagojik boşlukları tespit et
        ↓
   [ İçerik Ajanı ]          Kazanım · Aktivite · Değerlendirme üret
        ↓                    Her kazanımı Bloom Taksonomisi ile etiketle
   [ Versiyon Ajanı ]        Geliştirilmiş yeni versiyon üret
        ↓                    0-100 pedagojik skor + önceki versiyonla diff
      Sonuç                  Yapılandırılmış, skorlanmış, izlenebilir müfredat
```

---

## Özellikler

### Üç Fazlı Pipeline

| Faz | Ne Yapar | Çıktı |
|-----|----------|-------|
| `analyze` | Modülleri ve dersleri tarar, eksik içerikleri bulur | Boşluk raporu |
| `generate` | Her ders için LLM ile içerik üretir | Kazanım · Aktivite · Değerlendirme |
| `version` | Mevcut müfredatı LLM'e gönderir, iyileştirilmiş yeni versiyon alır | Yeni versiyon + skor |

### Bloom Taksonomisi Otomatik Etiketleme

Üretilen her öğrenme hedefi, Bloom'un Yenilenmiş Bilişsel Taksonomisi'ne (Anderson & Krathwohl, 2001) göre otomatik sınıflandırılır:

| Düzey | Ad | Örnek Eylem Fiilleri |
|-------|----|---------------------|
| D1 | Hatırla | tanımla, listele, belirt |
| D2 | Anla | açıkla, özetle, betimle |
| D3 | Uygula | uygula, kullan, çöz |
| D4 | Analiz Et | analiz et, karşılaştır, farklılaştır |
| D5 | Değerlendir | değerlendir, eleştir, gerekçelendir |
| D6 | Yarat | tasarla, geliştir, sentezle |

Modül sayfasında her hedefin yanında renkli rozet gösterilir. Modül genelinde dağılım çubuğu — kaç hedef hangi düzeyde — pedagojik dengeyi tek bakışta ortaya koyar.

### Versiyon Diff Görünümü

Her yeni versiyon, bir öncekiyle karşılaştırılır:

```
v1 → v2   (+12 puan: 66 → 78)

  +12 skor   +2 modül   +6 ders

  + M8  Storyboard Teknikleri   [yeni modül]
  ~ M3  "Karakter" → "Karakter İnşası"   [başlık güncellendi]

  Bloom Değişimi:
    D3 Uygula      +3   (uygulama hedefleri arttı)
    D6 Yarat       +2   (yaratıcı hedefler arttı)
    D1 Hatırla     -2   (ezber azaldı)
```

### Pluggable LLM Zinciri

```python
Groq (llama-3.3-70b-versatile)   # Ücretsiz tier mevcut
    ↓ anahtar yoksa
Gemini (gemini-2.0-flash)         # Google AI Studio ücretsiz tier
    ↓ anahtar yoksa
Mock                              # API anahtarı gerektirmez — pipeline'ı test eder
```

API anahtarı olmadan **Mock LLM** ile sistem tam olarak çalışır; pipeline mantığını, DB yapısını ve arayüzü test edebilirsiniz. Gerçek içerik üretimi için Groq veya Gemini anahtarı `.env` dosyasına eklemeniz yeterli.

### Diğer Özellikler

- **Domain-agnostik** — herhangi bir konu için çalışır; örnek veri sinema yazarlığı müfredatıdır
- **Sıfır yapılandırma** — SQLite, dosya sistemi, ek servis gerektirmez
- **HTMX arayüzü** — React/Vue/Angular bağımlılığı yok; sunucu taraflı render
- **REST API** — tüm işlemler JSON endpoint'leri üzerinden de erişilebilir
- **Kendi müfredatını getir** — `data/sample_curriculum.json` formatında herhangi bir konu

---

## Nasıl Çalışır?

### Veri Modeli

```
Version (müfredat versiyonu)
  └── Module  (blok içindeki modül: M1, M2...)
        └── Lesson  (ders: M1A, M1B...)
              └── ContentItem  (içerik: objective | activity | assessment)
                    └── bloom_level  (1-6, sadece objective için)

VersionDiff  (iki versiyon arasındaki yapısal fark)
RunLog       (pipeline çalışma geçmişi)
```

### Akış

```
scripts/seed.py
    → JSON müfredatı DB'ye yükle (Version + Module + Lesson)

POST /api/run {"phase": "analyze"}
    → AnalysisAgent: eksik ContentItem'ları bul, LLM'e boşluk analizi sor
    → RunLog'a kaydet

POST /api/run {"phase": "generate"}
    → ContentAgent: her eksik ContentItem için LLM'e prompt gönder
    → Bloom tagger: üretilen objective'i D1-D6 ile etiketle
    → DB'ye kaydet

POST /api/run {"phase": "version"}
    → VersionAgent: mevcut yapıyı LLM'e gönder, geliştirilmiş versiyon al
    → Yeni Version + Module + Lesson oluştur
    → LLM'den 0-100 pedagojik skor al
    → Önceki versiyonla diff hesapla → VersionDiff tablosuna kaydet
```

---

## Kurulum

### Gereksinimler

- Python 3.11 veya 3.12 (3.13+ desteklenmez)
- pip

**Python 3.11 kurulumu (pyenv ile — önerilir):**

```bash
# pyenv kur (macOS)
brew install pyenv

# Linux
curl https://pyenv.run | bash

# Python 3.11 kur ve aktif et
pyenv install 3.11.9
pyenv local 3.11.9
python --version  # Python 3.11.9 görmeli
```

**Doğrudan indirme:** [python.org/downloads](https://www.python.org/downloads/release/python-3119/) → Python 3.11.x seçin.

### Kurulum Adımları

```bash
# 1. Repoyu klonla
git clone https://github.com/KULLANICI_ADINIZ/mufredat-ai.git
cd mufredat-ai

# 2. Sanal ortam oluştur
python3.11 -m venv .venv
source .venv/bin/activate          # macOS/Linux
# .venv\Scripts\activate           # Windows

# 3. Bağımlılıkları yükle
pip install -e .

# 4. Ortam dosyasını oluştur (opsiyonel — anahtar olmadan Mock çalışır)
cp .env.example .env

# 5. Müfredatı yükle  ← ZORUNLU, atlamayın
python scripts/seed.py
# [OK] Versiyon 'v1' yüklendi: 7 modül.

# 6. Uygulamayı başlat
uvicorn mufredat.app:app --reload --port 8011

# 7. Tarayıcıda aç
open http://localhost:8011          # macOS
# xdg-open http://localhost:8011   # Linux
```

### LLM Anahtarı Ekleme (isteğe bağlı)

API anahtarı olmadan sistem çalışır ama üretilen içerik anlamsız placeholder metinlerdir. Gerçek içerik için:

**Groq (önerilir — ücretsiz tier çok cömert):**
```bash
# https://console.groq.com adresinden anahtar alın
echo "MUFREDAT_GROQ_API_KEY=gsk_..." >> .env
```

**Google Gemini:**
```bash
# https://aistudio.google.com adresinden anahtar alın
echo "MUFREDAT_GEMINI_API_KEY=AIza..." >> .env
```

Anahtarı ekledikten sonra uygulamayı yeniden başlatın. Sistem otomatik olarak Groq → Gemini → Mock zincirini dener.

---

## Kullanım

### Pipeline'ı Çalıştırma

**Arayüzden:** Dashboard'daki butonları kullanın.

**Terminal'den:**
```bash
# Boşluk analizi
python scripts/run_phase.py analyze

# İçerik üretimi (kazanım + aktivite + değerlendirme)
python scripts/run_phase.py generate

# Yalnızca belirli türler
python scripts/run_phase.py generate --kinds objective

# Geliştirilmiş yeni versiyon üret
python scripts/run_phase.py version
```

**API'den:**
```bash
curl -X POST http://localhost:8011/api/run \
  -H "Content-Type: application/json" \
  -d '{"phase": "analyze"}'
```

### Kendi Müfredatını Yükleme

`data/sample_curriculum.json` formatını taklit edin:

```json
{
  "version": { "tag": "v1", "title": "Kurs Adı", "is_base": true },
  "blocks": [
    {
      "title": "Blok A — Temel",
      "modules": [
        {
          "code": "M1", "title": "Modül Adı",
          "summary": "Modül açıklaması.",
          "lessons": [
            { "code": "M1A", "title": "Ders Adı", "summary": "Ders açıklaması." }
          ]
        }
      ]
    }
  ]
}
```

Ardından:
```bash
python scripts/seed.py data/benim_mufredatim.json
```

---

## API Referansı

| Method | Yol | Açıklama |
|--------|-----|----------|
| `GET` | `/` | Dashboard (HTML) |
| `GET` | `/modules` | Modül listesi (HTML) |
| `GET` | `/modules/{code}` | Modül detayı + Bloom dağılımı (HTML) |
| `GET` | `/versions` | Versiyon geçmişi + diff paneli (HTML) |
| `GET` | `/api/status` | Sistem durumu (JSON) |
| `GET` | `/api/curriculum?version_tag=v1` | Tam müfredat yapısı (JSON) |
| `GET` | `/api/runs?limit=20` | Pipeline çalışma geçmişi (JSON) |
| `GET` | `/api/diff/{version_tag}` | Versiyon diff verisi (JSON) |
| `POST` | `/api/run` | Pipeline fazı başlat (JSON) |

**`POST /api/run` gövdesi:**
```json
{ "phase": "analyze" }
{ "phase": "generate", "kinds": ["objective", "activity", "assessment"] }
{ "phase": "version" }
```

**Swagger UI:** `http://localhost:8011/api/docs`

---

## Dizin Yapısı

```
mufredat-ai/
├── mufredat/                   # Ana Python paketi
│   ├── agents/
│   │   ├── analysis.py         # Faz 1: boşluk tespiti
│   │   ├── content.py          # Faz 2: içerik üretimi + Bloom etiketleme
│   │   └── version.py          # Faz 3: versiyon üretimi + skorlama + diff
│   ├── llm/
│   │   └── client.py           # Groq → Gemini → Mock zinciri
│   ├── templates/              # Jinja2 HTML şablonları (HTMX)
│   ├── app.py                  # FastAPI giriş noktası
│   ├── bloom.py                # Bloom Taksonomisi tagger (D1-D6)
│   ├── config.py               # pydantic-settings yapılandırması
│   ├── db.py                   # SQLAlchemy engine + migration
│   ├── diff.py                 # Versiyon diff hesaplayıcı
│   └── models.py               # ORM modelleri (6 tablo)
├── data/
│   └── sample_curriculum.json  # Örnek: Senaryo Mimarlığı Sertifika Programı
├── scripts/
│   ├── seed.py                 # JSON müfredatı DB'ye yükle
│   └── run_phase.py            # CLI pipeline tetikleyici
├── .env.example                # Ortam değişkenleri şablonu
├── pyproject.toml
└── LICENSE                     # MIT
```

---

## Örnek Müfredat

Repo, **Senaryo Mimarlığı Sertifika Programı** örnek müfredatıyla gelir. Bu veri, sistemin ne yapabileceğini göstermek için tasarlanmıştır — Müfredat.ai yalnızca sinema için değil, herhangi bir konu için çalışır.

| Blok | Modüller |
|------|----------|
| Blok A — Zemin | M1 Sinema Dili · M2 Hikaye Mimarisi · M3 Karakter İnşası |
| Blok B — Üretim | M4 Sahne Yazımı · M5 Format ve Yapı |
| Blok C — İleri | M6 Dizi Yazarlığı · M7 Final Projesi |

7 modül · 25 ders · 3 içerik türü (kazanım, aktivite, değerlendirme)

---

## Gereksinimler

```
Python       3.11 veya 3.12
fastapi      >= 0.115
uvicorn      >= 0.30
sqlalchemy   >= 2.0
jinja2       >= 3.1
httpx        >= 0.27
pydantic-settings >= 2.0
```

LLM entegrasyonu için isteğe bağlı:
```bash
pip install -e ".[groq]"    # Groq
pip install -e ".[gemini]"  # Google Gemini
```

---

## Katkı

1. Repoyu fork edin
2. Feature branch açın: `git checkout -b feat/ozellik-adi`
3. Değişikliklerinizi commit edin
4. Pull request gönderin

Kod standartları: PEP 8, type hint'ler, SQLAlchemy 2.0 `Mapped[]` sözdizimi.

---

## Lisans

[MIT](LICENSE) — özgürce kullanın, değiştirin, dağıtın.
