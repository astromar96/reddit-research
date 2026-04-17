from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.crud import upsert_comment, upsert_post
from app.models import Comment, Post, Research
from app.reddit_client import FetchedComment, FetchedPost


def _mk_post(reddit_id: str = "abc", score: int = 10) -> FetchedPost:
    return FetchedPost(
        reddit_id=reddit_id,
        subreddit="programming",
        title="Title",
        body="Body",
        author="alice",
        score=score,
        url="https://example.com",
        permalink="https://reddit.com/r/programming/comments/abc",
        created_utc=1700000000.0,
        source="subreddit",
    )


def test_upsert_post_dedups_and_updates_score(db: Session) -> None:
    r = Research(topic="t", subreddits=["programming"], keywords=[], usernames=[])
    db.add(r)
    db.commit()

    upsert_post(db, r.id, _mk_post(score=5))
    upsert_post(db, r.id, _mk_post(score=42))
    db.commit()

    count = db.scalar(select(func.count(Post.id)).where(Post.research_id == r.id))
    assert count == 1

    row = db.scalar(select(Post).where(Post.research_id == r.id))
    assert row is not None
    assert row.score == 42


def test_upsert_comment_links_to_post(db: Session) -> None:
    r = Research(topic="t", subreddits=[], keywords=[], usernames=[])
    db.add(r)
    db.commit()

    post = upsert_post(db, r.id, _mk_post())
    db.commit()

    fc = FetchedComment(
        reddit_id="c1",
        post_reddit_id="abc",
        body="hi",
        author="bob",
        score=3,
        parent_id="t3_abc",
        permalink="https://reddit.com/c/c1",
        created_utc=1700000001.0,
    )
    upsert_comment(db, r.id, fc, {"abc": post.id})
    db.commit()

    row = db.scalar(select(Comment).where(Comment.research_id == r.id))
    assert row is not None
    assert row.post_id == post.id
    assert row.body == "hi"
