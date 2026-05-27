#!/usr/bin/env python3
"""
Müfredat.ai — Seed Script
data/sample_curriculum.json dosyasını DB'ye yükler.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mufredat.db import init_db, get_session
from mufredat.models import Version, Module, Lesson
from sqlalchemy import select


def seed(json_path: Path | None = None):
    json_path = json_path or ROOT / "data" / "sample_curriculum.json"
    if not json_path.exists():
        print(f"[HATA] Dosya bulunamadı: {json_path}")
        sys.exit(1)

    data = json.loads(json_path.read_text(encoding="utf-8"))
    init_db()
    db = get_session()

    try:
        ver_meta = data["version"]
        existing = db.execute(
            select(Version).where(Version.tag == ver_meta["tag"])
        ).scalar_one_or_none()

        if existing:
            print(f"[ATLA] Versiyon '{ver_meta['tag']}' zaten mevcut.")
            return

        version = Version(
            tag=ver_meta["tag"],
            title=ver_meta["title"],
            is_base=ver_meta.get("is_base", True),
        )
        db.add(version)
        db.flush()

        mod_seq = 0
        for block in data["blocks"]:
            block_title = block["title"]
            for mod_data in block["modules"]:
                mod_seq += 1
                module = Module(
                    version_id=version.id,
                    code=mod_data["code"],
                    block=block_title,
                    title=mod_data["title"],
                    summary=mod_data.get("summary", ""),
                    sequence=mod_seq,
                )
                db.add(module)
                db.flush()

                for les_seq, les_data in enumerate(mod_data.get("lessons", []), start=1):
                    lesson = Lesson(
                        module_id=module.id,
                        code=les_data["code"],
                        title=les_data["title"],
                        summary=les_data.get("summary", ""),
                        sequence=les_seq,
                    )
                    db.add(lesson)

        db.commit()
        print(f"[OK] Versiyon '{ver_meta['tag']}' yüklendi: {mod_seq} modül.")

    except Exception as e:
        db.rollback()
        print(f"[HATA] {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    seed(path)
