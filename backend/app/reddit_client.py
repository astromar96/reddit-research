from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

import praw
from praw.models import Comment as PrawComment
from praw.models import Submission

from app.config import settings


@dataclass
class FetchedPost:
    reddit_id: str
    subreddit: str
    title: str
    body: str
    author: str
    score: int
    url: str
    permalink: str
    created_utc: float
    source: str  # "subreddit" | "keyword" | "user"


@dataclass
class FetchedComment:
    reddit_id: str
    post_reddit_id: str | None
    body: str
    author: str
    score: int
    parent_id: str
    permalink: str
    created_utc: float


@lru_cache(maxsize=1)
def get_reddit() -> praw.Reddit:
    if not settings.reddit_client_id or not settings.reddit_client_secret:
        raise RuntimeError(
            "Missing Reddit credentials. Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in backend/.env."
        )
    return praw.Reddit(
        client_id=settings.reddit_client_id,
        client_secret=settings.reddit_client_secret,
        user_agent=settings.reddit_user_agent,
        check_for_async=False,
    )


def _post_from_submission(sub: Submission, source: str) -> FetchedPost:
    return FetchedPost(
        reddit_id=sub.id,
        subreddit=str(sub.subreddit),
        title=sub.title or "",
        body=sub.selftext or "",
        author=str(sub.author) if sub.author else "[deleted]",
        score=int(sub.score or 0),
        url=sub.url or "",
        permalink=f"https://www.reddit.com{sub.permalink}" if sub.permalink else "",
        created_utc=float(sub.created_utc or 0.0),
        source=source,
    )


def _top_comments(sub: Submission, limit: int) -> list[FetchedComment]:
    if limit <= 0:
        return []
    sub.comments.replace_more(limit=0)
    top_level: list[PrawComment] = list(sub.comments)
    top_level.sort(key=lambda c: int(getattr(c, "score", 0) or 0), reverse=True)
    out: list[FetchedComment] = []
    for c in top_level[:limit]:
        out.append(
            FetchedComment(
                reddit_id=c.id,
                post_reddit_id=sub.id,
                body=c.body or "",
                author=str(c.author) if c.author else "[deleted]",
                score=int(c.score or 0),
                parent_id=str(c.parent_id or ""),
                permalink=f"https://www.reddit.com{c.permalink}" if getattr(c, "permalink", "") else "",
                created_utc=float(c.created_utc or 0.0),
            )
        )
    return out


def scrape_subreddit(
    name: str,
    sort: str,
    max_posts: int,
    max_comments_per_post: int,
    source: str = "subreddit",
) -> tuple[list[FetchedPost], list[FetchedComment]]:
    reddit = get_reddit()
    sr = reddit.subreddit(name)
    listing = {
        "hot": sr.hot,
        "top": sr.top,
        "new": sr.new,
    }.get(sort, sr.top)
    posts: list[FetchedPost] = []
    comments: list[FetchedComment] = []
    for sub in listing(limit=max_posts):
        posts.append(_post_from_submission(sub, source))
        comments.extend(_top_comments(sub, max_comments_per_post))
    return posts, comments


def scrape_keyword(
    keyword: str,
    subreddits: Iterable[str],
    max_posts: int,
    max_comments_per_post: int,
) -> tuple[list[FetchedPost], list[FetchedComment]]:
    reddit = get_reddit()
    posts: list[FetchedPost] = []
    comments: list[FetchedComment] = []
    targets = list(subreddits) or ["all"]
    for sr_name in targets:
        sr = reddit.subreddit(sr_name)
        for sub in sr.search(keyword, limit=max_posts):
            posts.append(_post_from_submission(sub, "keyword"))
            comments.extend(_top_comments(sub, max_comments_per_post))
    return posts, comments


def scrape_user(
    username: str,
    max_posts: int,
    max_comments: int,
) -> tuple[list[FetchedPost], list[FetchedComment]]:
    reddit = get_reddit()
    redditor = reddit.redditor(username)
    posts: list[FetchedPost] = []
    comments: list[FetchedComment] = []
    for sub in redditor.submissions.new(limit=max_posts):
        posts.append(_post_from_submission(sub, "user"))
    for c in redditor.comments.new(limit=max_comments):
        comments.append(
            FetchedComment(
                reddit_id=c.id,
                post_reddit_id=getattr(c, "link_id", "").split("_")[-1] or None,
                body=c.body or "",
                author=username,
                score=int(c.score or 0),
                parent_id=str(c.parent_id or ""),
                permalink=f"https://www.reddit.com{c.permalink}" if getattr(c, "permalink", "") else "",
                created_utc=float(c.created_utc or 0.0),
            )
        )
    return posts, comments
