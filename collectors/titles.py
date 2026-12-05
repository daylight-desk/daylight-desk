"""Short, language-consistent titles. Never use raw tables or official headers as titles."""

from __future__ import annotations

import re

from collectors.catalog import SOURCES
from collectors.textutil import clip

TITLE_MAX = 80
FEED_LANGS = ("ja", "zh-Hant", "en")

STANCE = {
    "japan": {"ja": "日本側の公式立場", "en": "Japan statement", "zh-Hant": "日方表態"},
    "taiwan": {"ja": "台湾側の公式立場", "en": "Taiwan statement", "zh-Hant": "臺方表態"},
    "china": {"ja": "中国側の公式立場", "en": "PRC statement", "zh-Hant": "中方表態"},
}

_JA_FIXES = (
    ("中方表态", "中国側の公式立場"),
    ("日方表态", "日本側の公式立場"),
    ("台方表态", "台湾側の公式立場"),
    ("中方表態", "中国側の公式立場"),
    ("日方表態", "日本側の公式立場"),
    ("台方表態", "台湾側の公式立場"),
    ("例行记者会", "定例記者会見"),
    ("例行記者會", "定例記者会見"),
    ("新闻发布会", "記者会見"),
    ("新聞發布會", "記者会見"),
    ("国台办", "国務院台湾弁公室"),
    ("國台辦", "国務院台湾弁公室"),
)

_ZH_FIXES = (
    ("表态", "表態"),
    ("记者会", "記者會"),
    ("記者会", "記者會"),
    ("新闻发布会", "新聞發布會"),
    ("新闻", "新聞"),
    ("发布会", "發布會"),
    ("发布", "發布"),
    ("国台办", "國台辦"),
    ("台湾", "臺灣"),
)

_RAW = re.compile(
    r"年\s*月\s*日|接続水域入域|領海侵入\s*\(|（隻）|\(隻\)"
    r"|お知らせ|統\s*合\s*幕\s*僚\s*監\s*部"
)
_HEADER_START = re.compile(r"^令和[０-９0-9].{0,12}日")
_DIGIT_RUN = re.compile(r"(?:\d+\s+){5,}")
_KANA = re.compile(r"[ぁ-んァ-ン]")
_LATIN = re.compile(r"[A-Za-z]{3,}")


def is_raw_or_header_title(text: str | None) -> bool:
    s = (text or "").strip()
    if not s:
        return True
    if _RAW.search(s):
        return True
    if _HEADER_START.search(s) and len(s) > 40:
        return True
    if _DIGIT_RUN.search(s):
        return True
    return False


def mostly_chinese(text: str | None) -> bool:
    s = text or ""
    if _KANA.search(s) or _LATIN.search(s):
        return False
    return bool(re.search(r"[\u4e00-\u9fff]", s))


def normalize_title(text: str, lang: str) -> str:
    s = (text or "").strip()
    if lang == "ja":
        for a, b in _JA_FIXES:
            s = s.replace(a, b)
    elif lang == "zh-Hant":
        for a, b in _ZH_FIXES:
            s = s.replace(a, b)
    elif lang == "en":
        s = s.replace("台湾", "Taiwan").replace("臺灣", "Taiwan")
        s = s.replace("、日本）", ", Japan)").replace("、日本)", ", Japan)")
        s = s.replace(", 日本)", ", Japan)")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _source_spec(event: dict) -> dict | None:
    sid = event.get("source_id") or ""
    col = event.get("collector") or ""
    for spec in SOURCES:
        if sid and spec["id"] == sid:
            return spec
        if col and spec["collector"] == col:
            return spec
    return None


def _source_name(event: dict, lang: str) -> str:
    spec = _source_spec(event)
    if spec:
        name = spec.get("name") or {}
        return name.get(lang) or name.get("en") or name.get("ja") or ""
    for src in event.get("sources") or []:
        pub = src.get("publisher") or ""
        if pub:
            return pub
    return ""


def _day(event: dict) -> str:
    return (event.get("occurred_at") or event.get("published_at") or "")[:10]


def fallback_title(event: dict, lang: str) -> str:
    name = _source_name(event, lang) or {
        "ja": "公式発表",
        "zh-Hant": "官方發布",
        "en": "Official release",
    }.get(lang, "Official release")
    day = _day(event)
    china = bool(event.get("prc_statement") or event.get("allow_china_position_record"))
    stance = STANCE["china"][lang] if china else ""
    if lang == "en":
        core = f"{name} ({day})" if day else name
        return f"{stance}: {core}" if stance else core
    core = f"{name}（{day}）" if day else name
    return f"{stance}：{core}" if stance else core


def short_title(event: dict, lang: str, *, limit: int = TITLE_MAX) -> str:
    raw = ((event.get("title") or {}).get(lang) if isinstance(event.get("title"), dict) else event.get("title")) or ""
    text = normalize_title(str(raw), lang)
    if is_raw_or_header_title(text):
        text = fallback_title(event, lang)
    elif lang in ("ja", "en") and mostly_chinese(text):
        text = fallback_title(event, lang)
    elif lang == "en" and not _LATIN.search(text) and re.search(r"[\u4e00-\u9fff]", text):
        text = fallback_title(event, lang)
    text = normalize_title(text, lang)
    if is_raw_or_header_title(text):
        text = fallback_title(event, lang)
    clipped = clip(text, limit) or text
    if lang == "ja" and ("表态" in clipped or "表態" in clipped):
        clipped = normalize_title(clipped, "ja")
    return clipped.strip()


def polish_titles(event: dict) -> dict:
    """Return a copy with language-consistent short titles (and matching summaries if they were the old title)."""
    out = dict(event)
    old = dict(out.get("title") or {}) if isinstance(out.get("title"), dict) else {}
    new = {lang: short_title(out, lang) for lang in FEED_LANGS}
    out["title"] = new
    summary = out.get("summary")
    if isinstance(summary, dict):
        summ = dict(summary)
        for lang in FEED_LANGS:
            prev = (old.get(lang) or "").strip()
            cur = (summ.get(lang) or "").strip()
            if not cur or cur == prev or is_raw_or_header_title(cur):
                summ[lang] = new[lang]
            elif lang == "zh-Hant":
                summ[lang] = normalize_title(cur, lang)
            elif lang == "ja":
                summ[lang] = normalize_title(cur, lang)
        out["summary"] = summ
    return out
