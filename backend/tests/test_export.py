from app.routes.export import _slug


def test_slug_normalizes() -> None:
    assert _slug("Code Review Skills") == "code-review-skills"
    assert _slug("  Hello, world!  ") == "hello-world"
    assert _slug("") == "research"
    assert _slug("///") == "research"
