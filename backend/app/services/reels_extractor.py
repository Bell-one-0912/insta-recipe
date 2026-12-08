from dataclasses import dataclass
import html
import json
import re
import subprocess
from urllib.parse import urlparse
import httpx

INSTAGRAM_ANY_URL_RE = re.compile(
    r"https?://(?:www\.|m\.)?(?:instagram\.com|instagr\.am)/[^\s<>\"']+",
    re.IGNORECASE,
)
SHORTCODE_RE = re.compile(
    r"(?:instagram\.com|instagr\.am)/(?:reels?|p|tv)/([A-Za-z0-9_-]+)",
    re.IGNORECASE,
)
SHARE_URL_RE = re.compile(
    r"(?:instagram\.com|instagr\.am)/share/(?:(?:reel|reels|p)/)?[A-Za-z0-9_-]+",
    re.IGNORECASE,
)
CONTEXT_JSON_RE = re.compile(r'"contextJSON":"((?:[^"\\]|\\.)*)"')
CAPTION_DIV_RE = re.compile(r'<div class="Caption">(.*?)</div>\s*</div>', re.S)
TAG_RE = re.compile(r"<[^>]+>")

# Desktop Chrome UA + Sec-Fetch-Mode: navigate is required for Instagram's captioned embed payload.
EMBED_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Sec-Fetch-Mode": "navigate",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
}


@dataclass
class ReelsMetadata:
    url: str
    shortcode: str = ""
    caption: str = ""
    author_handle: str = ""
    thumbnail_url: str = ""
    video_url: str = ""
    title_hint: str = ""
    source_method: str = ""
    note: str = ""


