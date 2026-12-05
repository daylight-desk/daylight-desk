"""Shared HTML/PDF/date helpers for collectors. No network."""

from __future__ import annotations

import io
import re
from datetime import date, datetime
from html import unescape

WINDOW_DAYS = 60
AS_OF = date(2026, 12, 5)
WINDOW_START = AS_OF.fromordinal(AS_OF.toordinal() - WINDOW_DAYS)

_FW = str.maketrans("０１２３４５６７８９", "0123456789")
DATE_ISO = re.compile(r"(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})")
DATE_CN = re.compile(r"(20\d{2})年(\d{1,2})月(\d{1,2})日")
DATE_REIWA = re.compile(r"令和\s*([0-9０-９]+)\s*年\s*([0-9０-９]+)\s*月\s*([0-9０-９]+)\s*日")
MINGUO = re.compile(r"(1[01]\d)[./](\d{1,2})[./](\d{1,2})")


def strip_html(html: str) -> str:
    html = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    html = re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", html)
    return unescape(re.sub(r"\s+", " ", text))


def pdf_to_text(body: bytes) -> str:
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(body))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return ""


def _int(token: str) -> int:
    return int(str(token).translate(_FW))


def in_window(day: str | None) -> bool:
    if not day:
        return False
    try:
        d = date.fromisoformat(day[:10])
    except ValueError:
        return False
    return WINDOW_START <= d <= AS_OF


def parse_iso_date(text: str) -> str | None:
    m = DATE_ISO.search(text or "")
    if not m:
        return None
    try:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    except ValueError:
        return None


def parse_cn_date(text: str) -> str | None:
    m = DATE_CN.search(text or "")
    if not m:
        return parse_iso_date(text)
    try:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    except ValueError:
        return None


def parse_reiwa(text: str) -> str | None:
    m = DATE_REIWA.search(text or "")
    if not m:
        return parse_iso_date(text)
    year = 2018 + _int(m.group(1))
    return f"{year:04d}-{_int(m.group(2)):02d}-{_int(m.group(3)):02d}"


def parse_minguo(text: str) -> str | None:
    m = MINGUO.search(text or "")
    if not m:
        return parse_iso_date(text)
    year = int(m.group(1))
    if year < 1911:
        year += 1911
    return f"{year:04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"


def rfc2822_date(value: str) -> str | None:
    if not value:
        return None
    try:
        from email.utils import parsedate_to_datetime

        return parsedate_to_datetime(value.strip()).date().isoformat()
    except Exception:
        return parse_iso_date(value)


def hrefs(html: str, base: str, pattern: str) -> list[str]:
    found = []
    seen = set()
    for match in re.finditer(r'href=["\']([^"\']+)["\']', html, flags=re.I):
        href = unescape(match.group(1))
        if not re.search(pattern, href, flags=re.I):
            continue
        abs_url = urllib_join(base, href)
        if abs_url not in seen:
            seen.add(abs_url)
            found.append(abs_url)
    return found


def urllib_join(base: str, href: str) -> str:
    import urllib.parse

    return urllib.parse.urljoin(base, href)


def clip(text: str, n: int = 420) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:n]
