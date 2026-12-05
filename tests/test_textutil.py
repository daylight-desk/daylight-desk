"""Excerpt boundaries and page extraction."""

from __future__ import annotations

import unittest

from collectors.textutil import clip, drop_link_junk, extract_main_text


MAFF_HTML = """<!DOCTYPE html>
<html><head><title>東京電力福島第一原子力発電所事故及びALPS処理水の海洋放出に伴う諸外国・地域の輸入規制への対応：農林水産省</title></head>
<body>
<nav>このページの本文へ移動 English こどもページ サイトマップ</nav>
<div class="content" id="main_content">
<h1>東京電力福島第一原子力発電所事故及びALPS処理水の海洋放出に伴う諸外国・地域の輸入規制への対応</h1>
<p>2011年3月11日に発生した東京電力福島第一原子力発電所事故及び2023年8月24日に開始したALPS処理水の海洋放出に伴い、日本の食品に対し放射性物質に係る規制を実施している国・地域があります。</p>
<h2>1.諸外国・地域の規制措置等</h2>
<p><strong>(1) 輸入規制の概要</strong></p>
<ul>
<li><a href="./attach/pdf/a.pdf">日本語版(PDF : 453KB)</a></li>
<li><a href="./attach/pdf/b.pdf">英語版(PDF : 431KB)</a></li>
<li><a href="./attach/pdf/c.pdf">中国語版(PDF : 632KB)</a></li>
</ul>
<p><strong>(2) 輸入規制撤廃の経緯</strong></p>
</div>
<footer id="footer">組織別から探す</footer>
</body></html>
"""


class ClipTests(unittest.TestCase):
    def test_does_not_start_inside_a_heading(self):
        text = "前文。 (1) 輸入規制の概要 日本語版(PDF : 453KB) 本文が続きます。"
        start = text.find("制の概要")
        self.assertGreater(start, 0)
        out = clip(text, 80, start=start)
        self.assertTrue(out.startswith("(1) 輸入規制の概要") or out.startswith("輸入規制の概要"), out)
        self.assertFalse(out.startswith("制の概要"), out)

    def test_does_not_end_mid_word_or_unclosed(self):
        text = (
            "一覧（2025年11月21日時点）。アジア 韓国(2022年1月13日現在) "
            "中国（2025年6月29日以降） 香港（2023年8月24日以降） マカオ（2023年8月24日"
        )
        # Force a tight window that would have cut inside the last parenthetical.
        out = clip(text, 80)
        self.assertNotRegex(out, r"（[^）]*$")
        self.assertFalse(out.endswith("24日"))
        self.assertNotIn("PDF :", out)

    def test_snaps_end_to_sentence(self):
        text = "第一文です。第二文はかなり長く続いており途中で切られそうになりますが句点まで残します。"
        out = clip(text, 20)
        self.assertTrue(out.endswith("。"), out)
        self.assertIn("第一文です。", out)
        self.assertNotIn("第二文", out)


class ExtractTests(unittest.TestCase):
    def test_maff_keeps_title_and_body_drops_pdf_links(self):
        text = extract_main_text(MAFF_HTML)
        self.assertIn("東京電力福島第一原子力発電所事故", text)
        self.assertIn(
            "日本の食品に対し放射性物質に係る規制を実施している国・地域があります。",
            text,
        )
        self.assertIn("輸入規制の概要", text)
        self.assertNotIn("PDF :", text)
        self.assertNotIn("453KB", text)
        self.assertNotIn("日本語版", text)
        self.assertNotIn("英語版", text)
        self.assertNotIn("このページの本文へ移動", text)
        self.assertNotIn("こどもページ", text)
        self.assertFalse(text.startswith("制の概要"), text)
        excerpt = clip(text, 280)
        self.assertFalse(excerpt.startswith("制の概要"), excerpt)
        self.assertNotIn("PDF", excerpt)
        self.assertIn("国・地域があります。", excerpt)
        self.assertTrue(
            excerpt.endswith("。") or excerpt.endswith("輸入規制撤廃の経緯"),
            excerpt,
        )


class JunkTests(unittest.TestCase):
    def test_drop_link_junk(self):
        raw = "制の概要 日本語版(PDF : 453KB) 英語版(PDF : 431KB) 中国語版(PDF : 632KB) (2) 輸入規制撤廃の経緯"
        out = drop_link_junk(raw)
        self.assertNotIn("PDF", out)
        self.assertNotIn("453KB", out)
        self.assertIn("輸入規制撤廃の経緯", out)


if __name__ == "__main__":
    unittest.main()
