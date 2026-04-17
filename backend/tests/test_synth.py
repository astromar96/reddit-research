from app.models import Comment, Post
from app.synth import build_corpus


def _post(id_: int, score: int, title: str = "title", body: str = "body") -> Post:
    return Post(
        id=id_,
        research_id=1,
        reddit_id=f"r{id_}",
        subreddit="programming",
        title=title,
        body=body,
        author="alice",
        score=score,
        url="https://example.com",
        permalink=f"https://reddit.com/p/{id_}",
        created_utc=0.0,
        source="subreddit",
    )


def _comment(id_: int, post_id: int, score: int, body: str = "c body") -> Comment:
    return Comment(
        id=id_,
        research_id=1,
        post_id=post_id,
        reddit_id=f"c{id_}",
        body=body,
        author="bob",
        score=score,
        parent_id=f"t3_r{post_id}",
        permalink=f"https://reddit.com/c/{id_}",
        created_utc=0.0,
    )


def test_build_corpus_orders_by_score_and_includes_permalink() -> None:
    posts = [_post(1, 5, "low"), _post(2, 99, "high"), _post(3, 50, "mid")]
    comments = {
        1: [_comment(11, 1, 2)],
        2: [_comment(21, 2, 30), _comment(22, 2, 5)],
        3: [],
    }
    out = build_corpus("code review", posts, comments)

    assert "Research topic: code review" in out
    # Highest-score post appears before lower-score ones.
    assert out.index("high") < out.index("mid") < out.index("low")
    # Permalinks present.
    assert "https://reddit.com/p/2" in out
    # Comments are sorted by score within a post.
    assert out.index("(score 30,") < out.index("(score 5,")


def test_build_corpus_respects_char_budget() -> None:
    posts = [_post(i, 100 - i, body="x" * 5000) for i in range(1, 20)]
    comments: dict[int, list[Comment]] = {p.id: [] for p in posts}
    out = build_corpus("topic", posts, comments, char_budget=10_000)
    assert len(out) <= 15_000  # some slack for header and final post block
    # Highest-score post must still be included.
    assert "https://reddit.com/p/1" in out
