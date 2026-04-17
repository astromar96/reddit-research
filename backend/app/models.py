from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Research(Base):
    __tablename__ = "research"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic: Mapped[str] = mapped_column(String(500))
    subreddits: Mapped[list[str]] = mapped_column(JSON, default=list)
    keywords: Mapped[list[str]] = mapped_column(JSON, default=list)
    usernames: Mapped[list[str]] = mapped_column(JSON, default=list)
    sort: Mapped[str] = mapped_column(String(16), default="top")
    max_posts_per_source: Mapped[int] = mapped_column(Integer, default=50)
    max_comments_per_post: Mapped[int] = mapped_column(Integer, default=20)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    posts: Mapped[list["Post"]] = relationship(back_populates="research", cascade="all, delete-orphan")
    comments: Mapped[list["Comment"]] = relationship(back_populates="research", cascade="all, delete-orphan")
    jobs: Mapped[list["ScrapeJob"]] = relationship(back_populates="research", cascade="all, delete-orphan")
    syntheses: Mapped[list["Synthesis"]] = relationship(back_populates="research", cascade="all, delete-orphan")


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (UniqueConstraint("research_id", "reddit_id", name="uq_post_research_reddit"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    research_id: Mapped[int] = mapped_column(ForeignKey("research.id", ondelete="CASCADE"), index=True)
    reddit_id: Mapped[str] = mapped_column(String(32), index=True)
    subreddit: Mapped[str] = mapped_column(String(128), index=True)
    title: Mapped[str] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text, default="")
    author: Mapped[str] = mapped_column(String(128), default="")
    score: Mapped[int] = mapped_column(Integer, default=0)
    url: Mapped[str] = mapped_column(String(1024), default="")
    permalink: Mapped[str] = mapped_column(String(1024), default="")
    created_utc: Mapped[float] = mapped_column(default=0.0)
    source: Mapped[str] = mapped_column(String(32), default="subreddit")
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    research: Mapped[Research] = relationship(back_populates="posts")
    comments: Mapped[list["Comment"]] = relationship(back_populates="post", cascade="all, delete-orphan")


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (UniqueConstraint("research_id", "reddit_id", name="uq_comment_research_reddit"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    research_id: Mapped[int] = mapped_column(ForeignKey("research.id", ondelete="CASCADE"), index=True)
    post_id: Mapped[int | None] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), nullable=True, index=True)
    reddit_id: Mapped[str] = mapped_column(String(32), index=True)
    body: Mapped[str] = mapped_column(Text, default="")
    author: Mapped[str] = mapped_column(String(128), default="")
    score: Mapped[int] = mapped_column(Integer, default=0)
    parent_id: Mapped[str] = mapped_column(String(32), default="")
    permalink: Mapped[str] = mapped_column(String(1024), default="")
    created_utc: Mapped[float] = mapped_column(default=0.0)

    research: Mapped[Research] = relationship(back_populates="comments")
    post: Mapped["Post | None"] = relationship(back_populates="comments")


class ScrapeJob(Base):
    __tablename__ = "scrape_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    research_id: Mapped[int] = mapped_column(ForeignKey("research.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="queued")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    items_fetched: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str] = mapped_column(Text, default="")

    research: Mapped[Research] = relationship(back_populates="jobs")


class Synthesis(Base):
    __tablename__ = "syntheses"

    id: Mapped[int] = mapped_column(primary_key=True)
    research_id: Mapped[int] = mapped_column(ForeignKey("research.id", ondelete="CASCADE"), index=True)
    model: Mapped[str] = mapped_column(String(64))
    markdown: Mapped[str] = mapped_column(Text, default="")
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cached_input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    research: Mapped[Research] = relationship(back_populates="syntheses")
