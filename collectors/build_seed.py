"""Build verified seed events. Run: python3 -m collectors.build_seed"""

from __future__ import annotations

from collectors.httputil import dump_json
from collectors.publish import DATA
from collectors.schema import ISLANDS_EN, ISLANDS_JA_ZH, ISLANDS_NEUTRAL, MASTER_LANG, TEXT_ORIGIN, event_id
from collectors.timeutil import SEED_STAMP, attach_source_zones

NONE = {"status": "none"}


def T(en, ja, zh):
    return {"en": en, "ja": ja, "zh-Hant": zh}


def src(*, country, publisher, url, published_at, quote, role="primary", quote_lang=None):
    rec = {
        "country": country,
        "publisher": publisher,
        "url": url,
        "published_at": published_at,
        "quote": quote,
        "role": role,
        # Quotations keep the source's original wording; they are never translations of our copy.
        "quote_origin": "source",
        "quote_lang": quote_lang or "source",
    }
    if role == "china_stated_position":
        rec["label"] = "China's own stated position"
    return rec


def persp_found(*, publisher, url, published_at, quote, country=None, china=False):
    rec = {
        "status": "found",
        "publisher": publisher,
        "url": url,
        "published_at": published_at,
        "quote": quote,
    }
    if china:
        rec["label"] = "China's own stated position"
        rec["note"] = (
            "Recorded by a Japan, Taiwan or US primary source. Shown only as China's own stated position, never as sole evidence."
        )
    return rec


def event(**kwargs):
    kwargs.setdefault("added_at", SEED_STAMP)
    kwargs.setdefault("updated_at", SEED_STAMP)
    kwargs.setdefault("secondary_sources", [])
    kwargs.setdefault("date_basis", "official_publication")
    kwargs.setdefault("master_lang", MASTER_LANG)
    kwargs.setdefault("score_eligible", kwargs.get("direction") not in ("japan_china", "taiwan_china"))
    if kwargs.get("direction") in ("japan_china", "taiwan_china"):
        kwargs.setdefault("view", "record")
    if kwargs.get("title") and "title_origin" not in kwargs:
        kwargs["title_origin"] = dict(TEXT_ORIGIN)
    if kwargs.get("summary") and "summary_origin" not in kwargs:
        kwargs["summary_origin"] = dict(TEXT_ORIGIN)
    persp = kwargs.setdefault("perspectives", {})
    for key in ("japan", "taiwan", "united_states"):
        persp.setdefault(key, dict(NONE))
    persp.setdefault("china_stated_position", {**NONE, "label": "China's own stated position"})
    return attach_source_zones(kwargs)


