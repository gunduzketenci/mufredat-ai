# Müfredat.ai

**AI-destekli müfredat analiz ve içerik üretim platformu.**

Sinema yazarlığı eğitim programları için tasarlanmış, kendi kendini geliştiren ajan ekosistemi. Müfredatı analiz eder, içerik üretir ve her yeni versiyonunu bir öncekiyle kıyaslayarak puanlar.

---

## Özellikler

- **3 Fazlı Pipeline**: `analyze → generate → version`
- **Öz-Evrim**: Her yeni müfredat versiyonu 0-100 arası puanlanır; gelişim takip edilir
- **Pluggable LLM**: Groq (Llama 3.3 70B) → Gemini → Mock zinciri
- **Minimal UI**: HTMX + Jinja2 arayüzü, dış JS framework bağımlılığı yok
- **SQLite**: Sıfır konfigürasyonlu yerel veritabanı

---

## Hızlı Başlangıç

```bash
# 1. Kurulum
pip install -e .

# 2. Ortam dosyası (opsiyonel — LLM anahtarı olmadan Mock çalışır)
cp .env.example .env

# 3. Müfredatı yükle
python scripts/seed.py

# 4. API'yi başlat
uvicorn mufredat.app:app --reload --port 8011

# 5. Tarayıcıda aç
open http://localhost:8011
```

### LLM Entegrasyonu (opsiyonel)

```bash
# Groq ile
pip install -e ".[groq]"
# .env içine: MUFREDAT_GROQ_API_KEY=gsk_...

# Gemini ile
pip install -e ".[gemini]"
# .env içine: MUFREDAT_GEMINI_API_KEY=AIza...
```

---

## Pipeline Kullanımı

```bash
# Boşluk analizi
python scripts/run_phase.py analyze

# İçerik üretimi (kazanım + aktivite + değerlendirme)
python scripts/run_phase.py generate

# Yeni müfredat versiyonu üret
python scripts/run_phase.py version

# API üzerinden (HTMX butonları veya curl)
curl -X POST http://localhost:8011/api/run \
  -H "Content-Type: application/json" \
  -d '{"phase": "analyze"}'
```

---

## Dizin Yapısı

```
mufredat-ai/
├── mufredat/               # Ana Python paketi
│   ├── agents/             # AnalysisAgent, ContentAgent, VersionAgent
│   ├── llm/                # LLM istemcisi (Groq / Gemini / Mock)
│   ├── routes/             # FastAPI router'ları (ui + api)
│   ├── templates/          # Jinja2 HTML şablonları
│   ├── app.py              # FastAPI uygulama giriş noktası
│   ├── config.py           # Ayarlar (pydantic-settings)
│   ├── db.py               # SQLAlchemy oturumu
│   └── models.py           # ORM modelleri
├── data/
│   └── sample_curriculum.json   # Örnek Senaryo Mimarlığı müfredatı
├── scripts/
│   ├── seed.py             # DB'ye müfredat yükle
│   └── run_phase.py        # CLI pipeline tetikleyici
└── pyproject.toml
```

---

## Kurs İçeriği (Örnek)

Repo, **Senaryo Mimarlığı Sertifika Programı** örnek müfredatıyla gelir:

| Blok | Modüller |
|------|----------|
| Blok A — Zemin | M1 Sinema Dili, M2 Hikaye Mimarisi, M3 Karakter İnşası |
| Blok B — Üretim | M4 Sahne Yazımı, M5 Format ve Yapı |
| Blok C — İleri | M6 Dizi Yazarlığı, M7 Final Projesi |

Kendi müfredatınızı `data/sample_curriculum.json` formatında oluşturup `seed.py` ile yükleyebilirsiniz.

---

## API Endpoint'leri

| Method | Yol | Açıklama |
|--------|-----|----------|
| `GET` | `/` | Dashboard |
| `GET` | `/modules` | Modül listesi |
| `GET` | `/modules/{code}` | Modül detayı |
| `GET` | `/versions` | Versiyon geçmişi |
| `GET` | `/api/status` | Sistem durumu (JSON) |
| `GET` | `/api/curriculum` | Tam müfredat (JSON) |
| `GET` | `/api/runs` | Çalışma geçmişi (JSON) |
| `POST` | `/api/run` | Pipeline tetikle |

---

## Gereksinimler

- Python 3.11+
- Bağımlılıklar: `fastapi`, `uvicorn`, `sqlalchemy`, `jinja2`, `pydantic-settings`, `httpx`

---

## Lisans

MIT — bkz. [LICENSE](LICENSE)
