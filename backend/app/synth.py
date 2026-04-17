from dataclasses import dataclass
from typing import Sequence

from anthropic import Anthropic

from app.config import settings
from app.models import Comment, Post


SYSTEM_PROMPT = """You are a senior research assistant turning raw Reddit discussions into polished study material.

Given a research topic and a corpus of Reddit posts + top comments, produce a markdown study guide that a practitioner could read to learn the topic from accumulated community knowledge.

Rules:
- Attribute every concrete claim, recommendation, or anecdote to a specific post/comment via its permalink. Use markdown links inline, e.g., "…focus on intent before style ([r/ExperiencedDevs](https://reddit.com/...))".
- Prefer concrete, specific, actionable advice over vague summaries.
- Acknowledge disagreement: when commenters take opposing positions, present both and say which community is which.
- Do not invent facts. If the corpus does not support a section, say so briefly instead of padding.
- Write for a practitioner audience. Keep prose dense; skip filler phrases ("in today's world…").

Output format (markdown, in this exact order):

# {topic}

One paragraph (3-5 sentences) framing what the topic covers based on the corpus.

## Key Concepts
Bulleted list of the core ideas/vocabulary practitioners need. Each bullet ends with a source link.

## Best Practices
Actionable guidance grouped under short sub-headings (`### Subheading`). Each point ends with a source link.

## Common Pitfalls
Bulleted list of mistakes/anti-patterns the community flags. Each bullet ends with a source link.

## Notable Discussions
5-10 high-signal threads as bulleted list: `**Title**` — one-line takeaway. [permalink](url)

## Further Reading
External resources (books, articles, tools) surfaced in comments, as a bulleted list with links.
"""


MAX_INPUT_CHARS_DEFAULT = 450_000  # ~110k-150k tokens — safe for Sonnet 200k context with prompt + output headroom.


@dataclass
class SynthesisResult:
    markdown: str
    model: str
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "…"


def build_corpus(
    topic: str,
    posts: Sequence[Post],
    comments_by_post: dict[int, list[Comment]],
    char_budget: int = MAX_INPUT_CHARS_DEFAULT,
) -> str:
    """Pack posts + comments into a single user-message string, highest-score first, bounded by char_budget."""
    sorted_posts = sorted(posts, key=lambda p: p.score, reverse=True)
    parts: list[str] = [f"Research topic: {topic}\n\nCorpus:\n"]
    used = len(parts[0])
    for p in sorted_posts:
        header = (
            f"\n---\n### [{p.subreddit}] {p.title}\n"
            f"Score: {p.score} | Author: u/{p.author} | Permalink: {p.permalink}\n\n"
        )
        body = _truncate(p.body.strip(), 2000)
        block = header + (body + "\n\n" if body else "")
        cs = comments_by_post.get(p.id, [])
        cs_sorted = sorted(cs, key=lambda c: c.score, reverse=True)
        for c in cs_sorted:
            cbody = _truncate(c.body.strip(), 800)
            if not cbody:
                continue
            block += f"- (score {c.score}, u/{c.author}) {cbody}\n"
        if used + len(block) > char_budget:
            break
        parts.append(block)
        used += len(block)
    return "".join(parts)


def synthesize(
    topic: str,
    posts: Sequence[Post],
    comments_by_post: dict[int, list[Comment]],
    model: str | None = None,
) -> SynthesisResult:
    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set in backend/.env.")
    if not posts:
        raise ValueError("No posts collected yet. Run a scrape first.")

    chosen_model = model or settings.default_synth_model
    client = Anthropic(api_key=settings.anthropic_api_key)
    corpus = build_corpus(topic, posts, comments_by_post)

    response = client.messages.create(
        model=chosen_model,
        max_tokens=8000,
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": corpus}],
    )

    markdown_parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
    markdown = "\n".join(markdown_parts).strip()

    usage = response.usage
    return SynthesisResult(
        markdown=markdown,
        model=chosen_model,
        input_tokens=getattr(usage, "input_tokens", 0) or 0,
        output_tokens=getattr(usage, "output_tokens", 0) or 0,
        cached_input_tokens=(getattr(usage, "cache_read_input_tokens", 0) or 0)
        + (getattr(usage, "cache_creation_input_tokens", 0) or 0),
    )
