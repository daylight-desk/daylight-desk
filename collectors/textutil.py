"""Shared HTML/PDF/date helpers for collectors. No network."""

from __future__ import annotations

import io
import re
from datetime import date, datetime
from html import unescape

WINDOW_DAYS = 60
# Non-trade callers keep their existing window until separately reviewed.
# Civil trade callers must explicitly pass the day captured at their entry point.
LEGACY_NON_TRADE_END = date(2026, 12, 5)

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


def in_window(day: str | None, *, as_of: date | None = None) -> bool:
    if not day:
        return False
    try:
        d = date.fromisoformat(day[:10])
    except ValueError:
        return False
    end = as_of if as_of is not None else LEGACY_NON_TRADE_END
    return end.fromordinal(end.toordinal() - WINDOW_DAYS) <= d <= end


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


_BOM = "\ufeff"
_FILE_SIZE = re.compile(r"\(\s*(?:PDF|EXCEL|WORD|CSV|ZIP)\s*[:：]\s*[\d,\.]+\s*[KMG]?B\s*\)", re.I)
_LANG_RUN = re.compile(
    r"(?:(?:日本語版|英語版|中国語版|中文版|繁體中文版|简体中文版|韓国語版|韓國語版|한국어판)\s*){2,}",
    re.I,
)
_NAV_PHRASES = (
    "このページの本文へ移動",
    "このページの本文へ",
    "こどもページ",
    "サイトマップ",
    "逆引き事典から探す",
    "組織別から探す",
    "文字サイズ",
    "標準 大きく",
    "このサイトではJavascript機能をONにしてご利用ください。",
    "このサイトではJavascript機能をONにしてご利用ください",
    "Javascript機能をONにしてご利用ください。",
    "ページの先頭へ",
)
_WORD_CHAR = re.compile(
    r"[A-Za-z0-9\u00C0-\u024F\u3040-\u30FF\u3400-\u9FFF\uF900-\uFAFF\uFF10-\uFF19\uFF21-\uFF3A\uFF41-\uFF5A]"
)
_SENT_END = set("。．.！？!?")
_OPEN = {"（": "）", "(": ")", "「": "」", "『": "』", "[": "]"}
_CLOSE = {v: k for k, v in _OPEN.items()}
_CONTACT_HEAD = re.compile(
    r"(?:"
    r"新聞聯繫人|新聞聯絡人|新聞連絡人|新聞联系人|"
    r"聯絡人|連絡人|聯繫人|联系人|"
    r"聯絡電話|連絡電話|聯繫電話|联络电话|聯絡專線|"
    r"お問い合わせ先|お問い?合わせ先|お問合せ先|問い合わせ先|問合せ先|"
    r"連絡先(?:窓口)?"
    r"|担当者"
    r"|担[当當]\s*[:：]"
    r"|Contact(?:\s+person|\s+for(?:\s+the\s+press)?)?\s*[:：]"
    r"|(?:Tel|TEL|Telephone|Phone|FAX|Fax)\s*[:：.]"
    r"|電話\s*[:：]"
    r"|傳真\s*[:：]|传真\s*[:：]"
    r")",
    re.I,
)
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(
    r"(?<![\d])(?:"
    r"\+\d{1,3}(?:[- \u2013]\d{1,4}){2,4}"
    r"|0\d{1,3}[-－−\u2013]\d{2,4}[-－−\u2013]\d{3,4}"
    r"|0[789]0[-－−\u2013]?\d{4}[-－−\u2013]?\d{4}"
    r"|09(?:[-－−\u2013]?\d){8}"
    r"|\(\d{2,4}\)\s*\d{3,4}[-－−\u2013]?\d{3,4}"
    r")(?![\d])"
)
_PHONE_PREFIX = re.compile(
    r"(?:代表|ダイヤルイン|內線|内線|分機|ext\.?)\s*[:：]?\s*$",
    re.I,
)
_SITE_SUFFIX = re.compile(
    r"(?:[：:_]\s*|\s+)(?:"
    r"農林水産省|財務省|防衛省|厚生労働省|経済産業省|外務省|内閣府|海上保安庁|"
    r"中华人民共和国外交部|中華人民共和國外交部|"
    r"中华人民共和国商务部|中華人民共和國商務部|"
    r"中共中央台湾工作办公室、国务院台湾事务办公室|"
    r"国务院台湾事务办公室|國務院台灣事務辦公室|"
    r"中华人民共和国中央人民政府"
    r")\s*$"
)
_SITE_ONLY = re.compile(
    r"^(?:農林水産省|財務省|防衛省|厚生労働省|経済産業省|外務省|内閣府|海上保安庁|"
    r"中华人民共和国外交部|中華人民共和國外交部|"
    r"中华人民共和国商务部|中華人民共和國商務部|"
    r"中共中央台湾工作办公室、国务院台湾事务办公室|"
    r"国务院台湾事务办公室|國務院台灣事務辦公室|"
    r"中华人民共和国中央人民政府)\s*$"
)
_LEADING_SITE = re.compile(
    r"^(?:中共中央台湾工作办公室、国务院台湾事务办公室|国务院台湾事务办公室|"
    r"國務院台灣事務辦公室|中华人民共和国外交部|中華人民共和國外交部|"
    r"中华人民共和国商务部|中華人民共和國商務部)[。．]?\s*"
)
_MAIN_IDS = (
    "News_Body_Txt_A",
    "news-main",
    "contentArea",
    "contentsArea",
    "main_content",
    "main-content",
    "article-content",
    "article_content",
    "contents-area",
    "UCAP-CONTENT",
    "content",
    "contents",
    "main",
)
_CUT_IDS = (
    "appendix-list",
    "relnews-list",
    "footer",
    "foot",
    "footerarea",
    "global-footer",
    "pageNumber",
)
_LANG_SWITCH = re.compile(
    r"(?:(?:Français|Español|Русский|Deutsch|English|日本語|한국어|Português|Italiano|"
    r"العربية|عربي|فارسی|中文|简体|繁體|繁体|无障碍|無障礙|关怀版|關懷版|手机版|手機版)\s*){2,}"
)
_BREADCRUMB = re.compile(
    r"(?:当前位置|當前位置|您现在的位置|您現在的位置|所在位置)\s*[:：]?\s*"
    r"(?:首页|首頁|Home)(?:\s*[>＞»/]\s*\S+){0,8}"
)
_BREADCRUMB_SHORT = re.compile(
    r"(?:^|[。．])\s*(?:首页|首頁)\s*[>＞»]\s*\S+(?:\s*[>＞»]\s*\S+){0,6}"
)
_PRINT_SHARE = re.compile(
    r"【\s*中\s*大\s*小\s*】|分享到(?:微博|微信|QQ|Facebook|Twitter)?|关闭窗口|關閉視窗"
)
# A long MFA-style menu run; kept as a backstop when the body container is missed.
_MENU_RUN = re.compile(
    r"(?:首页|首頁)\s+外交部\s+主要职责\s+主要官员[\s\S]{0,1200}?(?:外交新媒体|政府信息公开)(?:\s*(?:外交新媒体|政府信息公开))*"
)
_SITE_SUFFIX_INLINE = re.compile(
    r"(?:[：:_]\s*)(?:"
    r"農林水産省|財務省|防衛省|厚生労働省|経済産業省|外務省|内閣府|海上保安庁|"
    r"中华人民共和国外交部|中華人民共和國外交部|"
    r"中华人民共和国商务部|中華人民共和國商務部|"
    r"中共中央台湾工作办公室、国务院台湾事务办公室|"
    r"国务院台湾事务办公室|國務院台灣事務辦公室|"
    r"中华人民共和国中央人民政府"
    r")(?=[。．\s]|$)"
)



