from app.text import canonical_url, html_to_text, shorten


def test_canonical_url():
    assert (
        canonical_url("http://Example.com/a/?utm_source=x&id=1#top") == "https://example.com/a?id=1"
    )
    assert canonical_url("https://a.com/x#v1", keep_fragment=True) == "https://a.com/x#v1"
    assert canonical_url("javascript:alert(1)") is None
    assert canonical_url(None) is None


def test_html_to_text_drops_tags_and_scripts():
    assert html_to_text("<p>Hi <b>you</b>!</p><script>bad()</script><p>Bye</p>") == "Hi you! Bye"


def test_shorten_cuts_between_words():
    assert shorten("one two three", 10) == "one two…"
