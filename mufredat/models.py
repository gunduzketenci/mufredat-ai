from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Version(Base):
    __tablename__ = "versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tag: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    score: Mapped[float | None] = mapped_column(nullable=True)
    is_base: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    modules: Mapped[list[Module]] = relationship(back_populates="version", cascade="all, delete-orphan")


class Module(Base):
    __tablename__ = "modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), index=True)
    code: Mapped[str] = mapped_column(String(16), index=True)
    block: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(128))
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sequence: Mapped[int] = mapped_column(Integer, default=0)

    version: Mapped[Version] = relationship(back_populates="modules")
    lessons: Mapped[list[Lesson]] = relationship(back_populates="module", cascade="all, delete-orphan")


class Lesson(Base):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id"), index=True)
    code: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(128))
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sequence: Mapped[int] = mapped_column(Integer, default=0)

    module: Mapped[Module] = relationship(back_populates="lessons")
    content_items: Mapped[list[ContentItem]] = relationship(back_populates="lesson", cascade="all, delete-orphan")


class ContentItem(Base):
    """Bir ders için üretilmiş içerik: aktivite, hedef veya değerlendirme."""

    __tablename__ = "content_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))         # activity | objective | assessment
    body: Mapped[str] = mapped_column(Text)
    bloom_level: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-6, sadece objective
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    lesson: Mapped[Lesson] = relationship(back_populates="content_items")


class VersionDiff(Base):
    """İki versiyon arasındaki yapısal fark kaydı."""

    __tablename__ = "version_diffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), index=True)
    to_version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"), unique=True, index=True)
    diff_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class RunLog(Base):
    """Pipeline çalıştırma geçmişi."""

    __tablename__ = "run_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    phase: Mapped[str] = mapped_column(String(32))   # analyze | generate | version
    status: Mapped[str] = mapped_column(String(16))  # running | completed | failed
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