def strip_press_contact(text: str) -> str:
    """Remove press-contact blocks, personal names, phones, faxes and personal emails.

    Agency names in the body are kept. Lines headed 新聞聯絡人 / 問い合わせ先 /
    担当： / Contact / Tel. are dropped from the first label to the end of that
    trailing block. 担当する and similar verbs are left alone.
    """
    text = (text or "").replace(_BOM, "")
    if not text:
        return ""
    m = _CONTACT_HEAD.search(text)
    if m:
        tail = text[m.start() :]
        if (
            _PHONE.search(tail)
            or _EMAIL.search(tail)
            or re.search(r"專員|担当者|科長|課長|秘書", tail)
            or re.search(r"https?://", tail)
            or m.start() >= max(20, len(text) // 2)
            or len(tail) <= 280
        ):
            text = text[: m.start()]
    text = _EMAIL.sub(" ", text)
    def _drop_phone(match: re.Match) -> str:
        return " "
    text = _PHONE.sub(_drop_phone, text)
    text = re.sub(r"[（(]\s*(?:内線|內線|分機|ext\.?)\s*\d+\s*[)）]", " ", text, flags=re.I)
    text = re.sub(r"(?:内線|內線|分機|ext\.?)\s*\d+", " ", text, flags=re.I)
    text = _PHONE_PREFIX.sub("", text.rstrip())
    return re.sub(r"\s+", " ", text).strip(" 、，,;；")


def drop_link_junk(text: str) -> str:
    """Drop download-link labels, PDF file sizes, language-version link runs, and nav chrome."""
    text = (text or "").replace(_BOM, "")
    text = _FILE_SIZE.sub(" ", text)
    text = _LANG_RUN.sub(" ", text)
    text = re.sub(r"(?:^|[\s　])(?:日本語版|英語版|中国語版)(?=[\s　]|$)", " ", text)
    for phrase in _NAV_PHRASES:
        text = text.replace(phrase, " ")
    text = strip_nav_chrome(text)
    text = strip_press_contact(text)
    text = re.sub(r"https?://\S*$", "", text).rstrip(" /")
    return re.sub(r"\s+", " ", text).strip()


def _is_word(ch: str) -> bool:
    return bool(ch and _WORD_CHAR.match(ch))


def _snap_start(text: str, start: int) -> int:
    if start <= 0:
        return 0
    i = start
    if i < len(text) and _is_word(text[i]) and _is_word(text[i - 1]):
        while i > 0 and _is_word(text[i - 1]):
            i -= 1
    j = i
    limit = max(0, i - 240)
    while j > limit:
        prev = text[j - 1]
        if prev in _SENT_END:
            return j
        if prev in "\n":
            return j
        # heading or list marker just before i, e.g. "(1) " or "1. "
        j -= 1
    # heading marker immediately before the phrase
    m = re.search(r"(?:[（(]\s*(?:\d+|[一二三四五六七八九十]+)\s*[)）]|[・●■◦]|[0-9０-９]+[.\．、]|[一二三四五六七八九十]+[、．.])\s*$", text[:i])
    if m:
        return m.start()
    return i


def _trim_unclosed(text: str) -> str:
    stack = []
    for idx, ch in enumerate(text):
        if ch in _OPEN:
            stack.append((_OPEN[ch], idx))
        elif ch in _CLOSE and stack and stack[-1][0] == ch:
            stack.pop()
    if stack:
        return text[: stack[0][1]].rstrip()
    return text


def _is_sent_end(text: str, k: int) -> bool:
    ch = text[k]
    if ch in "。．！？!?":
        return True
    if ch == ".":
        prev = text[k - 1] if k else ""
        nxt = text[k + 1] if k + 1 < len(text) else ""
        if prev.isdigit() or (nxt and not nxt.isspace() and not nxt.isascii()):
            return False
        if prev.isalpha() and (not nxt or nxt.isspace() or nxt in "\"')]}」』）"):
            return True
    return False


def _snap_end(text: str, start: int, end: int) -> int:
    if end >= len(text):
        return len(text)
    i = min(end, len(text))
    if i > start and _is_word(text[i - 1]) and i < len(text) and _is_word(text[i]):
        while i > start and _is_word(text[i - 1]):
            i -= 1
    trimmed = text[start:i].rstrip()
    if re.search(r"(?:[（(]\s*(?:\d+|[一二三四五六七八九十]+)\s*[)）]|\d+[.\．、])$", trimmed):
        i = start + len(trimmed)
        while i > start and text[i - 1] not in "。．！？!?、， ":
            i -= 1
    last_sent = -1
    for k in range(start, i):
        if _is_sent_end(text, k):
            last_sent = k + 1
    min_keep = start + min(40, max(1, (end - start) // 4))
    if last_sent >= min_keep:
        return last_sent
    for k in range(i - 1, start - 1, -1):
        if text[k] in "、，,；;）)]」』":
            return k + 1
    for k in range(i - 1, start - 1, -1):
        if text[k] in " 　" and k > min_keep:
            return k
    return i


def _looks_cut(text: str) -> bool:
    s = (text or "").rstrip()
    if not s:
        return False
    if re.search(r"（[^）]*$|\([^)]*$|「[^」]*$|『[^』]*$", s):
        return True
    if re.search(r"https?://\S+$", s) and not re.search(r"https?://\S+\.\w{2,4}/?$", s):
        return True
    if re.search(r"(ホー|レポー|ホームペー|[A-Za-z]$)", s):
        return True
    return False


def clip(text: str, n: int = 420, *, start: int = 0) -> str:
    """Take at most n characters, never starting or ending mid-word or mid-phrase.

    Prefer sentence or heading boundaries; fall back to the start of a heading or
    list item, or to a word/phrase edge. Optional start is snapped backward so a
    window around a keyword cannot begin inside a compound such as 輸入規制の概要.
    """
    text = drop_link_junk(re.sub(r"\s+", " ", (text or "").replace(_BOM, "")))
    if not text:
        return ""
    if start < 0:
        start = 0
    if start > 0:
        start = _snap_start(text, start)
    if start >= len(text):
        return ""
    end = min(len(text), start + n)
    frag = text[start:end]
    if end < len(text) or _looks_cut(frag):
        end = _snap_end(text, start, end)
        frag = text[start:end]
    out = frag
    out = _trim_unclosed(out).strip()
    out = re.sub(r"\s+", " ", out).strip()
    # drop a trailing isolated Latin stub or dangling filename cut
    out = re.sub(r"(?:[\s　]+[A-Za-z]|[\s　]*\(\s*PDF\s*[:：][^)]*)$", "", out).strip()
    return out


def _slice_main(raw: str) -> str | None:
    """Prefer a specific article-body container, and cut before related-news / footer blocks."""
    for name in _MAIN_IDS:
        m = re.search(rf'<[^>]+id=["\']{re.escape(name)}["\']', raw, flags=re.I)
        if not m:
            continue
        start = raw.rfind("<", 0, m.start())
        if start < 0:
            start = m.start()
        rest = raw[start:]
        cut_at = None
        for cname in _CUT_IDS:
            cm = re.search(
                rf'<[^>]+id=["\']{re.escape(cname)}["\']',
                rest[len(m.group(0)) :],
                flags=re.I,
            )
            if not cm:
                continue
            pos = len(m.group(0)) + cm.start()
            if cut_at is None or pos < cut_at:
                cut_at = pos
        return rest[:cut_at] if cut_at is not None else rest
    return None


def strip_nav_chrome(text: str) -> str:
    """Remove menus, language links, breadcrumbs, print/share bars and trailing footers."""
    text = (text or "").replace(_BOM, "")
    if not text:
        return ""
    text = _LANG_SWITCH.sub(" ", text)
    text = _MENU_RUN.sub(" ", text)
    text = _BREADCRUMB.sub(" ", text)
    text = _BREADCRUMB_SHORT.sub(" ", text)
    text = _PRINT_SHARE.sub(" ", text)
    text = _SITE_SUFFIX.sub("", text)
    text = _SITE_SUFFIX_INLINE.sub("", text)
    text = _SITE_ONLY.sub("", text)
    text = _LEADING_SITE.sub("", text)
    text = re.sub(r"(?:版权所有|版權所有|京ICP|网站地图|網站地圖).*$", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_main_text(html: str) -> str:
    """Title, headings and body sentences from an HTML page; no download-link lists."""
    raw = (html or "").lstrip("\ufeff")
    if not raw:
        return ""
    title = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", raw, flags=re.I | re.S)
    if m:
        title = _SITE_SUFFIX.sub("", drop_link_junk(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()
        if _SITE_ONLY.match(title):
            title = ""
    chunk = raw
    sliced = _slice_main(raw)
    if sliced:
        chunk = sliced
    else:
        m = re.search(r"<main\b[\s\S]*?</main>", raw, flags=re.I)
        if not m:
            m = re.search(r"<article\b[\s\S]*?</article>", raw, flags=re.I)
        if not m:
            m = re.search(r"<body\b[\s\S]*?</body>", raw, flags=re.I)
        if m:
            chunk = m.group(0)
    chunk = re.sub(r"<script[\s\S]*?</script>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<style[\s\S]*?</style>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<noscript[\s\S]*?</noscript>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<nav[\s\S]*?</nav>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<header[\s\S]*?</header>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<footer[\s\S]*?</footer>", " ", chunk, flags=re.I)
    chunk = re.sub(r'<a\b[^>]*href=["\'][^"\']*\.pdf[^"\']*["\'][^>]*>[\s\S]*?</a>', " ", chunk, flags=re.I)
    chunk = re.sub(
        r"<a\b[^>]*>\s*(?:日本語版|英語版|中国語版|中文版|繁體中文版|简体中文版|韓国語版|한국어판|English)(?:\s*\([^<)]*\))?\s*</a>",
        " ",
        chunk,
        flags=re.I,
    )
    chunk = re.sub(r"<img\b[^>]*>", " ", chunk, flags=re.I)
    chunk = re.sub(r"<br\s*/?>", "\n", chunk, flags=re.I)
    chunk = re.sub(r"</(?:p|h[1-6]|li|tr|section|article)>", "\n", chunk, flags=re.I)
    chunk = re.sub(r"<(?:p|h[1-6]|li|tr|section|article)\b[^>]*>", "\n", chunk, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", chunk)
    text = unescape(text)
    lines = []
    skipping_contact = False
    for line in text.splitlines():
        if skipping_contact or _CONTACT_HEAD.search(line):
            skipping_contact = True
            continue
        line = drop_link_junk(line)
        if not line or line in {"English", "閉じる", "メニュー", "本文へ", "ページの先頭へ", "Reference"}:
            continue
        if re.fullmatch(r"(?:日本語版|英語版|中国語版|中文版|繁體中文版|简体中文版|韓国語版|韓國語版|한국어판)(?:[（(][^）)]*[)）])?", line):
            continue
        lines.append(line)
    body = " ".join(lines)
    body = drop_link_junk(body)
    if title and body:
        if body.startswith(title) or title in body[: len(title) + 40]:
            return body
        return f"{title}。{body}"
    return body or title
