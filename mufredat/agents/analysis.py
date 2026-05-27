from __future__ import annotations
from sqlalchemy import select
from mufredat.models import Module, Lesson, ContentItem
from .base import BaseAgent

SYSTEM = """Sen bir müfredat analisti ve eğitim tasarımcısısın.
Verilen modülü inceleyerek eksik içerik alanlarını ve pedagojik boşlukları tespit et.
Yanıtını Türkçe ver."""


class AnalysisAgent(BaseAgent):
    """Faz 1: Modüllerin içerik boşluklarını tespit eder."""

    phase = "analyze"

    def run(self) -> dict:
        log = self._log_start()
        try:
            modules = self._db.execute(select(Module)).scalars().all()
            results = []
            for mod in modules:
                lessons = self._db.execute(
                    select(Lesson).where(Lesson.module_id == mod.id)
                ).scalars().all()

                missing = []
                for lesson in lessons:
                    items = self._db.execute(
                        select(ContentItem).where(ContentItem.lesson_id == lesson.id)
                    ).scalars().all()
                    kinds = {i.kind for i in items}
                    for kind in ("objective", "activity", "assessment"):
                        if kind not in kinds:
                            missing.append({"lesson": lesson.code, "missing": kind})

                prompt = (
                    f"Modül: {mod.title}\nÖzet: {mod.summary or '-'}\n"
                    f"Ders sayısı: {len(lessons)}\n"
                    f"Eksik içerik: {missing}\n\n"
                    "Bu modülün pedagojik boşluklarını ve öncelikli geliştirilmesi "
                    "gereken alanları listele. Her madde için 1-2 cümle."
                )
                analysis = self._llm.chat(SYSTEM, prompt, max_tokens=512)
                results.append({
                    "module": mod.code,
                    "title": mod.title,
                    "missing_items": len(missing),
                    "analysis": analysis,
                })

            summary = f"{len(modules)} modül analiz edildi, toplam {sum(r['missing_items'] for r in results)} eksik içerik tespit edildi."
            self._log_done(log, summary)
            return {"status": "completed", "summary": summary, "results": results}

        except Exception as exc:
            self._log_fail(log, str(exc))
            return {"status": "failed", "error": str(exc)}
