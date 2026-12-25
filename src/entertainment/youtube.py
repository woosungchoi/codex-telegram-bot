"""Resolve original uploads from cited channel names and check YouTube search interest."""
from collections import Counter
from dataclasses import dataclass
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

from playwright.sync_api import Error

YOUTUBE = "https://www.youtube.com"
NAVER_SEARCH = "https://search.naver.com/search.naver"
GOOGLE_TRENDS = "https://trends.google.com/trends/explore"
CHANNEL = re.compile(r"(?:유튜브|YouTube)\s*(?:채널\s*)?[‘'“\"]([^’'”\"\n]{2,36})[’'”\"]", re.I)
QUOTED_TITLE = re.compile(r"[‘'“\x22]([^’'”\x22\n]{9,100})[’'”\x22]\s*(?:이라는|라는|이란|란)\s*제목")
WORD = re.compile(r"[가-힣a-zA-Z][가-힣a-zA-Z0-9]{1,}")
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


@dataclass(frozen=True)
class OriginalVideo:
    url: str
    title: str
    author: str


def normalized(value):
    return re.sub(r"[^가-힣a-zA-Z0-9]", "", value).casefold()


def video_id(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in {"www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be"}:
        return None
    if parts.hostname == "youtu.be":
        value = parts.path.removeprefix("/")
    elif parts.path == "/watch":
        value = parse_qs(parts.query).get("v", [""])[0]
    elif parts.path.startswith("/shorts/"):
        value = parts.path.removeprefix("/shorts/")
    else:
        return None
    return value if VIDEO_ID.fullmatch(value) else None


def cited_channels(sources):
    matches = Counter()
    for source in sources:
        matches.update(set(name.strip() for name in CHANNEL.findall(source["body"]) if normalized(name.strip())))
    return [name for name, _ in matches.most_common(2)]


def related_original(page, sources):
    channels = cited_channels(sources)
    if not channels:
        return None
    source_words = set(WORD.findall(" ".join(s["title"] + " " + s["body"] for s in sources)))
    headline = sources[0]["title"]
    quoted = [title.strip() for source in sources for title in QUOTED_TITLE.findall(source["body"])]
    for channel in channels:
        if quoted:
            query = channel + " " + quoted[0][:70]
        else:
            query = " ".join(dict.fromkeys(channel.split() + WORD.findall(headline)[:4]))
        try:
            page.goto(NAVER_SEARCH + "?" + urlencode({"where": "video", "query": query}),
                      wait_until="domcontentloaded", timeout=9000)
            items = page.locator("._svp_item a[href]")
            items.first.wait_for(timeout=4500)
            urls = items.evaluate_all("items=>items.map(a=>a.href)")
        except Error:
            continue
        ids = list(dict.fromkeys(found for u in urls if (found := video_id(u))))[:5]
        for found in ids:
            url = f"{YOUTUBE}/watch?v={found}"
            try:
                with urlopen(YOUTUBE + "/oembed?" + urlencode({"url": url, "format": "json"}), timeout=5) as reply:
                    data = json.load(reply)
            except (OSError, ValueError):
                continue
            title, author = data.get("title"), data.get("author_name")
            if not isinstance(title, str) or not isinstance(author, str) or data.get("type") != "video":
                continue
            content = set(WORD.findall(title)) - set(WORD.findall(channel))
            title_confirms = any(normalized(t) in normalized(title) for t in quoted)
            if not quoted:
                title_confirms = len(content & source_words) >= 3
            if normalized(author) == normalized(channel) and title_confirms:
                return OriginalVideo(url, title, author)
    return None


def trend_url(query):
    return GOOGLE_TRENDS + "?" + urlencode({"date": "now 7-d", "geo": "KR", "gprop": "youtube", "q": query, "hl": "ko"})


def trend_status(page, query):
    """Return a result only for recognizable official chart content, never a ranking."""
    url = trend_url(query)
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=8500)
        if response and response.status == 429:
            return "조회 제한", url
        heading = page.get_by_text("시간 흐름에 따른 관심도", exact=True).first
        heading.wait_for(timeout=5000)
        if page.get_by_text("YouTube 검색", exact=True).count() and page.locator('svg[aria-label]').count():
            return "검색 관심도 차트 표시", url
    except Error:
        pass
    return "차트 미확인", url