def strip_tracking(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl()


def normalize_instagram_url(raw_url: str) -> str:
    cleaned = (raw_url or "").strip()
    if not cleaned:
        return ""
    match = INSTAGRAM_ANY_URL_RE.search(cleaned)
    if match:
        candidate = match.group(0).rstrip(".,;)")
        if SHARE_URL_RE.search(candidate):
            return strip_tracking(candidate)
        sc = SHORTCODE_RE.search(candidate)
        if sc:
            return f"https://www.instagram.com/reel/{sc.group(1)}/"
        return strip_tracking(candidate)
    return cleaned


async def resolve_shortcode(url: str) -> str | None:
    """Resolve Instagram shortcode from canonical or /share/reel/<token> URLs."""
    direct = SHORTCODE_RE.search(url)
    if direct:
        return direct.group(1)
    if not SHARE_URL_RE.search(url):
        return None

    try:
        async with httpx.AsyncClient(
            headers=EMBED_HEADERS,
            timeout=10.0,
            follow_redirects=False,
        ) as client:
            resp = await client.get(url)
            loc = resp.headers.get("location", "")
            m = SHORTCODE_RE.search(loc)
            if m:
                return m.group(1)
        # Follow full redirect chain as backup
        async with httpx.AsyncClient(
            headers=EMBED_HEADERS,
            timeout=10.0,
            follow_redirects=True,
        ) as client:
            resp = await client.get(url)
            m = SHORTCODE_RE.search(str(resp.url))
            if m:
                return m.group(1)
    except Exception:
        return None
    return None


def parse_embed_html(page_html: str, shortcode: str) -> ReelsMetadata | None:
    """Parse Instagram /embed/captioned/ HTML for full caption, author, thumbnail, and video URL."""
    canonical_url = f"https://www.instagram.com/reel/{shortcode}/"

    ctx_match = CONTEXT_JSON_RE.search(page_html)
    if ctx_match:
        try:
            context = json.loads(json.loads('"' + ctx_match.group(1) + '"'))
            media = context.get("gql_data", {}).get("shortcode_media") or {}
        except (ValueError, AttributeError):
            media = {}

        if media:
            edges = (media.get("edge_media_to_caption") or {}).get("edges") or []
            caption = (edges[0].get("node", {}).get("text") or "").strip() if edges else ""
            username = ((media.get("owner") or {}).get("username") or "").strip()
            author = f"@{username}" if username and not username.startswith("@") else username
            thumbnail = (media.get("thumbnail_src") or media.get("display_url") or "").strip()
            video_url = (media.get("video_url") or "").strip()
            if caption or thumbnail or video_url:
                return ReelsMetadata(
                    url=canonical_url,
                    shortcode=media.get("shortcode") or shortcode,
                    caption=caption,
                    author_handle=author,
                    thumbnail_url=thumbnail,
                    video_url=video_url,
                    source_method="embed_captioned",
                    note="릴스 전체 캡션을 불러왔습니다.",
                )

    div_match = CAPTION_DIV_RE.search(page_html)
    if div_match:
        raw_div = re.sub(r"<br\s*/?>", "\n", div_match.group(1), flags=re.IGNORECASE)
        # Remove username link span if present at the start
        raw_div = re.sub(r'<a[^>]*class="CaptionUsername"[^>]*>.*?</a>', "", raw_div, flags=re.S)
        text = html.unescape(TAG_RE.sub("", raw_div)).strip()
        if text:
            return ReelsMetadata(
                url=canonical_url,
                shortcode=shortcode,
                caption=text,
                source_method="embed_div",
                note="릴스 캡션을 불러왔습니다.",
            )

    return None


async def _extract_with_embed(shortcode: str) -> ReelsMetadata | None:
    embed_url = f"https://www.instagram.com/p/{shortcode}/embed/captioned/"
    try:
        async with httpx.AsyncClient(
            headers=EMBED_HEADERS,
            timeout=12.0,
            follow_redirects=True,
        ) as client:
            resp = await client.get(embed_url)
            if resp.status_code == 200 and resp.text:
                return parse_embed_html(resp.text, shortcode)
    except Exception:
        return None
    return None


def _extract_with_ytdlp(url: str, shortcode: str = "") -> ReelsMetadata | None:
    try:
        proc = subprocess.run(
            [
                "yt-dlp",
                "--dump-single-json",
                "--no-download",
                "--no-warnings",
                "--socket-timeout",
                "8",
                url,
            ],
            capture_output=True,
            text=True,
            timeout=14,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        data = json.loads(proc.stdout)
        caption = (data.get("description") or data.get("title") or "").strip()
        uploader = (data.get("uploader_id") or data.get("channel") or data.get("uploader") or "").strip()
        if uploader and not uploader.startswith("@"):
            uploader = f"@{uploader}"
        thumbnail = (data.get("thumbnail") or "").strip()
        video_url = (data.get("url") or "").strip()
        title_hint = (data.get("title") or "").strip()
        if caption or thumbnail or video_url:
            return ReelsMetadata(
                url=url,
                shortcode=shortcode,
                caption=caption,
                author_handle=uploader,
                thumbnail_url=thumbnail,
                video_url=video_url,
                title_hint=title_hint,
                source_method="yt_dlp",
                note="릴스 메타데이터를 성공적으로 불러왔습니다.",
            )
    except Exception:
        return None
    return None


def _extract_meta_tag(page_html: str, prop: str) -> str:
    pattern = re.compile(
        rf'<meta[^>]+(?:property|name)=["\']{re.escape(prop)}["\'][^>]+content=["\']([^"\']*)["\']',
        re.IGNORECASE,
    )
    match = pattern.search(page_html)
    if not match:
        pattern_rev = re.compile(
            rf'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']{re.escape(prop)}["\']',
            re.IGNORECASE,
        )
        match = pattern_rev.search(page_html)
    return html.unescape(match.group(1)).strip() if match else ""


async def extract_reels_metadata(raw_url: str) -> ReelsMetadata:
    url = normalize_instagram_url(raw_url)
    if not url:
        return ReelsMetadata(url="", note="URL 없이 입력된 캡션으로 레시피를 추출합니다.")

    shortcode = await resolve_shortcode(url)
    canonical_url = f"https://www.instagram.com/reel/{shortcode}/" if shortcode else url

    # 1st priority: Instagram /embed/captioned/ (full caption with newlines, no login required)
    if shortcode:
        embed_result = await _extract_with_embed(shortcode)
        if embed_result and (embed_result.caption or embed_result.video_url):
            return embed_result

    # 2nd priority: yt-dlp (unpinned fingerprint, no custom UA)
    ytdlp_result = _extract_with_ytdlp(canonical_url, shortcode=shortcode or "")
    if ytdlp_result:
        return ytdlp_result

    # 3rd priority: lightweight OpenGraph fetch
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=8.0) as client:
            resp = await client.get(canonical_url, headers=EMBED_HEADERS)
            if resp.status_code == 200 and resp.text:
                og_desc = _extract_meta_tag(resp.text, "og:description")
                og_title = _extract_meta_tag(resp.text, "og:title")
                og_image = _extract_meta_tag(resp.text, "og:image")
                author = ""
                author_match = re.search(r"@([A-Za-z0-9._]+)", og_title or og_desc)
                if author_match:
                    author = f"@{author_match.group(1)}"
                if og_desc or og_image:
                    return ReelsMetadata(
                        url=canonical_url,
                        shortcode=shortcode or "",
                        caption=og_desc,
                        author_handle=author,
                        thumbnail_url=og_image,
                        title_hint=og_title,
                        source_method="opengraph",
                        note="릴스 미리보기 정보를 불러왔습니다.",
                    )
    except Exception:
        pass

    return ReelsMetadata(
        url=canonical_url,
        shortcode=shortcode or "",
        note="인스타그램 접근 제한으로 본문을 자동으로 가져오지 못했습니다. 릴스 캡션이나 메모를 함께 붙여넣어 주세요.",
    )
