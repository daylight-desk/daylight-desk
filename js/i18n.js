const COPY_MASTER = "ja";

const COPY = {
  ja: {
    brand: "圧力モニター",
    desk: "デイライト・デスク",
    byline: "編集：デイライト・デスク",
    navAbout: "このサイト",
    copyright: "© Daylight Desk",
    reuse: "文章・データ：CC BY 4.0 ／ コード：MIT",
    licenseNote: "コードは MIT。記事・要約・派生データは CC BY 4.0 です。引用は出典（デイライト・デスク）を明記してください。",
    legalDraft: "本サイトは投資・金融・暗号資産のサービスではありません。同名・類似名の企業との資本・提携・後援の関係はありません。無償の非営利であり、販売も申込みの受付もありません。法律事務所ではなく、法的意見は述べません。政府機関ではありません。訂正は daylight.editor@proton.me へ。",
    aboutLead: "圧力モニターの編集名義はデイライト・デスク（Daylight Desk）です。繁體中文ページでは英語名をそのまま使います。中国語名は未定です。",
    kicker: "v1 · 公式一次資料の記録",
    sub: "第1版は中→日と中→台の軍事・経済・世論／情報の記録。根拠は日本・台湾・米国政府の一次公表に限る。",
    disclaimer: "観察レベルと指数は公式に記録された証拠の量を測るものであり、意図や真偽を測るものではありません。中国政府の説明は「中国側の公式立場」として併記するだけで、単独の根拠にはしません。",
    navMatrix: "マトリクス",
    navEvents: "事象",
    navNotices: "サイト内通知",
    navWeekly: "週次要約",
    navMethod: "方法",
    navSources: "情報源",
    navHealth: "稼働",
    dir_china_taiwan: "中 → 台",
    dir_china_japan: "中 → 日",
    dir_japan_china: "日 → 中",
    dir_taiwan_china: "台 → 中",
    domain_military: "軍事",
    domain_economic: "経済",
    domain_opinion: "世論／情報",
    index: "30日指数",
    obsLevel: "観察レベル",
    selected: "選択中のセル",
    trend: "90日の強さの推移",
    trendRecord: "90日の記録件数の推移",
    heat: "1日ごとの強さ（90日）",
    indexHelp: "過去30日の公式記録について、1件ごとの強さに新しさの係数（0–7日は1.00、8–14日は0.70、15–29日は0.40）をかけて合計し、小数第一位に丸め、上限を100とした値です。",
    obsHelp: "30日指数を四つの段階に分けた表示で、0は1、1から14は2、15から39は3、40以上は4です。",
    hintLabel: "この数字の意味",
    heatLegendDir: "古い→新しい",
    heatBucket0: "なし（0）",
    heatBucket1: "0超〜5未満",
    heatBucket2: "5以上〜12未満",
    heatBucket3: "12以上〜20未満",
    heatBucket4: "強い（20以上）",
    indicators: "中→台 軍事の11指標",
    latest: "最新の公表事象",
    empty: "このセルには、期間内に検証済みの公式事象がありません。空欄は仕様です。",
    none: "公式発表は確認されていない",
    chinaLabel: "中国側の公式立場",
    japan: "日本",
    taiwan: "台湾",
    united_states: "米国",
    filterDirection: "方向",
    filterDomain: "領域",
    filterCountry: "情報源の国",
    search: "見出し・引用・URLを検索",
    reset: "リセット",
    occurred: "発生",
    published: "公表",
    sources: "一次情報源",
    quote: "引用",
    v1Scope: "第1版（MVP）の対象は中→日と中→台のみです。日→中および台→中は第1版には含まれません。",
    tzSite: "Europe/Zurich",
    methodTz: "サイト上の時刻とビルド時刻はスイス時間（IANA Europe/Zurich。冬時間 CET は +01:00、夏時間 CEST は +02:00）です。情報源の事象日は情報源の暦日のまま残し、必要な場合は情報源の時帯を付します（日本は JST、台湾は UTC+8、米国は ET）。引用は情報源の原文のままです。",
    methodLead: "本サイト第1版は、中→日と中→台について日本・台湾・米国が公表した内容を記録します。当否は判定しません。日→中と台→中は掲載しません。本文の主言語は日本語で、英訳と繁體は翻訳です。",
    notFound: "このページはありません。",
    updated: "データ更新",
    asOf: "指数基準日",
    events: "件",
    confidence: "確信度",
    records: "記録",
    jcgDaily: "海保の日次：接続水域／領海",
    jcgContig: "接続水域 隻",
    jcgTerr: "領海 隻",
    additionalUrls: "追加URL",
    reportDates: "関連日付",
    all: "すべて",
    recordView: "措置・態勢の記録",
    recordCoverage: "収集範囲が足りないため、指数は付けていません",
    geoNote: "地理名称",
    geoLayer: "地図レイヤ",
    geoLegendLabel: "凡例",
    islandsTriple: "尖閣諸島",
    islandsAlso: "他言語での呼称：釣魚臺列嶼／Diaoyutai / Senkaku Islands",
    geoLegendNote: "他言語の呼称は対照用であり、優先順位を意味しない。",
    correctionsHeading: "訂正記録",
    correctionsEntry: "2026-12-05（Europe/Zurich）：地名の表記を改めた。",
    translationMark: "翻訳",
    masterMark: "原文",
    recordKind_multilateral_statement: "多国間声明（記録のみ）",
    usG7: "米国／G7の視点",
    methodFormula: "各セル（方向×領域）の日付 t について、公表事象の発生日が [t−29, t] にあるものを集計する。",
    methodRecency: "経過日数 0–7日は 1.00、8–14日は 0.70、15–29日は 0.40、30日以上は 0。",
    methodMil: "軍事の大きさ：観察レベル1=0、2=4、3=8。引用された機数・隻数は min(4, 機/10 + 隻/5) を加える。空母または領海のタグは +6。離島指標は +5。",
    methodEcon: "経済の大きさ：輸出管理／禁止／制裁=12、関税または調査=8、注意喚起の公式記録=5。",
    methodOpinion: "世論／情報の大きさ：抗議または申し入れ=6、偽情報の帰属=4、その他の公式声明=3。",
    methodAuthority: "情報源の信頼：日本・台湾・米国の一次政府資料のうち最も強いものが確信度 90。重複は加点しない。中国政府URLは中方表态／PRC statement（中国側の公式立場）と標し、公式URLを付す。事実としては扱わない。",
    methodGate: "公開条件：assets の数値は引用した公式文にそのまま含まれること。日台米の行は一次政府URL、中方表态の行は中国政府の公式URLが必要。",
    methodIndicators: "中→台軍事の出発点（各指標は観察レベル1–3、領土・空母の記録がある場合は4）：渡航情報、海軍展開、海警活動、GPS妨害、防空識別圏、NOTAM、前方展開、海上民兵、民間船徴用、離島・空域、海底ケーブル。過去30日に検証済みの公式記録がなければ観察レベル1（証拠なし）とし、推測しない。",
    methodEmpty: "第1版の対象セルで検証できる事象がなければ空です。対象外の方向の行は作りません。",
    methodChinaRecord: "中→日の経済・世論で、検証済みの中国政府公表（措置や談話そのもの）は「中国側の公式立場」として記録し、この試作ではセル指数に含めます。日本・台湾・米国のカードは一次資料が無い限り空欄です。軍事の事実関係の採点には、引き続き日本・台湾・米国の一次資料が必要です。",
    methodJcgDaily: "中→日軍事の指数は、海保月次の合計表ではなく、接続水域・領海の日次系列を使います（接続水域の日は1、領海の日は+6）。月次表の事象は一覧に残しますが採点しません。",
    methodRecord: "日→中および台→中は第1版の対象外です。マトリクスに行もセルも出さず、措置・態勢の記録も表示しません。「データなし」のプレースホルダも置きません。",
    methodG7: "G7外相共同声明などの多国間文書は日→中の記録に属するため、第1版では掲載しません。",
    methodIslands: "地図レイヤ自体には島名を書きません。日本語の本文・凡例では「尖閣諸島」とします。凡例に他言語の呼称を一行添えます。初出のあと本文では「当該諸島」とします。引用は情報源の原文のままです。",
    methodMaster: "日本語が本文の原文です。英語と繁體中文は翻訳で、各事象の title_origin / summary_origin に記録します。引用は翻訳しません。",
    methodObs: "セル全体の表示は観察レベル1–4です（30日指数 0→1、1–14→2、15–39→3、40以上→4）。避難・警報・警戒といった表現は使いません。",
    noticesLead: "変化の通知は本サイトと RSS のみです。SNS には投稿しません。",
    noticesEmpty: "現在、掲載する通知はありません。",
    rssToEmail: "RSSを自分でメールに変換できます。本サイトはメールを送りません。",
    weeklyLead: "週次の要約です。RSS でも配信します。",
    methodChannels: "変化の通知は本サイトと RSS のみです。SNS には投稿しません。",
    deferredHeading: "第1版で未算出の指標",
    methodDeferred: "貨物輸送と半導体の指標は第1版では計算しません。以下に「未算出」と記します。",
    methodFreight: "貨物輸送",
    methodSemiconductors: "半導体",
    methodNotYet: "未算出",
    downloads: "データ",
    downloadJson: "events.json",
    downloadCsv: "events.csv",
    downloadScores: "scores.json",
    srcStatus: "取得結果（このビルド）",
    statusOpened: "開いた",
    statusPartial: "一部",
    statusBlocked: "未取得",
    prcStatement: "中方表态",
    govTerms: "政府データは各情報源の利用条件に従います（例：統幕・海保は PDL1.0）。サイトの文章は CC BY 4.0、コードは MIT です。",
    fetchPolicy: "収集プログラムは DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me) を名乗り、robots.txt に従い、同一ホストへの要求は3秒以上間隔を空け、1ホストあたり最大15回とします。",
    httpEvidence: "HTTP",
  },
  "zh-Hant": {
    brand: "壓力監測",
    desk: "Daylight Desk",
    byline: "編輯：Daylight Desk",
    navAbout: "關於本站",
    copyright: "© Daylight Desk",
    reuse: "文字與資料：CC BY 4.0／程式碼：MIT",
    licenseNote: "程式碼為 MIT。文章、摘要與派生資料為 CC BY 4.0。引用須註明出處（Daylight Desk）。",
    legalDraft: "本站不是投資、金融或加密資產服務。與同名或近似名稱的公司沒有資本、合夥或贊助關係。免費且非營利，不販售、不受理申請。不是律師事務所，不提供法律意見。不是政府機關。更正請寄 daylight.editor@proton.me。",
    aboutLead: "壓力監測的編輯名義是 Daylight Desk。繁體中文頁面使用英文名稱；尚無中文名稱。",
    kicker: "v1 · 可核驗的官方一次資料",
    sub: "第1版僅記錄中→日與中→臺的軍事、經濟與輿論／資訊。僅以日本、臺灣、美國政府公布的第一手資料為據。",
    disclaimer: "觀察等級與指數衡量的是已記錄的官方證據，而非意圖或真偽。中國政府說明僅標示為「中國自身表述的立場」，不得作為唯一證據。",
    navMatrix: "矩陣",
    navEvents: "事件",
    navNotices: "站內通知",
    navWeekly: "每週摘要",
    navMethod: "方法",
    navSources: "來源",
    navHealth: "健康檢查",
    dir_china_taiwan: "中 → 臺",
    dir_china_japan: "中 → 日",
    dir_japan_china: "日 → 中",
    dir_taiwan_china: "臺 → 中",
    domain_military: "軍事",
    domain_economic: "經濟",
    domain_opinion: "輿論／資訊",
    index: "30日指數",
    obsLevel: "觀察等級",
    selected: "目前儲存格",
    trend: "90日強度走勢",
    trendRecord: "90日紀錄件數走勢",
    heat: "每日強度（90日）",
    indexHelp: "將過去30日官方紀錄的強度，依新近程度加權（0–7日為1.00、8–14日為0.70、15–29日為0.40）後加總，四捨五入至小數第一位，上限為100。",
    obsHelp: "將30日指數分成四個等級：0為1、1至14為2、15至39為3、40以上為4。",
    hintLabel: "此數字的含義",
    heatLegendDir: "較舊→較新",
    heatBucket0: "無（0）",
    heatBucket1: "大於0、未滿5",
    heatBucket2: "5以上、未滿12",
    heatBucket3: "12以上、未滿20",
    heatBucket4: "強（20以上）",
    indicators: "中→臺軍事十一項指標",
    latest: "最新已發布事件",
    empty: "此儲存格在視窗內沒有可核驗的官方事件。空白是刻意的。",
    none: "未找到官方聲明",
    chinaLabel: "中國自身表述的立場",
    japan: "日本",
    taiwan: "臺灣",
    united_states: "美國",
    filterDirection: "方向",
    filterDomain: "領域",
    filterCountry: "來源國",
    search: "搜尋標題、引文、網址",
    reset: "重設",
    occurred: "發生",
    published: "公布",
    sources: "一次來源",
    quote: "引文",
    v1Scope: "第1版（MVP）僅涵蓋中→日與中→臺。日→中與臺→中不在第1版。",
    tzSite: "Europe/Zurich",
    methodTz: "本站顯示時刻與建置時刻使用瑞士時間（IANA Europe/Zurich；CET 為 +01:00，CEST 為 +02:00）。來源事件日期維持來源曆日，並在需要時標註來源時區（日本 JST、臺灣 UTC+8、美國 ET）。引文保留來源原文。",
    methodLead: "本站第1版記錄中→日與中→臺方面日本、臺灣與美國所公布的內容，不裁定誰對誰錯。日→中與臺→中不刊登。正文以日文為原文，英文與繁體為譯文。",
    notFound: "沒有這一頁。",
    updated: "資料更新",
    asOf: "指數基準日",
    events: "則",
    confidence: "確信度",
    records: "紀錄",
    jcgDaily: "海保日次：連接水域／領海",
    jcgContig: "連接水域 艘次",
    jcgTerr: "領海 艘次",
    additionalUrls: "追加網址",
    reportDates: "相關日期",
    all: "全部",
    recordView: "措施與態勢紀錄",
    recordCoverage: "涵蓋不足，不給指數",
    geoNote: "地理名稱",
    geoLayer: "地圖圖層",
    geoLegendLabel: "圖例",
    islandsTriple: "釣魚臺列嶼",
    islandsAlso: "其他語言稱呼：尖閣諸島／Diaoyutai / Senkaku Islands",
    geoLegendNote: "其他語言稱呼僅供對照，不表示優先順序。",
    correctionsHeading: "更正紀錄",
    correctionsEntry: "2026-12-05（Europe/Zurich）：已修訂地名用語。",
    translationMark: "譯文",
    masterMark: "原文",
    recordKind_multilateral_statement: "多邊聲明（僅紀錄）",
    usG7: "美國／七大工業國視角",
    methodFormula: "每個方向×領域儲存格，在日期 t，加總 occurred_at 落在 [t−29, t] 的已發布事件。",
    methodRecency: "經過日數 0–7 日為 1.00，8–14 日為 0.70，15–29 日為 0.40，30 日以上為 0。",
    methodMil: "軍事量值：觀察等級1=0、2=4、3=8。引文中的架次／艘次另加 min(4, 機/10 + 艦/5)。航母或領海標記 +6。外離島指標 +5。",
    methodEcon: "經濟量值：出口管制／禁止／制裁=12，關稅或調查=8，官方提示紀錄=5。",
    methodOpinion: "輿論／資訊量值：抗議或交涉=6，假訊息歸責=4，其他官方聲明=3。",
    methodAuthority: "來源權重：日本、臺灣、美國一次政府來源中最強者為確信度 90。重複不加分。中國政府網址僅作為「中國自身表述的立場」，不得單獨發布。",
    methodGate: "發布門檻：assets 中的數字必須出現在日本、臺灣或美國一次來源的原文引文。否則留在審核佇列。",
    methodIndicators: "中→臺軍事起點分類（各指標觀察等級1–3，有領海或航母紀錄時為4）：渡航資訊、海軍部署、海警活動、GPS干擾、防空識別區、NOTAM、前進部署、海上民兵、商船／滾裝徵用、外離島／空域、海底電纜。過去30日無核驗紀錄則為觀察等級1（無證據），不臆測。",
    methodEmpty: "第1版涵蓋的儲存格若無可核驗事件則為空。不為範圍外的方向建列。",
    methodChinaRecord: "中→日經濟與輿論中，已核驗的中國政府公布（措施或談話本身）標為「中國自身表述的立場」，在本試作計入該格指數。日、臺、美卡片在無一次來源時維持空白。軍事事實的計分仍需日、臺或美一次來源。",
    methodJcgDaily: "中→日軍事指數使用海保連接水域／領海日次序列，而非月合計表（連接水域日=1，領海日=+6）。月表事件仍列出但不計分。",
    methodRecord: "日→中與臺→中不在第1版。矩陣不列出該列或儲存格，也不顯示措施與態勢紀錄，不放「無資料」占位。",
    methodG7: "七大工業國外長聯合聲明等多邊文件屬日→中紀錄，第1版不刊登。",
    methodIslands: "地圖圖層本身不標島名。繁體中文的正文與圖例使用「釣魚臺列嶼」。圖例另列其他語言稱呼一行。首次之後正文用「該島群」。引文保留來源原文。",
    methodMaster: "日文為正文原文。英文與繁體中文為譯文，記在各事件的 title_origin / summary_origin。引文不翻譯。",
    methodObs: "儲存格整體顯示觀察等級1–4（30日指數 0→1、1–14→2、15–39→3、40以上→4）。不使用疏散、警報、警戒等用語。",
    noticesLead: "變動通知只在本站與 RSS。不在社群媒體發文。",
    noticesEmpty: "目前沒有站內通知。",
    rssToEmail: "讀者可自行將 RSS 轉成電子郵件。本站不寄信。",
    weeklyLead: "這是每週摘要，亦以 RSS 提供。",
    methodChannels: "變動通知只在本站與 RSS。不在社群媒體發文。",
    deferredHeading: "第1版尚未計算的指標",
    methodDeferred: "貨運與半導體指標在第1版不計算，下列標為「尚未計算」。",
    methodFreight: "貨運",
    methodSemiconductors: "半導體",
    methodNotYet: "尚未計算",
    downloads: "資料",
    downloadJson: "events.json",
    downloadCsv: "events.csv",
    downloadScores: "scores.json",
    srcStatus: "取得結果（本次建置）",
    statusOpened: "已開啟",
    statusPartial: "部分",
    statusBlocked: "未取得",
    prcStatement: "中方表態",
    govTerms: "政府資料依各來源條款（例如統幕、海保為 PDL1.0）。本站文章為 CC BY 4.0，程式碼為 MIT。",
    fetchPolicy: "收集程式以 DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me) 表明身分，遵守 robots.txt，對同一主機的請求間隔至少 3 秒，每主機最多 15 次。",
    httpEvidence: "HTTP",
  },
  en: {
    brand: "Pressure Monitor",
    desk: "Daylight Desk",
    byline: "Edited by Daylight Desk",
    navAbout: "About",
    copyright: "© Daylight Desk",
    reuse: "Text and data: CC BY 4.0 / Code: MIT",
    licenseNote: "Code is MIT. Articles, summaries and derived data are CC BY 4.0. Quotation is allowed with attribution to Daylight Desk.",
    legalDraft: "This site is not an investment, financial or crypto service. It has no capital, partnership or sponsorship ties with companies of the same or a similar name. It is free and non-profit; there are no sales or applications. It is not a law firm and gives no legal opinions. It is not a government body. Corrections: daylight.editor@proton.me.",
    aboutLead: "Pressure Monitor’s editorial byline is Daylight Desk. Traditional Chinese pages use the English name as-is; there is no Chinese-language name yet.",
    kicker: "v1 · Recorded official evidence",
    sub: "Version 1 records military, economic and opinion/information evidence for China→Japan and China→Taiwan — as published by the governments of Japan, Taiwan and the United States.",
    disclaimer: "Observation level and index measure recorded official evidence, not intent or truth. Chinese government statements appear only as a labelled counterpart and are never the sole evidence.",
    navMatrix: "Matrix",
    navEvents: "Events",
    navNotices: "On-site alerts",
    navWeekly: "Weekly summary",
    navMethod: "Methodology",
    navSources: "Sources",
    navHealth: "Health",
    dir_china_taiwan: "China → Taiwan",
    dir_china_japan: "China → Japan",
    dir_japan_china: "Japan → China",
    dir_taiwan_china: "Taiwan → China",
    domain_military: "Military",
    domain_economic: "Economic",
    domain_opinion: "Opinion / information",
    index: "30-day index",
    obsLevel: "Observation level",
    selected: "Selected cell",
    trend: "90-day intensity",
    trendRecord: "90-day record count",
    heat: "Daily intensity (90 days)",
    indexHelp: "The sum of each official record’s intensity over the past 30 days, weighted by recency (1.00 for days 0–7, 0.70 for 8–14, 0.40 for 15–29), rounded to one decimal place and capped at 100.",
    obsHelp: "The 30-day index shown in four bands: 0 is level 1, 1–14 is level 2, 15–39 is level 3, and 40 or above is level 4.",
    hintLabel: "What this number means",
    heatLegendDir: "Older → newer",
    heatBucket0: "None (0)",
    heatBucket1: "Above 0, below 5",
    heatBucket2: "5 to below 12",
    heatBucket3: "12 to below 20",
    heatBucket4: "Strong (20 or more)",
    indicators: "China → Taiwan military indicators",
    latest: "Latest published events",
    empty: "No verified official event in this cell for the window. The cell is empty on purpose.",
    none: "No official statement found",
    chinaLabel: "China's own stated position",
    japan: "Japan",
    taiwan: "Taiwan",
    united_states: "United States",
    filterDirection: "Direction",
    filterDomain: "Domain",
    filterCountry: "Source country",
    search: "Search titles, quotes, URLs",
    reset: "Reset",
    occurred: "Occurred",
    published: "Published",
    sources: "Primary sources",
    quote: "Quote",
    v1Scope: "Version 1 (MVP) covers China→Japan and China→Taiwan only. Japan→China and Taiwan→China are not in v1.",
    tzSite: "Europe/Zurich",
    methodTz: "Site-facing and build times use Swiss time (IANA Europe/Zurich; CET is +01:00, CEST is +02:00). Event dates from sources keep the source’s calendar date and are labelled with that source’s zone where relevant (Japan JST, Taiwan UTC+8, United States ET). Quotations keep the source’s original wording.",
    methodLead: "Version 1 records what Japan, Taiwan and the United States published on China→Japan and China→Taiwan. It does not decide who is right. Japan→China and Taiwan→China are not shown. Japanese is the master text; English and Traditional Chinese are translations.",
    notFound: "This page is not in the v1 site.",
    updated: "Data updated",
    asOf: "Index as of",
    events: "events",
    confidence: "confidence",
    records: "records",
    jcgDaily: "JCG daily contiguous zone / territorial sea",
    jcgContig: "contiguous-zone ships",
    jcgTerr: "territorial-sea ships",
    additionalUrls: "Additional URLs",
    reportDates: "Related dates",
    all: "All",
    recordView: "Measures and posture record",
    recordCoverage: "Coverage insufficient — no score",
    geoNote: "Geographic names",
    geoLayer: "Map layer",
    geoLegendLabel: "Legend",
    islandsTriple: "Diaoyutai / Senkaku Islands",
    islandsAlso: "Also called 尖閣諸島 (Japanese) and 釣魚臺列嶼 (Chinese).",
    geoLegendNote: "Other-language names are listed for comparison and imply no ranking.",
    correctionsHeading: "Corrections log",
    correctionsEntry: "2026-12-05 (Europe/Zurich): Place-name wording was revised.",
    translationMark: "translation",
    masterMark: "master",
    recordKind_multilateral_statement: "Multilateral statement (record only)",
    usG7: "US / G7 perspective",
    methodFormula: "For each direction × domain cell, on date t, sum published events whose occurred_at falls in [t−29, t].",
    methodRecency: "Age 0–7 days = 1.00; 8–14 = 0.70; 15–29 = 0.40; 30+ = 0.",
    methodMil: "Military magnitude: observation level 1=0, 2=4, 3=8, plus min(4, aircraft/10 + ships/5) when those counts appear in a primary quote. Carrier or territorial-sea tags add 6. Outlying-island indicator adds 5.",
    methodEcon: "Economic magnitude: export-control / ban / sanctions = 12; tariff or investigation = 8; official advisory record = 5.",
    methodOpinion: "Opinion/information magnitude: protest or demarche = 6; disinformation attribution = 4; other official statement = 3.",
    methodAuthority: "Source authority: the strongest Japan / Taiwan / US primary government source sets the confidence score (90). Extra copies add nothing. A Chinese government URL is labelled 中方表态 / PRC statement (China's own stated position). Those rows cite the official URL and are not treated as verified facts.",
    methodGate: "Publication gate: every number in assets must appear in a verbatim quote from the cited official source. Japan/Taiwan/US rows need a primary government URL. PRC statement rows need an official PRC government URL.",
    methodIndicators: "Starting taxonomy for China → Taiwan military (each observation level 1–3, 4 if a territorial-sea or carrier tag is present): travel information, naval deployment, coast guard activity, GPS interference, ADIZ activity, NOTAM, forward deployment, maritime militia, ro-ro / civilian ship requisition, outlying-island / airspace, subsea cables. An indicator without a verified official record in the last 30 days is shown as observation level 1 (no evidence), not as a guessed value.",
    methodEmpty: "If a v1 cell has no verifiable event, it is empty. The prototype does not invent rows for directions outside v1.",
    methodChinaRecord: "For China→Japan economic and opinion, a verified Chinese government publication of the measure or statement is stored as China's own stated position and, in this prototype, counts toward the cell index. Japan/Taiwan/US cards stay empty unless a matching primary exists. Military facts still require a Japan/Taiwan/US primary to be scored.",
    methodJcgDaily: "The China→Japan military index uses the JCG daily contiguous-zone and territorial-sea series instead of the monthly totals (contiguous-zone day = 1, territorial-sea day = +6). Monthly table events remain listed but are not scored.",
    methodRecord: "Japan→China and Taiwan→China are out of v1. The matrix has no rows or cells for them, no measures-and-posture views, and no empty placeholders that would imply coverage.",
    methodG7: "Multilateral texts such as a G7 foreign ministers’ joint statement belong to the Japan→China record and are not shown in v1.",
    methodIslands: "The map layer itself carries no island name. English body text uses “Diaoyutai / Senkaku Islands” at first mention and “the islands” thereafter. The legend lists the Japanese and Chinese names. Quotations keep the source’s original wording.",
    methodMaster: "Japanese is the master text. English and Traditional Chinese are translations, marked on each event as title_origin / summary_origin. Quotes are not translated.",
    methodObs: "The cell display is observation level 1–4 (30-day index 0→1, 1–14→2, 15–39→3, 40+→4). Evacuation- or warning-style wording is not used.",
    noticesLead: "Notices of change are on this site and via RSS only. We do not post on social media.",
    noticesEmpty: "There are no on-site alerts at this time.",
    rssToEmail: "You can turn the RSS feed into email yourself. This site does not send email.",
    weeklyLead: "A weekly summary, also published as RSS.",
    methodChannels: "Notices of change are on this site and via RSS only. We do not post on social media.",
    deferredHeading: "Indicators not yet calculated in v1",
    methodDeferred: "Freight and semiconductor indicators are not calculated in v1. They are listed below as not yet calculated.",
    methodFreight: "Freight",
    methodSemiconductors: "Semiconductors",
    methodNotYet: "not yet calculated",
    downloads: "Data",
    downloadJson: "events.json",
    downloadCsv: "events.csv",
    downloadScores: "scores.json",
    srcStatus: "Fetch result (this build)",
    statusOpened: "opened",
    statusPartial: "partial",
    statusBlocked: "blocked",
    prcStatement: "PRC statement",
    govTerms: "Government data keeps each source’s own terms (for example PDL1.0 for Joint Staff and Coast Guard). Site text is CC BY 4.0; code is MIT.",
    fetchPolicy: "Collectors identify themselves with DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me), obey robots.txt, wait at least 3 seconds between requests to the same host, and make at most 15 requests per host.",
    httpEvidence: "HTTP",
  },
};

