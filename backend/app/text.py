"""Cleaning for fetched text and links. Everything fetched is untrusted."""

import re
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING_PARAMS = {"ref", "fbclid", "gclid"}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        self._gap(tag)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        self._gap(tag)

    def _gap(self, tag):
        # Inline tags must not split words: "<b>a</b>," stays "a,".
        if tag in ("p", "li", "br", "div", "ul", "ol", "h1", "h2", "h3", "h4", "tr", "blockquote"):
            self.parts.append(" ")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(value: str | None) -> str:
    parser = _TextExtractor()
    parser.feed(value or "")
    parser.close()
    return squash("".join(parser.parts))


def squash(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def shorten(value: str, limit: int = 280) -> str:
    if len(value) <= limit:
        return value
    return value[: limit - 1].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def canonical_url(url: str | None, keep_fragment: bool = False) -> str | None:
    """One spelling per page, so duplicates match. None if it is not a web link."""
    try:
        parts = urlsplit((url or "").strip())
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k not in TRACKING_PARAMS and not k.startswith("utm_")
    ]
    path = parts.path.rstrip("/") or "/"
    fragment = parts.fragment if keep_fragment else ""
    return urlunsplit(("https", parts.netloc.lower(), path, urlencode(query), fragment))
