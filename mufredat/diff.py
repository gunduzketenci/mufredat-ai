from __future__ import annotations
import json
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from mufredat.models import Version, Module, Lesson, ContentItem, VersionDiff


def _bloom_distribution(db: Session, version_id: int) -> dict[str, int]:
    """Bir versiyonun tüm 'objective' içeriklerinin Bloom dağılımını döndürür."""
    mods = db.execute(
        select(Module).where(Module.version_id == version_id)
    ).scalars().all()
    dist: dict[str, int] = {}
    for mod in mods:
        lesson_ids = [
            row[0] for row in db.execute(
                select(Lesson.id).where(Lesson.module_id == mod.id)
            ).all()
        ]
        if not lesson_ids:
            continue
        items = db.execute(
            select(ContentItem).where(
                ContentItem.lesson_id.in_(lesson_ids),
                ContentItem.kind == "objective",
            )
        ).scalars().all()
        for item in items:
            key = str(item.bloom_level) if item.bloom_level else "0"
            dist[key] = dist.get(key, 0) + 1
    return dist


def compute_diff(db: Session, old_ver: Version, new_ver: Version) -> dict:
    """İki versiyon arasındaki yapısal ve pedagojik farkı hesaplar."""

    def get_mods(ver_id: int) -> dict[str, Module]:
        return {
            m.code: m
            for m in db.execute(
                select(Module).where(Module.version_id == ver_id)
            ).scalars().all()
        }

    def lesson_count(mod: Module) -> int:
        return db.execute(
            select(func.count()).select_from(Lesson).where(Lesson.module_id == mod.id)
        ).scalar() or 0

    old_mods = get_mods(old_ver.id)
    new_mods = get_mods(new_ver.id)

    old_codes = set(old_mods)
    new_codes = set(new_mods)

    added   = sorted(new_codes - old_codes)
    removed = sorted(old_codes - new_codes)

    changed = []
    for code in sorted(old_codes & new_codes):
        om, nm = old_mods[code], new_mods[code]
        if om.title != nm.title:
            changed.append({"code": code, "old_title": om.title, "new_title": nm.title})

    old_total = sum(lesson_count(m) for m in old_mods.values())
    new_total = sum(lesson_count(m) for m in new_mods.values())

    score_delta = None
    if old_ver.score is not None and new_ver.score is not None:
        score_delta = round(new_ver.score - old_ver.score, 1)

    old_bloom = _bloom_distribution(db, old_ver.id)
    new_bloom = _bloom_distribution(db, new_ver.id)

    # Bloom delta: her düzey için sayı farkı
    all_bloom_keys = sorted(set(old_bloom) | set(new_bloom), key=lambda x: int(x))
    bloom_delta = {
        k: (new_bloom.get(k, 0) - old_bloom.get(k, 0))
        for k in all_bloom_keys
        if new_bloom.get(k, 0) - old_bloom.get(k, 0) != 0
    }

    return {
        "from_tag": old_ver.tag,
        "to_tag":   new_ver.tag,
        "score_old": old_ver.score,
        "score_new": new_ver.score,
        "score_delta": score_delta,
        "modules_old":   len(old_mods),
        "modules_new":   len(new_mods),
        "modules_delta": len(new_mods) - len(old_mods),
        "lessons_old":   old_total,
        "lessons_new":   new_total,
        "lessons_delta": new_total - old_total,
        "added_modules":   [{"code": c, "title": new_mods[c].title} for c in added],
        "removed_modules": [{"code": c, "title": old_mods[c].title} for c in removed],
        "changed_modules": changed,
        "bloom_old":   old_bloom,
        "bloom_new":   new_bloom,
        "bloom_delta": bloom_delta,
    }


def store_diff(db: Session, old_ver: Version, new_ver: Version) -> VersionDiff:
    """Diff hesaplayıp DB'ye yazar. Zaten varsa günceller."""
    diff = compute_diff(db, old_ver, new_ver)
    existing = db.execute(
        select(VersionDiff).where(VersionDiff.to_version_id == new_ver.id)
    ).scalar_one_or_none()
    if existing:
        existing.diff_json = json.dumps(diff, ensure_ascii=False)
        db.commit()
        return existing
    entry = VersionDiff(
        from_version_id=old_ver.id,
        to_version_id=new_ver.id,
        diff_json=json.dumps(diff, ensure_ascii=False),
    )
    db.add(entry)
    db.commit()
    return entry


def get_diff(db: Session, to_version_id: int) -> dict | None:
    """Verilen versiyonun diff kaydını döndürür."""
    entry = db.execute(
        select(VersionDiff).where(VersionDiff.to_version_id == to_version_id)
    ).scalar_one_or_none()
    return json.loads(entry.diff_json) if entry else None
