from dataclasses import dataclass
import html
import json
import re
import subprocess
import httpx

INSTAGRAM_URL_RE = re.compile(
    r"https?://(?:www\.)?(?:instagram\.com|instagr\.am)/(?:reel|reels|p)/[A-Za-z0-9_-]+/?",
    re.IGNORECASE,
)


@dataclass
class ReelsMetadata:
    url: str
    caption: str = ""
    author_handle: str = ""
    thumbnail_url: str = ""
    title_hint: str = ""
    note: str = ""


def normalize_instagram_url(raw_url: str) -> str:
    cleaned = raw_url.strip()
    if not cleaned:
        return ""
    match = INSTAGRAM_URL_RE.search(cleaned)
    if match:
        return match.group(0)
    return cleaned


def _extract_with_ytdlp(url: str) -> ReelsMetadata | None:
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
        title_hint = (data.get("title") or "").strip()
        if caption or thumbnail:
            return ReelsMetadata(
                url=url,
                caption=caption,
                author_handle=uploader,
                thumbnail_url=thumbnail,
                title_hint=title_hint,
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

    ytdlp_result = _extract_with_ytdlp(url)
    if ytdlp_result:
        return ytdlp_result

    # Fallback: lightweight OpenGraph fetch
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
        ),
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
    }
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=8.0) as client:
            resp = await client.get(url, headers=headers)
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
                        url=url,
                        caption=og_desc,
                        author_handle=author,
                        thumbnail_url=og_image,
                        title_hint=og_title,
                        note="릴스 미리보기 정보를 불러왔습니다.",
                    )
    except Exception:
        pass

    return ReelsMetadata(
        url=url,
        note="인스타그램 접근 제한으로 본문을 자동으로 가져오지 못했습니다. 릴스 캡션이나 메모를 함께 붙여넣어 주세요.",
    )
