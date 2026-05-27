from __future__ import annotations
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from mufredat.db import get_session
from mufredat.models import Version, Module, Lesson, ContentItem, RunLog
from mufredat.agents import AnalysisAgent, ContentAgent, VersionAgent
from mufredat.diff import get_diff

router = APIRouter(prefix="/api")


@router.get("/status")
def status():
    db = get_session()
    try:
        versions = db.execute(select(func.count()).select_from(Version)).scalar()
        modules  = db.execute(select(func.count()).select_from(Module)).scalar()
        lessons  = db.execute(select(func.count()).select_from(Lesson)).scalar()
        content  = db.execute(select(func.count()).select_from(ContentItem)).scalar()
        last_run = db.execute(
            select(RunLog).order_by(RunLog.started_at.desc()).limit(1)
        ).scalar_one_or_none()
        return {
            "versions": versions,
            "modules": modules,
            "lessons": lessons,
            "content_items": content,
            "last_run": {
                "phase": last_run.phase,
                "status": last_run.status,
                "summary": last_run.summary,
            } if last_run else None,
        }
    finally:
        db.close()


@router.get("/curriculum")
def curriculum(version_tag: str = "v1"):
    db = get_session()
    try:
        version = db.execute(
            select(Version).where(Version.tag == version_tag)
        ).scalar_one_or_none()
        if not version:
            raise HTTPException(404, f"Versiyon bulunamadı: {version_tag}")
        modules = db.execute(
            select(Module).where(Module.version_id == version.id).order_by(Module.sequence)
        ).scalars().all()
        result = []
        for mod in modules:
            lessons = db.execute(
                select(Lesson).where(Lesson.module_id == mod.id).order_by(Lesson.sequence)
            ).scalars().all()
            result.append({
                "code": mod.code,
                "block": mod.block,
                "title": mod.title,
                "summary": mod.summary,
                "lessons": [{"code": l.code, "title": l.title, "summary": l.summary} for l in lessons],
            })
        return {"version": version_tag, "modules": result}
    finally:
        db.close()


@router.get("/runs")
def runs(limit: int = 20):
    db = get_session()
    try:
        rows = db.execute(
            select(RunLog).order_by(RunLog.started_at.desc()).limit(limit)
        ).scalars().all()
        return [
            {
                "id": r.id, "phase": r.phase, "status": r.status,
                "summary": r.summary,
                "started_at": str(r.started_at),
                "completed_at": str(r.completed_at) if r.completed_at else None,
            }
            for r in rows
        ]
    finally:
        db.close()


class RunRequest(BaseModel):
    phase: str  # analyze | generate | version
    kinds: list[str] | None = None  # content üretimi için: objective/activity/assessment


def _run_phase(phase: str, kinds: list[str] | None = None):
    db = get_session()
    try:
        if phase == "analyze":
            AnalysisAgent(db).run()
        elif phase == "generate":
            ContentAgent(db).run(kinds=kinds)
        elif phase == "version":
            VersionAgent(db).run()
    finally:
        db.close()


@router.post("/run")
def run_phase(req: RunRequest, background_tasks: BackgroundTasks):
    if req.phase not in ("analyze", "generate", "version"):
        raise HTTPException(400, "Geçersiz faz. Seçenekler: analyze, generate, version")
    background_tasks.add_task(_run_phase, req.phase, req.kinds)
    return {"status": "started", "phase": req.phase}


@router.get("/diff/{version_tag}")
def version_diff(version_tag: str):
    """Belirtilen versiyonun bir öncekiyle farkını döndürür."""
    db = get_session()
    try:
        ver = db.execute(select(Version).where(Version.tag == version_tag)).scalar_one_or_none()
        if not ver:
            raise HTTPException(404, f"Versiyon bulunamadı: {version_tag}")
        diff = get_diff(db, ver.id)
        if not diff:
            raise HTTPException(404, f"{version_tag} için diff kaydı yok (base versiyon veya henüz üretilmedi)")
        return diff
    finally:
        db.close()