def build() -> list[dict]:
    events = []

    # --- China → Taiwan military: MND daily ---
    mnd = [
        dict(
            page="https://www.mnd.gov.tw/news/plaact/88388",
            en_page="https://www.mnd.gov.tw/en/news/plaact/88393",
            occurred="2026-12-01",
            published="2026-12-02",
            aircraft=7,
            ships=8,
            official=1,
            median=6,
            zh="迄0600時止，偵獲共機7架次（逾越中線進入北部、中部、西南及東部空域計6架次）、共艦8艘及公務船1艘，持續在臺海周邊活動。",
            en="7 sorties of PLA aircraft, 7 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 6 out of 7 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central and southwestern ADIZ.",
            en_occurred="2026-12-02",
            en_published="2026-12-03",
            en_ships=7,
            title_en="Taiwan MND: 7 PLA aircraft, 8 PLAN ships around Taiwan",
            title_ja="台湾国防部：共機7機、共艦8隻を確認",
            title_zh="國防部：偵獲共機7架次、共艦8艘",
            split_en=True,
        ),
        dict(
            page="https://www.mnd.gov.tw/en/news/plaact/88370",
            occurred="2026-11-29",
            published="2026-11-30",
            aircraft=3,
            ships=7,
            official=3,
            median=2,
            zh=None,
            en="3 sorties of PLA aircraft, 7 PLAN ships and 3 official ships operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 2 out of 3 sorties entered Taiwan’s northern ADIZ.",
            title_en="Taiwan MND: 3 PLA aircraft, 7 PLAN ships, 3 official ships",
            title_ja="台湾国防部：共機3機、艦艇7、公船3",
            title_zh="國防部：偵獲共機3架次、共艦7艘、公務船3艘",
        ),
        dict(
            page="https://www.mnd.gov.tw/news/plaact/88365",
            occurred="2026-11-27",
            published="2026-11-28",
            aircraft=33,
            ships=8,
            official=4,
            median=27,
            zh="迄0600時止，偵獲共機33架次（逾越中線進入北部、中部、西南及東部空域計27架次）、共艦8艘及公務船4艘，持續在臺海周邊活動。",
            en=None,
            title_en="Taiwan MND: 33 PLA aircraft, 27 median-line sorties",
            title_ja="台湾国防部：共機33機、中間線27機",
            title_zh="國防部：偵獲共機33架次（逾越中線27架次）",
        ),
        dict(
            page="https://www.mnd.gov.tw/news/plaact/88316",
            en_page="https://www.mnd.gov.tw/en/news/plaact/88317",
            occurred="2026-11-21",
            published="2026-11-22",
            aircraft=24,
            ships=11,
            official=1,
            median=17,
            balloons=2,
            zh="迄0600時止，偵獲共機24架次（逾越中線進入中部及西南空域計17架次）、共艦11艘及公務船1艘，持續在臺海周邊活動。 三、中共空飄氣球活動： 中共空飄氣球計偵獲2顆。",
            en="24 sorties of PLA aircraft, 11 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 17 out of 24 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s central and southwestern ADIZ.",
            title_en="Taiwan MND: 24 PLA aircraft, 11 PLAN ships, 2 balloons",
            title_ja="台湾国防部：共機24機、共艦11隻、気球2",
            title_zh="國防部：偵獲共機24架次、共艦11艘、空飄氣球2顆",
        ),
        dict(
            page="https://www.mnd.gov.tw/en/news/plaact/88210",
            occurred="2026-11-12",
            published="2026-11-13",
            aircraft=30,
            ships=8,
            official=3,
            median=23,
            zh=None,
            en="30 sorties of PLA aircraft, 8 PLAN ships and 3 official ships operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 23 out of 30 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central, southwestern and eastern ADIZ.",
            title_en="Taiwan MND: 30 PLA aircraft, 23 median-line sorties",
            title_ja="台湾国防部：共機30機、中間線23機",
            title_zh="國防部：偵獲共機30架次（逾越中線23架次）",
        ),
        dict(
            page="https://www.mnd.gov.tw/news/plaact/88216",
            occurred="2026-11-15",
            published="2026-11-16",
            aircraft=4,
            ships=7,
            official=3,
            median=4,
            zh="迄0600時止，偵獲共機4架次（逾越中線進入中部、西南及東部空域4架次）、共艦7艘及公務船3艘，持續在臺海周邊活動。",
            en=None,
            title_en="Taiwan MND: 4 PLA aircraft, all 4 across the median line",
            title_ja="台湾国防部：共機4機、いずれも中間線越え",
            title_zh="國防部：偵獲共機4架次（均逾越中線）",
        ),
    ]

    for row in mnd:
        quote = row["zh"] or row["en"]
        grade = "alert" if row["aircraft"] >= 30 or (row.get("median") or 0) >= 20 else "elevated"
        assets = {
            "aircraft": row["aircraft"],
            "ships": row["ships"],
            "official_ships": row["official"],
        }
        if row.get("median") is not None:
            assets["median_line_sorties"] = row["median"]
        if row.get("balloons"):
            assets["balloons"] = row["balloons"]
        sources = [
            src(
                country="taiwan",
                publisher="Taiwan Ministry of National Defense",
                url=row["page"],
                published_at=row["published"],
                quote=quote,
            )
        ]
        if row.get("en") and row.get("en_page") and not row.get("split_en"):
            sources.append(
                src(
                    country="taiwan",
                    publisher="Taiwan Ministry of National Defense (English)",
                    url=row["en_page"],
                    published_at=row["published"],
                    quote=row["en"],
                )
            )
        events.append(
            event(
                id=event_id("seed", "mnd", row["published"], row["page"]),
                occurred_at=row["occurred"],
                published_at=row["published"],
                disclosed_at=row["published"],
                direction="china_taiwan",
                domain="military",
                indicator="adiz_activity",
                grade=grade,
                title=T(row["title_en"], row["title_ja"], row["title_zh"]),
                summary=T(quote if row["en"] else quote, quote, quote),
                assets=assets,
                sources=sources,
                perspectives={
                    "taiwan": persp_found(
                        publisher="Taiwan Ministry of National Defense",
                        url=row["page"],
                        published_at=row["published"],
                        quote=quote,
                    ),
                    "japan": dict(NONE),
                    "united_states": dict(NONE),
                    "china_stated_position": {**NONE, "label": "China's own stated position"},
                },
            )
        )

    # Separate English MND Dec 2–3 report (counts differ from the Chinese Dec 1–2 page).
    events.append(
        event(
            id=event_id("seed", "mnd-en", "2026-12-03"),
            occurred_at="2026-12-02",
            published_at="2026-12-03",
            disclosed_at="2026-12-03",
            direction="china_taiwan",
            domain="military",
            indicator="adiz_activity",
            grade="elevated",
            title=T(
                "Taiwan MND (English): 7 PLA aircraft, 7 PLAN ships on 2–3 Dec",
                "台湾国防部（英文）：12月2–3日 共機7、共艦7",
                "國防部英文稿：12月2日至3日共機7架次、共艦7艘",
            ),
            summary=T(
                "7 sorties of PLA aircraft, 7 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 6 out of 7 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central and southwestern ADIZ.",
                "7 sorties of PLA aircraft, 7 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 6 out of 7 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central and southwestern ADIZ.",
                "7 sorties of PLA aircraft, 7 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 6 out of 7 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central and southwestern ADIZ.",
            ),
            assets={"aircraft": 7, "ships": 7, "official_ships": 1, "median_line_sorties": 6},
            sources=[
                src(
                    country="taiwan",
                    publisher="Taiwan Ministry of National Defense",
                    url="https://www.mnd.gov.tw/en/news/plaact/88393",
                    published_at="2026-12-03",
                    quote="7 sorties of PLA aircraft, 7 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 6 out of 7 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central and southwestern ADIZ.",
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Taiwan Ministry of National Defense",
                    url="https://www.mnd.gov.tw/en/news/plaact/88393",
                    published_at="2026-12-03",
                    quote="7 sorties of PLA aircraft, 7 PLAN ships and 1 official ship operating around Taiwan were detected as of 6 a.m. (UTC+8) today. 6 out of 7 sorties crossed the median line of the Taiwan Strait and entered Taiwan’s northern, central and southwestern ADIZ.",
                )
            },
        )
    )

    # --- CGA outlying-island / information ---
    events.append(
        event(
            id=event_id("seed", "cga", "2026-11-09"),
            occurred_at="2026-11-09",
            published_at="2026-11-09",
            disclosed_at="2026-11-09",
            direction="china_taiwan",
            domain="military",
            indicator="outlying_island_pressure_airspace",
            grade="alert",
            title=T(
                "Taiwan CGA: 4 China Coast Guard ships entered Kinmen restricted waters",
                "台湾海巡：中国海警局所属4隻が金門制限水域に入域",
                "海巡署：中國海警4艘編隊進入金門限制水域",
            ),
            summary=T(
                "Taiwan CGA reported four China Coast Guard ships entered Kinmen restricted waters on 9 November 2026 and left at 16:50.",
                "台湾海巡署は、11月9日に中国海警局所属船4隻が金門制限水域に入り、16時50分に出域したと発表した。",
                "海巡署指出，11月9日中國海警4艘進入金門限制水域，於16時50分航出。",
            ),
            assets={"ships": 4},
            sources=[
                src(
                    country="taiwan",
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=13437&mp=999&xItem=169470",
                    published_at="2026-11-09",
                    quote="14時50分，中國海警「14608」、「14531」、「14604」及「14530」等4艘船兩兩一組，分別自料羅東方及翟山西南方航入金門限制水域，海巡艇頂著強風大浪緊密監控其航行意圖，強勢阻擋中國海警船隊深入我國海域，並以中、英文無線電持續廣播驅離，中國海警船最終於16時50分全數航出金門限制水域。",
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=13437&mp=999&xItem=169470",
                    published_at="2026-11-09",
                    quote="海巡署表示，中國海警船近期密集侵擾，近兩週已6度編隊進入金門水域",
                )
            },
        )
    )
    events.append(
        event(
            id=event_id("seed", "cga", "2026-11-06"),
            occurred_at="2026-11-06",
            published_at="2026-11-06",
            disclosed_at="2026-11-06",
            direction="china_taiwan",
            domain="military",
            indicator="outlying_island_pressure_airspace",
            grade="alert",
            title=T(
                "Taiwan CGA: 4 China Coast Guard ships in Kinmen restricted waters (6 Nov)",
                "台湾海巡：11月6日、中国海警4隻が金門制限水域に入域",
                "海巡署：11月6日中國海警4艘進入金門限制水域",
            ),
            summary=T(
                "Four named China Coast Guard ships entered Kinmen restricted waters at about 09:00 and left at 11:13, according to Taiwan CGA.",
                "台湾海巡署によると、中国海警局所属4隻が9時頃金門制限水域に接近し、11時13分に出域した。",
                "海巡署：中國海警4艘於9時許接近金門限制水域，11時13分全數航出。",
            ),
            assets={"ships": 4},
            sources=[
                src(
                    country="taiwan",
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=13437&mp=999&xItem=169443",
                    published_at="2026-11-06",
                    quote="今日9時許，第十二巡防區偵獲中國海警「14604」、「14530」、「14608」及「14531」等4艘海警船編隊接近金門限制水域，立即調派巡防艇前往，採取「一對一」併航監控拒止，持續利用中英文廣播喊話要求中國海警船航離。在海巡艇全程監控與積極應處之下，中國海警於11時13分全數航出金門限制水域。",
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=13437&mp=999&xItem=169443",
                    published_at="2026-11-06",
                    quote="中國海警船今（6）日編隊進入金門限制水域",
                )
            },
        )
    )
    events.append(
        event(
            id=event_id("seed", "cga", "2026-10-31"),
            occurred_at="2026-10-31",
            published_at="2026-10-31",
            disclosed_at="2026-10-31",
            direction="china_taiwan",
            domain="military",
            indicator="outlying_island_pressure_airspace",
            grade="alert",
            tags=["ais_off"],
            title=T(
                "Taiwan CGA: China Coast Guard 3102 entered Dongsha restricted waters with AIS off",
                "台湾海巡：中国海警3102がAISを止め東沙制限水域に入域",
                "海巡署：中國海警3102關閉AIS進入東沙限制水域",
            ),
            summary=T(
                "Taiwan CGA said China Coast Guard 3102 entered Dongsha restricted waters with AIS off. It reported 13 expulsions and 16 ship-times at Dongsha so far in 2026.",
                "台湾海巡署は、中国海警3102がAISを停止して東沙制限水域に入ったとし、2026年の東沙での駆離は13回・16隻次と発表した。",
                "海巡署：中國海警3102未開AIS進入東沙限制水域。今年迄今東沙驅離計13次、16艘次。",
            ),
            assets={"ships": 1},
            sources=[
                src(
                    country="taiwan",
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=650&mp=999&xItem=169379",
                    published_at="2026-10-31",
                    quote="海巡署東南沙分署東沙指揮部於今（31）日清晨，在東沙島西北方海域偵獲「中國海警3102」未開啟船舶自動識別系統（AIS），以暗船方式隱匿行蹤航向東沙水域",
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=650&mp=999&xItem=169379",
                    published_at="2026-10-31",
                    quote="海巡署強調，今（115）年迄今已於東沙水域驅離中國海警船計13次、16艘次。",
                ),
                "china_stated_position": persp_found(
                    publisher="China Coast Guard radio as transcribed by Taiwan CGA",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=650&mp=999&xItem=169379",
                    published_at="2026-10-31",
                    quote="中方海警船竟透過無線電廣播，片面宣稱「正在開展執法巡查任務」以及「這裡是中華人民共和國管轄海域」等統戰言論",
                    china=True,
                ),
            },
        )
    )
    events.append(
        event(
            id=event_id("seed", "cga", "2026-11-12-radio"),
            occurred_at="2026-11-12",
            published_at="2026-11-16",
            disclosed_at="2026-11-16",
            direction="china_taiwan",
            domain="opinion",
            action_kind="disinformation_attribution",
            title=T(
                "Taiwan CGA: China Coast Guard 2503 radio broadcast denying the ROC, east of Taiwan",
                "台湾海巡：中国海警2503が東部海域で「中華民国は存在しない」と放送",
                "海巡署：中國海警2503在東部海域進行統戰廣播",
            ),
            summary=T(
                "Taiwan CGA recorded a radio broadcast from China Coast Guard 2503 on 12 November 2026 east of Lanyu and classified it as united-front / false-message activity. CGA's own reply is also on the same page.",
                "台湾海巡署は、11月12日に蘭嶼東方で中国海警2503の無線放送を記録し、統戦・虚偽メッセージと位置づけた。",
                "海巡署於11月12日在蘭嶼東南方記錄中國海警2503統戰廣播，並以同一頁公布海巡回覆。",
            ),
            assets={},
            sources=[
                src(
                    country="taiwan",
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=8195&mp=9996&xItem=169519",
                    published_at="2026-11-16",
                    quote="海巡署強調，我國在臺灣東部專屬經濟海域擁有主權權利與管轄權，中國對臺灣各海域絕無管轄權，任何企圖騷擾海上航行船舶或進行統戰等虛假訊息，純屬「假執法、真擴權」的認知作戰",
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Taiwan Coast Guard Administration",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=8195&mp=9996&xItem=169519",
                    published_at="2026-11-16",
                    quote="海巡「花蓮艦」立即透過廣播嚴正駁斥如下：「中華民國臺灣是主權獨立的國家，與中華人民共和國互不隸屬，這是無法否認的事實與現狀。這裡是中華民國專屬經濟海域，你們在這海域不享有任何主權權利及管轄權，你的行為已經違反國際公約等規定，我要求你立即離開」",
                ),
                "china_stated_position": persp_found(
                    publisher="China Coast Guard radio as transcribed by Taiwan CGA",
                    url="https://www.cga.gov.tw/GipOpen/wSite/ct?ctNode=8195&mp=9996&xItem=169519",
                    published_at="2026-11-16",
                    quote="「中國臺灣CG-1006艦，這裡是中國海警2503艦，現在中國臺灣以東海域執行執法巡查任務。你所謂的中華民國不存在，世界上只有一個中國，中華人民共和國是代表全中國的唯一合法政府，臺灣是中國領土不可分割的一部分」",
                    china=True,
                ),
            },
        )
    )

    # --- China → Japan military: JSO ---
    jso_air = [
        dict(
            url="https://www.mod.go.jp/js/pdf/2026/p20261204_01.pdf",
            occurred="2026-12-04",
            published="2026-12-04",
            aircraft=1,
            quote="令和８年１２月４日（金）午前から午後にかけて、中国軍の哨戒機（Ｙ－９）×１機が東シナ海から飛来し、沖縄本島と宮古島の間を通過して太平洋を南進した後、太平洋上を北進し、再び沖縄本島と宮古島の間を通過し、大陸方面に向けて飛行したことを確認したほか、別の中国軍の哨戒機（Ｙ－９）×１機が東シナ海から飛来し、沖縄本島と宮古島の間を通過して太平洋に至り、太平洋上で旋回し、再び沖縄本島と宮古島の間を通過して、大陸方面に向けて飛行したことを確認した。 また、同日午前から午後にかけて、中国軍の偵察／攻撃型無人機（ＴＢ－００１）×１機が東シナ海から飛来し、与那国島と台湾の間を通過して太平洋に至り、石垣島沖まで飛行した後、反転し、再び与那国島と台湾の間を通過して、大陸方面に向けて飛行したことを確認した。 これらに対し、航空自衛隊の南西航空方面隊の戦闘機を緊急発進させ対応した。",
            title_en="Japan JSO: two Y-9 and one TB-001; JASDF scramble (4 Dec)",
            title_ja="統幕：Y-9×2、TB-001×1、空自が緊急発進（12月4日）",
            title_zh="日本統合幕僚監部：Y-9兩架、TB-001一架，航空自衛隊緊急起飛（12月4日）",
        ),
        dict(
            url="https://www.mod.go.jp/js/pdf/2026/p20261203_02.pdf",
            occurred="2026-12-03",
            published="2026-12-03",
            aircraft=1,
            quote="令和８年１２月３日（木）午後、中国軍の偵察／攻撃型無人機（ＴＢ－００１）×１機が東シナ海から飛来し、与那国島と台湾の間を通過して太平洋に至り、石垣島沖まで飛行した後、反転し、再び与那国島と台湾の間を通過して、大陸方面に向けて飛行したことを確認した。これに対し、航空自衛隊の南西航空方面隊の戦闘機を緊急発進させ対応した。",
            title_en="Japan JSO: TB-001 via Yonaguni–Taiwan gap (3 Dec)",
            title_ja="統幕：TB-001が与那国島と台湾の間を通過（12月3日）",
            title_zh="日本統幕：TB-001經與那國與台灣之間飛行（12月3日）",
        ),
        dict(
            url="https://www.mod.go.jp/js/pdf/2026/p20261203_01.pdf",
            occurred="2026-12-02",
            published="2026-12-03",
            aircraft=1,
            quote="令和８年１２月２日（水）午後、中国軍の爆撃機（Ｈ－６）×１機が大陸方面から飛来し、東シナ海上の長崎県男女群島の南西沖から沖縄本島の北西沖にかけて飛行を行った後、大陸方面に向けて飛行したことを確認した。 また、同日午後、中国軍の情報収集機（Ｙ－９）×１機が大陸方面から飛来し、東シナ海上の男女群島の南方沖から沖縄本島の北西沖にかけて飛行を行った後、大陸方面に向けて飛行したことを確認したほか、中国軍の情報収集機（Ｙ－９）×１機が大陸方面から飛来し、東シナ海上の男女群島の南方沖から奄美大島の北西沖にかけて飛行を行った後、大陸方面に向けて飛行したことを確認した。 これに対し、航空自衛隊の南西航空方面隊等の戦闘機を緊急発進させ対応した。",
            title_en="Japan JSO: H-6 bomber and two Y-9; JASDF scramble (2 Dec)",
            title_ja="統幕：H-6×1、Y-9×2、空自が緊急発進（12月2日）",
            title_zh="日本統幕：H-6轟炸機一架、Y-9兩架，航空自衛隊緊急起飛（12月2日）",
        ),
    ]
    for row in jso_air:
        events.append(
            event(
                id=event_id("seed", "jso-air", row["published"], row["url"]),
                occurred_at=row["occurred"],
                published_at=row["published"],
                disclosed_at=row["published"],
                direction="china_japan",
                domain="military",
                indicator="adiz_activity",
                grade="elevated",
                title=T(row["title_en"], row["title_ja"], row["title_zh"]),
                summary=T(row["quote"][:280], row["quote"][:280], row["quote"][:280]),
                assets={"aircraft": row["aircraft"]},
                sources=[
                    src(
                        country="japan",
                        publisher="Japan Joint Staff Office",
                        url=row["url"],
                        published_at=row["published"],
                        quote=row["quote"],
                    )
                ],
                perspectives={
                    "japan": persp_found(
                        publisher="Japan Joint Staff Office",
                        url=row["url"],
                        published_at=row["published"],
                        quote=row["quote"][:400],
                    )
                },
            )
        )

    events.append(
        event(
            id=event_id("seed", "jso-navy", "2026-12-02"),
            occurred_at="2026-12-01",
            published_at="2026-12-02",
            disclosed_at="2026-12-02",
            direction="china_japan",
            domain="military",
            indicator="naval_deployment",
            grade="elevated",
            title=T(
                "Japan JSO: Renhai, Luyang-III and Jiangkai-II southwest through Tsushima Strait",
                "統幕：レンハイ、ルーヤンⅢ、ジャンカイⅡが対馬海峡を南西進",
                "日本統幕：055型、052D型、054A型經對馬海峽西南進",
            ),
            summary=T(
                "JMSDF confirmed PLAN Renhai 102, Luyang-III 117 and Jiangkai-II 546 sailing southwest through Tsushima Strait into the East China Sea on 1 December 2026.",
                "海自は12月1日、中国海軍レンハイ級「102」、ルーヤンⅢ級「117」、ジャンカイⅡ級「546」が対馬海峡を南西進し東シナ海へ向かったと確認した。",
                "海自於12月1日確認中國海軍055型102艦、052D型117艦、054A型546艦經對馬海峽西南進入東海。",
            ),
            assets={"ships": 2},
            sources=[
                src(
                    country="japan",
                    publisher="Japan Joint Staff Office",
                    url="https://www.mod.go.jp/js/pdf/2026/p20261202_01.pdf",
                    published_at="2026-12-02",
                    quote="令和８年１２月１日（火）午前８時頃、海上自衛隊は、対馬（長崎県）の東約５０ｋｍの海域において、同海域を南西進する中国海軍レンハイ級ミサイル駆逐艦（艦番号「１０２」）を確認した。 その後、当該艦艇が対馬海峡を南西進し、東シナ海へ向けて航行したことを確認した。 また、同日、午前１１時頃、海上自衛隊は、対馬（長崎県）の北東約９０ｋｍの海域において、同海域を南西進する中国海軍ルーヤンⅢ級ミサイル駆逐艦（艦番号「１１７」）及びジャンカイⅡ級フリゲート（艦番号「５４６」）の計２隻を確認した。",
                )
            ],
            perspectives={
                "japan": persp_found(
                    publisher="Japan Joint Staff Office",
                    url="https://www.mod.go.jp/js/pdf/2026/p20261202_01.pdf",
                    published_at="2026-12-02",
                    quote="なお、これらの艦艇は、１１月２６日（木）に対馬海峡を北東進したものと同一である。",
                )
            },
        )
    )
    events.append(
        event(
            id=event_id("seed", "jso-navy", "2026-10-14"),
            occurred_at="2026-10-13",
            published_at="2026-10-14",
            disclosed_at="2026-10-14",
            direction="china_japan",
            domain="military",
            indicator="naval_deployment",
            grade="alert",
            tags=["carrier"],
            title=T(
                "Japan JSO: Liaoning carrier group southeast through Miyako Strait; fighter launches",
                "統幕：空母「遼寧」ほか3隻が宮古海峡を南東進、発着艦を確認",
                "日本統幕：遼寧號航艦編隊經宮古海峽東南進並確認艦載機起降",
            ),
            summary=T(
                "On 13–14 October 2026 JMSDF tracked Kuznetsov-class carrier Liaoning (16) plus three destroyers through the Okinawa–Miyako gap into the Pacific, and confirmed fighter launches/recoveries about 250 km south of Ishigaki. JASDF scrambled.",
                "10月13–14日、海自は空母「遼寧」（16）ほか駆逐艦3隻が沖縄本島と宮古島の間を南東進し太平洋へ向かったこと、石垣島南約250kmで発着艦があったことを確認。空自戦闘機が緊急発進した。",
                "10月13至14日，海自確認遼寧號（16）及三艘驅逐艦經沖繩本島與宮古島之間東南進入太平洋，並在石垣島以南約250公里確認艦載機起降；空自戰機緊急起飛。",
            ),
            assets={"ships": 4},
            sources=[
                src(
                    country="japan",
                    publisher="Japan Joint Staff Office",
                    url="https://www.mod.go.jp/js/pdf/2026/p20261014_01.pdf",
                    published_at="2026-10-14",
                    quote="令和８年１０月１３日（火）午前１１時頃、海上自衛隊は、男女群島（長崎県）の南西約３９０ｋｍの海域において、同海域を南進する中国海軍クズネツォフ級空母「遼寧」（艦番号「１６」）、レンハイ級ミサイル駆逐艦２隻（艦番号「１０３」「１０４」）及びルーヤンⅢ級ミサイル駆逐艦（艦番号「１２３」）の計４隻を確認した。 その後、１４日（水）に、これらの艦艇が沖縄本島と宮古島との間の海域を南東進し、太平洋へ向けて航行したことを確認した。",
                )
            ],
            perspectives={
                "japan": persp_found(
                    publisher="Japan Joint Staff Office",
                    url="https://www.mod.go.jp/js/pdf/2026/p20261014_01.pdf",
                    published_at="2026-10-14",
                    quote="また、同日、石垣島（沖縄県）の南約２５０ｋｍの海域において、空母「遼寧」から艦載戦闘機の発着艦を確認した。",
                )
            },
        )
    )

    # JCG monthly
    events.append(
        event(
            id=event_id("seed", "jcg", "2026-11"),
            occurred_at="2026-11-30",
            published_at="2026-11-30",
            disclosed_at="2026-11-30",
            direction="china_japan",
            domain="military",
            indicator="coast_guard_activity",
            grade="alert",
            tags=["territorial_sea"],
            title=T(
                f"Japan Coast Guard: {ISLANDS_EN} November 2026 — 113 contiguous-zone entries, 8 territorial",
                f"海上保安庁：{ISLANDS_JA_ZH} 2026年11月 接続水域のべ113隻、領海侵入のべ8隻",
                f"日本海上保安廳：{ISLANDS_JA_ZH} 2026年11月 連接水域共113艘次、領海進入共8艘次",
            ),
            summary=T(
                f"JCG monthly table for November 2026 (Reiwa 8) records 30 days / 113 ship-times in the contiguous zone and 3 days / 8 ship-times inside territorial sea around {ISLANDS_NEUTRAL['en']}.",
                f"海保の令和8年11月表は、{ISLANDS_NEUTRAL['ja']}周辺で接続水域入域30日・のべ113隻、領海侵入3日・のべ8隻。",
                f"海保令和8年11月表：{ISLANDS_NEUTRAL['zh-Hant']}周邊連接水域30日、共113艘次；領海進入3日、共8艘次。",
            ),
            assets={"days": 30, "ships": 113},
            sources=[
                src(
                    country="japan",
                    publisher="Japan Coast Guard",
                    url="https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_11.pdf",
                    published_at="2026-11-30",
                    quote="中国海警局に所属する船舶等による尖閣諸島接近（接続水域入域・領海侵入）状況 －令和８年11月－ ３０ 113 ３ ８",
                )
            ],
            perspectives={
                "japan": persp_found(
                    publisher="Japan Coast Guard",
                    url="https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_11.pdf",
                    published_at="2026-11-30",
                    quote="中国海警局に所属する船舶等による尖閣諸島接近（接続水域入域・領海侵入）状況 －令和８年11月－ ３０ 113 ３ ８",
                )
            },
        )
    )
    events.append(
        event(
            id=event_id("seed", "jcg", "2026-10"),
            occurred_at="2026-10-31",
            published_at="2026-10-31",
            disclosed_at="2026-10-31",
            direction="china_japan",
            domain="military",
            indicator="coast_guard_activity",
            grade="alert",
            tags=["territorial_sea"],
            title=T(
                f"Japan Coast Guard: {ISLANDS_EN} October 2026 — 110 contiguous-zone entries, 4 territorial",
                f"海上保安庁：{ISLANDS_JA_ZH} 2026年10月 接続水域のべ110隻、領海侵入のべ4隻",
                f"日本海上保安廳：{ISLANDS_JA_ZH} 2026年10月 連接水域共110艘次、領海進入共4艘次",
            ),
            summary=T(
                f"JCG monthly table for October 2026 records 28 days / 110 ship-times in the contiguous zone and 1 day / 4 ship-times inside territorial sea around {ISLANDS_NEUTRAL['en']}.",
                f"海保の令和8年10月表は、{ISLANDS_NEUTRAL['ja']}周辺で接続水域入域28日・のべ110隻、領海侵入1日・のべ4隻。",
                f"海保令和8年10月表：{ISLANDS_NEUTRAL['zh-Hant']}周邊連接水域28日、共110艘次；領海進入1日、共4艘次。",
            ),
            assets={"days": 28, "ships": 110},
            sources=[
                src(
                    country="japan",
                    publisher="Japan Coast Guard",
                    url="https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_10.pdf",
                    published_at="2026-10-31",
                    quote="中国海警局に所属する船舶等による尖閣諸島接近（接続水域入域・領海侵入）状況 －令和８年10月－ ２８ 110 １ ４",
                )
            ],
            perspectives={
                "japan": persp_found(
                    publisher="Japan Coast Guard",
                    url="https://www.kaiho.mlit.go.jp/mission/senkaku/data_R8_10.pdf",
                    published_at="2026-10-31",
                    quote="中国海警局に所属する船舶等による尖閣諸島接近（接続水域入域・領海侵入）状況 －令和８年10月－ ２８ 110 １ ４",
                )
            },
        )
    )

    # --- Japan → China opinion record: G7 (multilateral; not scored as Japan→China pressure) ---
    g7_quote = (
        "We stressed the importance of maintaining peace and stability across the Taiwan Strait. "
        "In the context of China’s increasingly assertive activities in the waters east of Taiwan, "
        "which threaten regional stability, freedom of navigation and the safety of international shipping, "
        "we reaffirmed our opposition to any unilateral attempts to change the status quo, particularly by force or coercion, or the threat thereof."
    )
    g7_ecs = "We expressed our serious concerns over the situation in the East China Sea and the South China Sea."
    events.append(
        event(
            id=event_id("seed", "g7", "2026-11-13"),
            occurred_at="2026-11-10",
            published_at="2026-11-13",
            disclosed_at="2026-11-13",
            direction="japan_china",
            domain="opinion",
            action_kind="official_statement",
            score_eligible=False,
            view="record",
            record_kind="multilateral_statement",
            tags=["g7", "us_g7_perspective"],
            title=T(
                "G7 foreign ministers (US/G7 perspective; incl. Japan): Taiwan Strait and East China Sea",
                "G7外相（米国／G7の視点、日本を含む）：台湾海峡と東シナ海",
                "七大工業國外交部長（美國／G7視角，含日本）：臺灣海峽與東海",
            ),
            summary=T(
                "Recorded as a US/G7 multilateral statement in the measures-and-posture record. Not scored as Japan→China opinion pressure.",
                "措置・態勢の記録に載せる米国／G7の多国間声明。日→中の世論圧力としては採点しない。",
                "列為措施與態勢紀錄中的美國／G7多邊聲明。不作為日→中輿論壓力計分。",
            ),
            assets={},
            sources=[
                src(
                    country="united_states",
                    publisher="United States Department of State (G7 joint statement)",
                    url="https://www.state.gov/releases/office-of-the-spokesman/2026/11/joint-statement-on-the-g7-foreign-ministers-meeting-in-paris",
                    published_at="2026-11-13",
                    quote=g7_quote,
                )
            ],
            perspectives={
                "japan": persp_found(
                    publisher="G7 Foreign Ministers including Japan",
                    url="https://www.state.gov/releases/office-of-the-spokesman/2026/11/joint-statement-on-the-g7-foreign-ministers-meeting-in-paris",
                    published_at="2026-11-13",
                    quote=g7_ecs,
                ),
                "united_states": persp_found(
                    publisher="United States Department of State",
                    url="https://www.state.gov/releases/office-of-the-spokesman/2026/11/joint-statement-on-the-g7-foreign-ministers-meeting-in-paris",
                    published_at="2026-11-13",
                    quote=g7_quote,
                ),
            },
        )
    )

    # --- Taiwan → China opinion ---
    events.append(
        event(
            id=event_id("seed", "mofa-tw", "2026-11-07"),
            occurred_at="2026-11-07",
            published_at="2026-11-07",
            disclosed_at="2026-11-07",
            direction="taiwan_china",
            domain="opinion",
            action_kind="protest_demarche",
            title=T(
                "Taiwan MOFA protest of China–Gabon joint statement language on Taiwan",
                "台湾外交部：中国とガボンの共同声明における台湾記述に抗議",
                "中華民國外交部：抗議中國與加彭聯合聲明貶損臺灣主權",
            ),
            summary=T(
                "Taiwan MOFA issued a formal protest on 7 November 2026 against language in a China–Gabon joint statement, calling it false and an attempt to change the status quo.",
                "台湾外交部は2026年11月7日、中国とガボンの共同声明の記述に強く抗議し、現状変更の試みだと述べた。",
                "外交部於2026年11月7日就中國與加彭聯合聲明表達強烈抗議，指其為不實言論並企圖片面改變現狀。",
            ),
            assets={},
            sources=[
                src(
                    country="taiwan",
                    publisher="Ministry of Foreign Affairs, ROC (Taiwan)",
                    url="https://www.mofa.gov.tw/News_Content.aspx?n=96&s=123377",
                    published_at="2026-11-07",
                    quote="對於中共政府持續利用雙邊會談場合誘拉他國、發表貶損我國主權的不實論述，外交部表達強烈抗議並予以嚴厲譴責。",
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Ministry of Foreign Affairs, ROC (Taiwan)",
                    url="https://www.mofa.gov.tw/News_Content.aspx?n=96&s=123377",
                    published_at="2026-11-07",
                    quote="外交部嚴正重申，中華民國台灣是主權獨立國家，與中華人民共和國互不隸屬，中華人民共和國從未統治過台灣",
                )
            },
        )
    )

    # --- China → Taiwan economic: MAC LY report 12 Nov 2026 ---
    mac_quote = (
        "中共持續對臺複合性施壓，採取懲獨、經濟脅迫及促融促統統戰作為，包括單方面對臺進行貿易"
        "壁壘調查、片面中止 ECFA 部分早收項目關稅優惠及片面暫停臺灣多項農漁產品輸陸等經貿限制措"
        "施，意圖迫使臺灣接受其提出之「一中原則」與「九二共識」的政治前提。"
    )
    events.append(
        event(
            id=event_id("seed", "mac", "2026-11-12"),
            occurred_at="2026-11-12",
            published_at="2026-11-12",
            disclosed_at="2026-11-12",
            direction="china_taiwan",
            domain="economic",
            action_kind="sanctions_export_control_ban",
            title=T(
                "Taiwan MAC report to the Legislative Yuan: PRC economic coercion (ECFA, farm/fish bans)",
                "陸委会の立法院報告：ECFA一部停止と農水産物の輸入手続き停止など",
                "陸委會立法院報告：中共經貿限制（ECFA、農漁產品）",
            ),
            summary=T(
                "In its 12 November 2026 written report, Taiwan's Mainland Affairs Council described continuing PRC trade-barrier investigations, partial ECFA tariff suspension, and suspensions of Taiwan farm and fishery exports.",
                "2026年11月12日の陸委会書面報告は、中共による貿易障壁調査、ECFA一部早期収穫品目の関税優遇停止、台湾農水産物の輸入停止を経済的強圧として記録している。",
                "陸委會2026年11月12日書面報告記錄中共貿易壁壘調查、片面中止ECFA部分早收關稅優惠及暫停臺灣農漁產品輸陸。",
            ),
            assets={},
            sources=[
                src(
                    country="taiwan",
                    publisher="Mainland Affairs Council, Executive Yuan",
                    url="https://ws.mac.gov.tw/001/Upload/295/relfile/7681/4347/7be0a8b0-f248-4a2b-a193-1169186822d1.pdf",
                    published_at="2026-11-12",
                    quote=mac_quote,
                )
            ],
            perspectives={
                "taiwan": persp_found(
                    publisher="Mainland Affairs Council, Executive Yuan",
                    url="https://ws.mac.gov.tw/001/Upload/295/relfile/7681/4347/7be0a8b0-f248-4a2b-a193-1169186822d1.pdf",
                    published_at="2026-11-12",
                    quote="本會將持續針對陸方對臺經貿施壓脅迫，評估對臺經濟安全等影響，並配合相關主管機關政策措施，協助我業者妥適應處。",
                )
            },
        )
    )

    # Empty cells by design: Japan→China military/economic, Taiwan→China military/economic,
    # China→Japan economic/opinion — no additional verified primary events in the 60-day window.
    return events


def main() -> None:
    events = build()
    dump_json(
        DATA / "seed_events.json",
        {"schema_version": 1, "timezone": "Europe/Zurich", "events": events},
    )
    print(f"wrote {len(events)} seed events")


if __name__ == "__main__":
    main()