const LANGS = ["ja", "zh-Hant", "en"];
const STORAGE_KEY = "pm-lang";
const PAGE_KEYS = {
  index: "navMatrix",
  events: "navEvents",
  notices: "navNotices",
  weekly: "navWeekly",
  method: "navMethod",
  sources: "navSources",
  health: "navHealth",
  about: "navAbout",
};

function detectLang() {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (LANGS.includes(saved)) return saved;
  return COPY_MASTER;
}

let LANG = detectLang();

function t(key) {
  return (COPY[LANG] && COPY[LANG][key]) || COPY[COPY_MASTER][key] || COPY.en[key] || key;
}

function locText(obj) {
  if (!obj) return "";
  if (typeof obj === "string") return obj;
  return obj[LANG] || obj.ja || obj.en || obj["zh-Hant"] || "";
}

function textOriginLabel(event, field) {
  const origin = (event && event[field + "_origin"]) || {};
  const master = (event && event.master_lang) || COPY_MASTER;
  if (LANG === master) return t("masterMark");
  if (origin[LANG] === "translation" || origin[LANG] === "machine_draft") return t("translationMark");
  return "";
}

function setLang(lang) {
  LANG = LANGS.includes(lang) ? lang : COPY_MASTER;
  localStorage.setItem(STORAGE_KEY, LANG);
  document.documentElement.lang = LANG === "zh-Hant" ? "zh-Hant" : LANG;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.getAttribute("data-i18n"));
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
  });
  document.querySelectorAll(".lang button").forEach((btn) => {
    btn.setAttribute("aria-pressed", btn.dataset.lang === LANG ? "true" : "false");
  });
  const page = document.body && document.body.dataset.page;
  if (page && PAGE_KEYS[page]) {
    document.title = `${t("brand")} — ${t(PAGE_KEYS[page])}`;
  } else {
    document.title = t("brand");
  }
  const author = document.querySelector('meta[name="author"]');
  if (author) author.setAttribute("content", t("desk"));
  document.dispatchEvent(new CustomEvent("pm-lang"));
}

