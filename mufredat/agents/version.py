from __future__ import annotations
import json
from sqlalchemy import select, func
from mufredat.models import Version, Module, Lesson, ContentItem
from mufredat.diff import store_diff
from .base import BaseAgent

SYSTEM = """Sen bir müfredat geliştirme uzmanısın.
Mevcut müfredatı analiz edip daha gelişmiş bir versiyon tasarla.
Her yeni versiyon öncekinden ölçülebilir biçimde daha iyi olmalı.
Yanıtını Türkçe, düz JSON olarak ver."""

SCORE_SYSTEM = """Sen bir eğitim kalite değerlendiricisisin.
Verilen müfredatı 0-100 arası puanla. Kriterler:
- Pedagojik ilerleyiş (30 puan)
- İçerik eksiksizliği (30 puan)
- Kavramsal derinlik (20 puan)
- Uygulama odaklılık (20 puan)
Yanıtını sadece {"score": <puan>, "rationale": "<kısa açıklama>"} formatında ver."""


class VersionAgent(BaseAgent):
    """Faz 3: Mevcut versiyondan daha gelişmiş yeni versiyon üretir."""

    phase = "version"

    def _score_version(self, version: Version) -> dict:
        modules = self._db.execute(
            select(Module).where(Module.version_id == version.id)
        ).scalars().all()

        total_lessons = sum(
            self._db.execute(
                select(func.count()).where(Lesson.module_id == mod.id)
            ).scalar() or 0
            for mod in modules
        )
        total_content = sum(
            self._db.execute(
                select(func.count()).where(
                    ContentItem.lesson_id.in_(
                        select(Lesson.id).where(Lesson.module_id == mod.id)
                    )
                )
            ).scalar() or 0
            for mod in modules
        )

        prompt = (
            f"Versiyon: {version.tag} — {version.title}\n"
            f"Modül sayısı: {len(modules)}\n"
            f"Toplam ders: {total_lessons}\n"
            f"Üretilmiş içerik: {total_content}\n"
            f"Modüller: {[m.title for m in modules]}"
        )
        try:
            result = self._llm.chat_json(SCORE_SYSTEM, prompt, max_tokens=256)
            return result
        except Exception:
            return {"score": None, "rationale": "Skorlama yapılamadı"}

    def run(self) -> dict:
        log = self._log_start()
        try:
            base = self._db.execute(
                select(Version).where(Version.is_base == True)
            ).scalar_one_or_none()
            if not base:
                raise ValueError("Temel versiyon (is_base=True) bulunamadı.")

            modules = self._db.execute(
                select(Module).where(Module.version_id == base.id).order_by(Module.sequence)
            ).scalars().all()

            current_structure = []
            for mod in modules:
                lessons = self._db.execute(
                    select(Lesson).where(Lesson.module_id == mod.id).order_by(Lesson.sequence)
                ).scalars().all()
                current_structure.append({
                    "code": mod.code,
                    "block": mod.block,
                    "title": mod.title,
                    "summary": mod.summary,
                    "lessons": [{"code": l.code, "title": l.title} for l in lessons],
                })

            # Mevcut versiyonların sayısını bul
            version_count = self._db.execute(select(func.count()).select_from(Version)).scalar() or 0
            new_tag = f"v{version_count + 1}"

            prompt = (
                f"Mevcut müfredat yapısı:\n{json.dumps(current_structure, ensure_ascii=False, indent=2)}\n\n"
                "Bu müfredatı daha gelişmiş hale getir:\n"
                "1. Zayıf modülleri güçlendir veya böl\n"
                "2. Eksik bağlantıları kur\n"
                "3. Pedagojik sırayı optimize et\n\n"
                'Yanıtını şu formatta ver: {"title": "...", "description": "...", '
                '"improvements": ["...", "..."], "modules": [{"code": "...", "block": "...", '
                '"title": "...", "summary": "...", "lessons": [{"code": "...", "title": "..."}]}]}'
            )

            result = self._llm.chat_json(SYSTEM, prompt, max_tokens=4096)

            new_version = Version(
                tag=new_tag,
                title=result.get("title", f"Gelişmiş Versiyon ({new_tag})"),
                description=result.get("description", ""),
                is_base=False,
            )
            self._db.add(new_version)
            self._db.flush()

            for i, mod_data in enumerate(result.get("modules", [])):
                mod = Module(
                    version_id=new_version.id,
                    code=mod_data.get("code", f"M{i+1}"),
                    block=mod_data.get("block", ""),
                    title=mod_data.get("title", ""),
                    summary=mod_data.get("summary", ""),
                    sequence=i,
                )
                self._db.add(mod)
                self._db.flush()
                for j, les_data in enumerate(mod_data.get("lessons", [])):
                    self._db.add(Lesson(
                        module_id=mod.id,
                        code=les_data.get("code", f"{mod.code}_{j}"),
                        title=les_data.get("title", ""),
                        sequence=j,
                    ))

            self._db.commit()

            # Yeni versiyonu skorla
            score_result = self._score_version(new_version)
            if score_result.get("score") is not None:
                new_version.score = float(score_result["score"])
                new_version.description = (
                    f"{new_version.description}\n\nPuan: {score_result['score']}/100 — {score_result.get('rationale', '')}"
                ).strip()
                self._db.commit()

            # Önceki versiyonla diff hesapla ve kaydet
            prev_version = self._db.execute(
                select(Version)
                .where(Version.id != new_version.id)
                .order_by(Version.created_at.desc())
                .limit(1)
            ).scalar_one_or_none()
            if prev_version:
                store_diff(self._db, prev_version, new_version)

            improvements = result.get("improvements", [])
            summary = f"{new_tag} versiyonu oluşturuldu. Skor: {score_result.get('score', '-')}/100. İyileştirmeler: {len(improvements)}"
            self._log_done(log, summary)
            return {
                "status": "completed",
                "version": new_tag,
                "score": score_result.get("score"),
                "improvements": improvements,
                "summary": summary,
            }

        except Exception as exc:
            self._db.rollback()
            self._log_fail(log, str(exc))
            return {"status": "failed", "error": str(exc)}
