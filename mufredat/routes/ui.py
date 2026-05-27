from __future__ import annotations
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path
from sqlalchemy import select, func
from mufredat.db import get_session
from mufredat.models import Version, Module, Lesson, ContentItem, RunLog
from mufredat.diff import get_diff

templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))
router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    db = get_session()
    try:
        versions = db.execute(select(Version).order_by(Version.created_at)).scalars().all()
        stats = {
            "versions": db.execute(select(func.count()).select_from(Version)).scalar(),
            "modules":  db.execute(select(func.count()).select_from(Module)).scalar(),
            "lessons":  db.execute(select(func.count()).select_from(Lesson)).scalar(),
            "content":  db.execute(select(func.count()).select_from(ContentItem)).scalar(),
        }
        recent_runs = db.execute(
            select(RunLog).order_by(RunLog.started_at.desc()).limit(5)
        ).scalars().all()
        return templates.TemplateResponse(request, "dashboard.html", {
            "stats": stats,
            "versions": versions,
            "recent_runs": recent_runs,
        })
    finally:
        db.close()


@router.get("/modules", response_class=HTMLResponse)
def modules(request: Request, version: str = "v1"):
    db = get_session()
    try:
        ver = db.execute(select(Version).where(Version.tag == version)).scalar_one_or_none()
        mods = []
        if ver:
            mods = db.execute(
                select(Module).where(Module.version_id == ver.id).order_by(Module.sequence)
            ).scalars().all()
        all_versions = db.execute(select(Version).order_by(Version.created_at)).scalars().all()
        return templates.TemplateResponse(request, "modules.html", {
            "modules": mods,
            "current_version": version,
            "versions": all_versions,
        })
    finally:
        db.close()


@router.get("/modules/{code}", response_class=HTMLResponse)
def module_detail(request: Request, code: str, version: str = "v1"):
    db = get_session()
    try:
        ver = db.execute(select(Version).where(Version.tag == version)).scalar_one_or_none()
        if not ver:
            return HTMLResponse("Versiyon bulunamadı", status_code=404)
        mod = db.execute(
            select(Module).where(Module.version_id == ver.id, Module.code == code)
        ).scalar_one_or_none()
        if not mod:
            return HTMLResponse("Modül bulunamadı", status_code=404)
        lessons = db.execute(
            select(Lesson).where(Lesson.module_id == mod.id).order_by(Lesson.sequence)
        ).scalars().all()
        lesson_data = []
        for les in lessons:
            items = db.execute(
                select(ContentItem).where(ContentItem.lesson_id == les.id)
            ).scalars().all()
            lesson_data.append({"lesson": les, "items": {i.kind: i.body for i in items}})
        return templates.TemplateResponse(request, "module.html", {
            "module": mod,
            "lesson_data": lesson_data,
            "version": version,
        })
    finally:
        db.close()


@router.get("/versions", response_class=HTMLResponse)
def versions(request: Request):
    db = get_session()
    try:
        all_versions = db.execute(
            select(Version).order_by(Version.created_at.desc())
        ).scalars().all()
        diffs = {v.id: get_diff(db, v.id) for v in all_versions}
        return templates.TemplateResponse(request, "versions.html", {
            "versions": all_versions,
            "diffs": diffs,
        })
    finally:
        db.close()