function mountChrome(current) {
  const header = document.getElementById("chrome");
  header.innerHTML = `
    <div class="masthead">
      <div>
        <div class="brand-kicker" data-i18n="kicker"></div>
        <h1 class="brand-title" data-i18n="brand"></h1>
        <p class="byline" data-i18n="byline"></p>
        <p class="brand-sub" data-i18n="sub"></p>
      </div>
      <div class="lang" role="group" aria-label="language">
        <button type="button" data-lang="ja">日本語</button>
        <button type="button" data-lang="zh-Hant">繁體</button>
        <button type="button" data-lang="en">English</button>
      </div>
    </div>
    <aside class="legal-note" aria-label="disclaimer">
      <p data-i18n="legalDraft"></p>
    </aside>
    <nav class="nav">
      <a href="index.html" data-nav="index" data-i18n="navMatrix"></a>
      <a href="events.html" data-nav="events" data-i18n="navEvents"></a>
      <a href="alerts.html" data-nav="notices" data-i18n="navNotices"></a>
      <a href="weekly.html" data-nav="weekly" data-i18n="navWeekly"></a>
      <a href="methodology.html" data-nav="method" data-i18n="navMethod"></a>
      <a href="sources.html" data-nav="sources" data-i18n="navSources"></a>
      <a href="about.html" data-nav="about" data-i18n="navAbout"></a>
      <a href="health.html" data-nav="health" data-i18n="navHealth"></a>
    </nav>
    <p class="nav-scope" data-i18n="v1Scope"></p>
    <p class="disclaimer" data-i18n="disclaimer"></p>
  `;
  header.querySelectorAll(".lang button").forEach((btn) => {
    btn.addEventListener("click", () => setLang(btn.dataset.lang));
  });
  const link = header.querySelector(`[data-nav="${current}"]`);
  if (link) link.setAttribute("aria-current", "page");
  if (document.body) document.body.dataset.page = current;
  let author = document.querySelector('meta[name="author"]');
  if (!author) {
    author = document.createElement("meta");
    author.setAttribute("name", "author");
    document.head.appendChild(author);
  }
  const footer = document.querySelector("footer.footer");
  if (footer) {
    footer.removeAttribute("data-i18n");
    footer.innerHTML = `
      <p class="copyright" data-i18n="copyright"></p>
      <p data-i18n="reuse"></p>
      <p class="downloads"><span data-i18n="downloads"></span>:
        <a href="data/events.json">events.json</a> ·
        <a href="data/events.csv">events.csv</a> ·
        <a href="data/scores.json">scores.json</a> ·
        <a href="feed.xml">feed.xml</a> ·
        <a href="weekly.xml">weekly.xml</a></p>
      <p data-i18n="govTerms"></p>
      <aside class="legal-note" aria-label="disclaimer">
        <p data-i18n="legalDraft"></p>
      </aside>`;
  }
  setLang(LANG);
  if (author) author.setAttribute("content", t("desk"));
}
