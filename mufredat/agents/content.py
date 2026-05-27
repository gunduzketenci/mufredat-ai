from __future__ import annotations
from sqlalchemy import select
from mufredat.models import Lesson, ContentItem
from mufredat.bloom import tag_level
from .base import BaseAgent

SYSTEM = """Sen bir müfredat içerik yazarısın.
Verilen ders için istenilen içerik türünü Türkçe olarak üret.
Kısa, net ve uygulanabilir ol."""

PROMPTS = {
    "objective": (
        "Ders: {title}\nÖzet: {summary}\n\n"
        "Bu ders için 3 ölçülebilir öğrenme hedefi yaz. "
        "Her hedef 'Öğrenci ... yapabilecek' formatında olsun."
    ),
    "activity": (
        "Ders: {title}\nÖzet: {summary}\n\n"
        "Bu ders için 2 pratik aktivite tasarla. "
        "Her aktivite için başlık, süre ve adımları belirt."
    ),
    "assessment": (
        "Ders: {title}\nÖzet: {summary}\n\n"
        "Bu ders için 1 değerlendirme görevi yaz. "
        "Görev, teslim kriterleri ve değerlendirme ölçütlerini içersin."
    ),
}


class ContentAgent(BaseAgent):
    """Faz 2: Her ders için aktivite, hedef ve değerlendirme üretir."""

    phase = "generate"

    def run(self, kinds: list[str] | None = None) -> dict:
        log = self._log_start()
        kinds = kinds or ["objective", "activity", "assessment"]
        try:
            lessons = self._db.execute(select(Lesson)).scalars().all()
            created = 0
            for lesson in lessons:
                existing_kinds = {
                    i.kind for i in self._db.execute(
                        select(ContentItem).where(ContentItem.lesson_id == lesson.id)
                    ).scalars().all()
                }
                for kind in kinds:
                    if kind in existing_kinds:
                        continue
                    prompt = PROMPTS[kind].format(
                        title=lesson.title,
                        summary=lesson.summary or lesson.title,
                    )
                    body = self._llm.chat(SYSTEM, prompt, max_tokens=512)
                    bloom = tag_level(body) if kind == "objective" else None
                    self._db.add(ContentItem(
                        lesson_id=lesson.id,
                        kind=kind,
                        body=body,
                        bloom_level=bloom,
                    ))
                    created += 1

            self._db.commit()
            summary = f"{len(lessons)} ders işlendi, {created} içerik üretildi."
            self._log_done(log, summary)
            return {"status": "completed", "summary": summary, "created": created}

        except Exception as exc:
            self._db.rollback()
            self._log_fail(log, str(exc))
            return {"status": "failed", "error": str(exc)}