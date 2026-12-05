"""Excerpt boundaries and page extraction."""

from __future__ import annotations

import unittest

from collectors.textutil import clip, drop_link_junk, extract_main_text, strip_nav_chrome, strip_press_contact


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


class PressContactTests(unittest.TestCase):
    def test_strips_chinese_press_contact_block(self):
        raw = (
            "海巡全程監控、強勢驅離。 新聞聯繫人 金馬澎分署 陳小明專員 "
            "0935550134 http://www.cga.gov.tw/news"
        )
        out = clip(raw, 800)
        self.assertIn("海巡全程監控、強勢驅離。", out)
        self.assertTrue(out.endswith("。"), out)
        for token in ("新聞聯繫人", "陳小明", "專員", "0935550134", "0935", "http://"):
            self.assertNotIn(token, out, token)

    def test_strips_japanese_inquiry_and_phone(self):
        raw = (
            "日本の食品に対し放射性物質に係る規制を実施している国・地域があります。"
            " お問合せ先 輸出相談窓口 (輸出・国際局輸出支援課） "
            "代表：03-3502-8111（内線4360） ダイヤルイン：03-6744-7185"
        )
        out = clip(raw, 800)
        self.assertIn("国・地域があります。", out)
        self.assertNotIn("お問合せ先", out)
        self.assertNotIn("03-3502-8111", out)
        self.assertNotIn("03-6744-7185", out)
        self.assertNotIn("内線", out)
        # agency names that appear only in the contact block may go with it;
        # a body mention would be kept — this sentence has no body agency.
        self.assertTrue(out.endswith("。"), out)

    def test_strips_english_contact_tel_and_email(self):
        raw = (
            "The ministry published a notice on import restrictions. "
            "Contact: Jane Doe, Tel. +81-3-3502-8111, jane.doe@example.go.jp"
        )
        out = clip(raw, 800)
        self.assertIn("import restrictions.", out)
        self.assertNotIn("Jane Doe", out)
        self.assertNotIn("+81-3-3502-8111", out)
        self.assertNotIn("jane.doe@example.go.jp", out)
        self.assertNotIn("Tel.", out)

    def test_keeps_agency_and_verb_tanto(self):
        raw = "農林水産省は輸入規制の概要を公表した。海巡署が現場を担当する。"
        out = strip_press_contact(raw)
        self.assertEqual(out, raw)
        self.assertIn("農林水産省", out)
        self.assertIn("海巡署", out)
        self.assertIn("担当する", out)

    def test_keeps_ship_numbers(self):
        raw = "偵獲中國海警「14608」、「14531」等4艘船編隊進入金門限制水域。"
        out = strip_press_contact(raw)
        self.assertIn("14608", out)
        self.assertIn("14531", out)


MFA_HTML = """<!DOCTYPE html>
<html><head><title>2026年12月1日外交部发言人毛宁主持例行记者会_中华人民共和国外交部</title></head>
<body>
<div class="nav">Français Español Русский عربي 无障碍 关怀版</div>
<div class="menu">首页 外交部 主要职责 主要官员 组织机构 驻外机构 外交动态 政策法规 外交服务 政府信息公开 外交新媒体</div>
<div id="News_Body_Txt_A">
<p>新华社记者：中方对日本有关动向有何评论？</p>
<p>毛宁：中方在台湾问题上的立场是一贯的、明确的。</p>
</div>
<div class="news-foot" id="appendix-list"><dl><dt>相关附件</dt></dl></div>
<div id="relnews-list"><dl><dt>相关新闻</dt><dd>其他标题</dd></dl></div>
</body></html>
"""

TAO_HTML = """<!DOCTYPE html>
<html><head><title>中共中央台湾工作办公室、国务院台湾事务办公室</title></head>
<body>
<div id="header">搜索</div>
<div id="main">
  <div id="content">
    <div class="place wrapList"><a href="/">首页</a>&gt;<a href="../" class="CurrChnlCls">辑录</a></div>
    <h1>国务院台办新闻发布会辑录（2026-12-02）</h1>
    <div id="contentArea">
      <p>12月2日上午10时，国务院台办在新闻发布厅举行例行新闻发布会。发言人就两岸热点问题回答了记者提问。</p>
      <p>问：请介绍近期两岸交流的情况。</p>
    </div>
  </div>
</div>
<div id="foot">版权所有 京ICP备00000000号 网站地图</div>
</body></html>
"""


class TestNavChrome(unittest.TestCase):
    def test_mfa_extract_drops_language_menu_and_keeps_body(self):
        out = extract_main_text(MFA_HTML)
        self.assertIn("新华社记者", out)
        self.assertIn("毛宁", out)
        self.assertIn("中方在台湾问题上的立场是一贯的、明确的", out)
        self.assertIn("外交部发言人毛宁主持例行记者会", out)
        for needle in (
            "Français",
            "Español",
            "无障碍",
            "关怀版",
            "主要职责",
            "主要官员",
            "相关新闻",
            "相关附件",
            "中华人民共和国外交部",
        ):
            self.assertNotIn(needle, out, needle)

    def test_tao_extract_drops_breadcrumb_site_name_and_keeps_body(self):
        out = extract_main_text(TAO_HTML)
        self.assertIn("新闻发布厅举行例行新闻发布会", out)
        self.assertIn("请介绍近期两岸交流的情况", out)
        for needle in (
            "首页 >",
            "首页>",
            "辑录",
            "中共中央台湾工作办公室、国务院台湾事务办公室",
            "版权所有",
            "京ICP",
            "网站地图",
        ):
            self.assertNotIn(needle, out, needle)

    def test_drop_link_junk_strips_flattened_mfa_chrome(self):
        raw = (
            "2026年12月1日外交部发言人毛宁主持例行记者会_中华人民共和国外交部。"
            "Français Español Русский عربي 无障碍 关怀版 首页 外交部 主要职责 主要官员 "
            "组织机构 驻外机构 外交动态 政策法规 外交服务 政府信息公开 外交新媒体。"
            "新华社记者：中方对日本有关动向有何评论？毛宁：中方在台湾问题上的立场是一贯的、明确的。"
        )
        out = drop_link_junk(raw)
        self.assertIn("新华社记者", out)
        self.assertIn("中方在台湾问题上的立场是一贯的、明确的", out)
        for needle in ("Français", "无障碍", "关怀版", "主要职责", "中华人民共和国外交部"):
            self.assertNotIn(needle, out, needle)

    def test_strip_nav_chrome_drops_breadcrumb_run(self):
        raw = "中共中央台湾工作办公室、国务院台湾事务办公室。首页 > 辑录 国务院台办新闻发布会辑录。问：两岸交流如何？"
        out = strip_nav_chrome(raw)
        self.assertIn("国务院台办新闻发布会辑录", out)
        self.assertIn("问：两岸交流如何", out)
        self.assertNotIn("首页 >", out)
        self.assertNotIn("中共中央台湾工作办公室、国务院台湾事务办公室", out)



if __name__ == "__main__":
    unittest.main()
