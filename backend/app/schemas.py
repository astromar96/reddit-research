from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SortOption = Literal["hot", "top", "new"]


class ResearchCreate(BaseModel):
    topic: str = Field(min_length=1, max_length=500)
    subreddits: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    usernames: list[str] = Field(default_factory=list)
    sort: SortOption = "top"
    max_posts_per_source: int = Field(default=50, ge=1, le=500)
    max_comments_per_post: int = Field(default=20, ge=0, le=200)


class ResearchUpdate(BaseModel):
    topic: str | None = None
    subreddits: list[str] | None = None
    keywords: list[str] | None = None
    usernames: list[str] | None = None
    sort: SortOption | None = None
    max_posts_per_source: int | None = Field(default=None, ge=1, le=500)
    max_comments_per_post: int | None = Field(default=None, ge=0, le=200)


class ResearchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    subreddits: list[str]
    keywords: list[str]
    usernames: list[str]
    sort: str
    max_posts_per_source: int
    max_comments_per_post: int
    created_at: datetime
    post_count: int = 0
    comment_count: int = 0
    latest_job_status: str | None = None
    latest_synthesis_at: datetime | None = None


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reddit_id: str
    subreddit: str
    title: str
    body: str
    author: str
    score: int
    url: str
    permalink: str
    created_utc: float
    source: str


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reddit_id: str
    post_id: int | None
    body: str
    author: str
    score: int
    permalink: str
    created_utc: float


class PageMeta(BaseModel):
    total: int
    page: int
    page_size: int


class PostsPage(BaseModel):
    items: list[PostOut]
    meta: PageMeta


class CommentsPage(BaseModel):
    items: list[CommentOut]
    meta: PageMeta


class ScrapeJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    research_id: int
    status: str
    started_at: datetime | None
    finished_at: datetime | None
    items_fetched: int
    error: str


class SynthesisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    research_id: int
    model: str
    markdown: str
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int
    created_at: datetime


class SynthesizeRequest(BaseModel):
    model: str | None = None
