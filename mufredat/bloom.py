"""
Bloom Taksonomisi — 2001 Güncellenmiş Bilişsel Düzeyler
(Anderson & Krathwohl)

Türkçe öğrenme hedeflerindeki eylem fiillerini tarar ve
hedefin hangi bilişsel düzeyde olduğunu belirler.
"""
from __future__ import annotations

LEVEL_NAMES: dict[int, str] = {
    1: "Hatırla",
    2: "Anla",
    3: "Uygula",
    4: "Analiz Et",
    5: "Değerlendir",
    6: "Yarat",
}

# CSS sınıfı için renk ataması (base.html badge sınıflarıyla uyumlu)
LEVEL_STYLES: dict[int, str] = {
    1: "badge-idle",
    2: "badge-accent",
    3: "badge-ok",
    4: "badge-warn",
    5: "badge-warn",
    6: "badge-accent",
}

# Türkçe eylem fiilleri — her düzey için anahtar kelimeler
# Daha uzun/spesifik ifadeler üstte (kısa olanların yanlış eşleşmesini önler)
# Türkçe çekim nedeniyle tek-kelime kökleri kullan.
# "analiz et" → "analiz" (analiz edebilir, analiz eder vb.)
# "organize et" → "organize"
# Çok-heceli tek kelime fiiller kök olarak alt-dizi eşleşmesiyle çalışır:
# "tasarla" ⊂ "tasarlayabilecek" ✓
_VERBS: dict[int, list[str]] = {
    6: [
        "tasarla", "yarat", "oluştur", "geliştir",
        "planla", "formüle", "sentezle", "birleştir",
        "inşa et", "yazabilecek", "üret",
    ],
    5: [
        "değerlendir", "eleştir", "savun", "yargıla",
        "gerekçelendir", "tartış", "önceliklendir",
        "sorgula", "ölç", "destekle",
    ],
    4: [
        "analiz", "karşılaştır", "farklılaştır", "organize",
        "parçala", "ayırt", "sınıflandır",
        "incele", "ilişkilendir", "atfet",
    ],
    3: [
        "uygula", "kullan", "göster", "çöz", "hesapla",
        "yürüt", "gerçekleştir", "dene", "yapılandır",
        "hazırla", "dramatize", "yorumla",
    ],
    2: [
        "açıkla", "özetle", "betimle",
        "örnekle", "genişlet", "tahmin",
        "ifade et", "anlamlandır", "kategorize",
    ],
    1: [
        "tanımla", "listele", "söyle",
        "belirt", "adlandır", "tekrar",
        "hatırla", "bul", "say",
    ],
}


def tag_level(text: str) -> int | None:
    """
    Türkçe öğrenme hedefi metnindeki eylem fiilini tarar,
    en yüksek eşleşen Bloom düzeyini döndürür.
    Hiç eşleşme yoksa None döner.
    """
    text_lower = text.lower()
    # Yüksek düzeyden başla — daha spesifik eşleşmeler önce yakalanır
    for level in range(6, 0, -1):
        for verb in _VERBS[level]:
            if verb in text_lower:
                return level
    return None


def distribution(objectives: list[str]) -> dict[int, int]:
    """
    Öğrenme hedefi metinleri listesinden Bloom dağılımı üretir.
    Anahtarlar 1-6 arası düzeyler, değerler hedef sayısı.
    Etiketlenemeyen hedefler 0 anahtarıyla döner.
    """
    dist: dict[int, int] = {i: 0 for i in range(0, 7)}
    for obj in objectives:
        level = tag_level(obj)
        dist[level if level else 0] += 1
    return {k: v for k, v in dist.items() if v > 0}
