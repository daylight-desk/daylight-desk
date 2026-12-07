const COPY_MASTER = "ja";

const COPY = {
  ja: {
    nextPlannedUpdate: "次回の更新予定",
    nextUnscheduled: "まだ予定されていません",
    dataStatusLabel: "データの状態",
    reloadData: "公開データを再読み込み",
    reloadNote: "再読み込みは公開済みデータの取得です。新しい資料の収集は行いません。",
    dataLoading: "公開データを読み込んでいます…",
    dataReady: "公開データを読み込みました。",
    dataFailed: "公開データを読み込めませんでした。接続を確認して再読み込みしてください。",
    dataRetained: "再読み込みに失敗しました。前回読み込んだデータを表示しています。",
    noticesFailed: "サイト内通知を読み込めませんでした。",
    dataUnknown: "更新時刻はデータに記載されていません。",
    navHistory: "歴史ページの収録範囲",
    historyIntro: "日付ごとの収録状況を示します。未収録は、活動がなかったことを示すものではありません。",
    historyDateUncertain: "日付不確定",
    historyLegendNote: "「日付不確定」は、記録はあるものの、どの日に該当するかを特定できないことを示します。「対象期間前」は、その日が、その系列の収録対象期間の開始日より前であることを示します。",
    historyCovered: "収録あり",
    historyMissing: "未収録",
    historyBefore: "対象期間前",
    historyFrom: "開始日",
    historyTo: "終了日",
    historyInvalid: "収録期間内で、開始日から終了日の順に指定してください。",
    historyLoadError: "収録範囲を読み込めませんでした。",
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
    navMatrix: "誰が誰に・分野別の動き",
    matrixHeading: "誰が誰に・分野別の動き",
    matrixHow: "行は「誰が誰に」向けた動き、列は軍事・経済・世論などの分野を示し、セルの色が濃いほど観察レベルが高く、セルを選ぶと詳しい記録と推移を表示します。",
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

    listEmpty: "条件に合う公開事象はありません。",
    otherSides: "他の側の公式説明は確認できていない。",
    evidenceNone: "証拠なし",
    eventLevel: "この記録の強さ",
    eventLevelHelp: "この1件の記録の強さを四つの段階で示します。通常は1、やや強い場合は2、強い場合は3、領海や空母の記録がある場合は4です。",
    confidenceHelp: "確信度は、日本・台湾・米国の一次政府情報源のうち最も強いものに付く値で、上限は90です。同じ内容の重複では増えません。",
    fetchRobots: "このページは robots.txt により取得していません。",
    healthPublished: "公開中の記録 {n} 件",
    healthParsed: "取り込めた記録 {n} 件",
    sector_defence: "防衛",
    sector_trade: "貿易",
    sector_foreign_affairs: "外交",
    sector_coast_guard: "海上保安・海巡",
    sector_cross_strait: "両岸",
    type_official: "公式",
    role_primary: "一次情報源",
    role_china_stated_position: "中国側の公式立場",
    methodFormulaEq: "指数(t) ＝ 各公式記録の「1件ごとの強さ × 新しさの係数」の合計を小数第一位に丸め、100を超えないようにした値",
    matrixLegend: "観察レベルは30日指数を1から4に分けた表示、30日指数の上限は100です。詳細は下の「？」または方法のページへ。",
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
    v1Scope: "第1版の対象は中→日と中→台のみです。日→中および台→中は第1版には含まれません。",
    tzSite: "Europe/Zurich",
    methodTz: "サイト上の時刻とビルド時刻はスイス時間（IANA Europe/Zurich。冬時間 CET は +01:00、夏時間 CEST は +02:00）です。情報源の事象日は情報源の暦日のまま残し、必要な場合は情報源の時帯を付します（日本は JST、台湾は UTC+8、米国は ET）。引用は情報源の原文のままです。",
    methodLead: "本サイト第1版は、中→日と中→台について日本・台湾・米国が公表した内容を記録します。当否は判定しません。日→中と台→中は掲載しません。",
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
    islandsAlso: "",
    geoLegendNote: "",
    correctionsHeading: "訂正記録",
    methodHistory: "算出方法と集計範囲の変更履歴",
    releaseHistory: "公開版の記録とダウンロード",
    releaseLead: "公開を確認した版を、公開日と短いコミット番号で記録しています。同日の別の版も区別できます。公開日とデータの基準日は別々に記載しています。この記録は全コミットの一覧ではなく、過去の公開版をすべて網羅するものでもありません。2026-12-06 より前の公開版は、この記録に含まれていません。",
    releaseSnapshotNote: "ZIP には、そのコミット時点のコードと収録データが含まれます。ダウンロードは固定版で、以後の更新は含みません。過去の版に含まれる公開記録も、その時点の内容です。公開記録は後のサイト更新で追記されることがあるため、記録の末尾が現在のサイトと同じ内容とは限りません。",
    releasePublished: "公開日",
    releaseDataAsOf: "データ基準日",
    releaseCommit: "固定コミット",
    releaseDownload: "この版のコードとデータをダウンロード（ZIP）",
    releaseLedger: "公開記録を読む（JSON）",
    releaseLoading: "公開記録を読み込んでいます。",
    releaseError: "公開記録を読み込めませんでした。下の JSON リンクからご覧ください。",
    releaseChangeCorrections: "訂正の連絡方法と、公表済みの数値を訂正する際の記録方法を明記しました。",
    releaseChangeEditions: "日本語・繁體中文・英語の各版を対等に扱う方針と、自動化ツールの使用を説明しました。",
    releaseChangeMetadata: "公開データと保存済みの記録から、言語の作成元や翻訳元を示す情報を削除しました。",
    releaseChangeStaleNotice: "「稼働」ページの表示時に、記録されたデータ更新時刻から36時間を超えている場合は注意書きを表示するようにしました。",
    releaseChangeMethodHistory: "「このサイト」ページに、算出方法と集計範囲の変更履歴を設けました。",
    methodInitial: "2026-12-05（Europe/Zurich）：初回公開。中国から台湾・日本への動きを対象に、直近30日間の記録から指数を算出する方式（rolling_30d_v1）を採用しました。初回のため、改定対象となる公表済みの指数はありません。",
    correctionPolicy: "訂正方針",
    correctionProcess: "誤りにお気づきの際は、該当ページと箇所を daylight.editor@proton.me までお知らせください。確認できた誤りは訂正します。公表済みの数値を訂正した場合は、訂正日と対象期間を示し、訂正前と訂正後の値を併記します。",
    staleUpdate: "前回のデータ更新から36時間を超えています。",
    correctionsEntry: "2026-12-05（Europe/Zurich）：地名の表記を改めた。",
    recordKind_multilateral_statement: "多国間声明（記録のみ）",
    usG7: "米国／G7の視点",
    methodFormula: "各セル（方向×領域）について、基準日 t から遡って29日以内に発生した公表記録を集計します。",
    methodRecency: "経過日数 0–7日は 1.00、8–14日は 0.70、15–29日は 0.40、30日以上は 0。",
    methodMil: "軍事の1件ごとの強さは、観察レベル1が0、2が4、3が8です。引用に機数・隻数がある場合は、機を10で、隻を5で割った値を足し、その加算は最大4です。空母または領海の記録があれば6を足し、離島の指標であれば5を足します。",
    methodEcon: "経済の1件ごとの強さ：輸出管理・禁止・制裁は12、関税または調査は8、注意喚起の公式記録は5です。",
    methodOpinion: "世論・情報の1件ごとの強さ：抗議または申し入れは6、偽情報の帰属は4、その他の公式声明は3です。",
    methodAuthority: "情報源の信頼：日本・台湾・米国の一次政府資料のうち最も強いものが確信度 90。重複は加点しない。中国政府のURLは「中国側の公式立場」と標し、公式URLを付します。事実としては扱いません。",
    methodGate: "公開条件：件数などの数値は、引用した公式文にそのまま含まれる必要があります。日本・台湾・米国の行には一次政府のURL、中国側の公式立場の行には中国政府の公式URLが必要です。",
    methodIndicators: "中→台軍事の出発点（各指標は観察レベル1–3、領土・空母の記録がある場合は4）：渡航情報、海軍展開、海警活動、GPS妨害、防空識別圏、NOTAM、前方展開、海上民兵、民間船徴用、離島・空域、海底ケーブル。過去30日に検証済みの公式記録がなければ観察レベル1（証拠なし）とし、推測しない。",
    methodEmpty: "第1版の対象セルで検証できる事象がなければ空です。対象外の方向の行は作りません。",
    methodChinaRecord: "中→日の経済・世論で、検証済みの中国政府公表（措置や談話そのもの）は「中国側の公式立場」として記録し、この試作ではセル指数に含めます。日本・台湾・米国のカードは一次資料が無い限り空欄です。軍事の事実関係の採点には、引き続き日本・台湾・米国の一次資料が必要です。",
    methodJcgDaily: "中→日軍事の指数は、海保月次の合計表ではなく、接続水域・領海の日次系列を使います（接続水域の日は1、領海の日は+6）。月次表の事象は一覧に残しますが採点しません。",
    methodRecord: "日→中および台→中は第1版の対象外です。「誰が誰に・分野別の動き」に行もセルも出さず、措置・態勢の記録も表示しません。「データなし」のプレースホルダも置きません。",
    methodG7: "G7外相共同声明などの多国間文書は日→中の記録に属するため、第1版では掲載しません。",
    methodIslands: "地図レイヤ自体には島名を書きません。日本語の本文・凡例では「尖閣諸島」とします。他言語の呼称は付けません。初出のあと本文では「当該諸島」とします。引用は情報源の原文のままです。",
    editionPolicy: "日本語版・繁體中文版・英語版は対等です。各版の記述に食い違いがあれば訂正します。引用は出典の言語のまま掲載します。",
    automationPolicy: "記録の収集・分類と各言語版の作成には、生成 AI を含む自動化ツールを使っています。記録は自動で収集・更新しています。一件ずつ人が確認する仕組みではないため、誤りが含まれることがあります。数値や引用は、リンク先の一次資料でお確かめください。誤りにお気づきの際は daylight.editor@proton.me までお知らせください。確認できた誤りは訂正します。",
    automationFooter: "記録は、生成 AI を含む自動化ツールで自動収集・更新しています。一件ずつ人が確認する仕組みではないため、誤りが含まれることがあります。",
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
    statusOpened: "ページを取得できた",
    statusPartial: "一部のみ取得",
    statusBlocked: "取得できず",
    prcStatement: "中国側の公式立場",
    govTerms: "政府データは各情報源の利用条件に従います（例：統幕・海保は PDL1.0）。サイトの文章は CC BY 4.0、コードは MIT です。",
    fetchPolicy: "収集プログラムは DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me) を名乗り、robots.txt に従い、同一ホストへの要求は3秒以上間隔を空け、1ホストあたり最大15回とします。",
    httpEvidence: "取得の結果",
  },
  "zh-Hant": {
    nextPlannedUpdate: "下次預定更新",
    nextUnscheduled: "尚未排定",
    dataStatusLabel: "資料狀態",
    reloadData: "重新載入公開資料",
    reloadNote: "重新載入僅取得已公開的資料，不會啟動新的資料蒐集。",
    dataLoading: "正在載入公開資料…",
    dataReady: "已載入公開資料。",
    dataFailed: "無法載入公開資料。請檢查連線後重新載入。",
    dataRetained: "重新載入失敗，目前顯示上次載入的資料。",
    noticesFailed: "無法載入站內通知。",
    dataUnknown: "資料未提供更新時間。",
    navHistory: "歷史頁面涵蓋範圍",
    historyIntro: "顯示每日涵蓋狀態。未收錄不代表當天沒有活動。",
    historyDateUncertain: "日期不確定",
    historyLegendNote: "「日期不確定」表示有紀錄，但無法確定紀錄屬於哪一天。「涵蓋期前」表示該日早於這組紀錄的涵蓋起始日。",
    historyCovered: "已收錄",
    historyMissing: "未收錄",
    historyBefore: "涵蓋期前",
    historyFrom: "開始日期",
    historyTo: "結束日期",
    historyInvalid: "請在涵蓋期間內依先後順序選擇起訖日期。",
    historyLoadError: "無法載入涵蓋範圍。",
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
    navMatrix: "誰對誰・分領域動態",
    matrixHeading: "誰對誰・分領域動態",
    matrixHow: "橫列表示「誰對誰」，直欄是軍事、經濟、輿論等領域，儲存格顏色愈深代表觀察等級愈高，點選儲存格可查看詳細紀錄與走勢。",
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

    listEmpty: "沒有符合條件的公開事件。",
    otherSides: "其他方面的官方說明尚未確認。",
    evidenceNone: "沒有證據",
    eventLevel: "此紀錄的強度",
    eventLevelHelp: "以四個等級表示這一件紀錄的強度。一般為1，稍強為2，強為3，有領海或航母紀錄時為4。",
    confidenceHelp: "確信度來自日本、臺灣、美國一次政府來源中最強者，上限為90。重複的同一內容不會加分。",
    fetchRobots: "此頁因 robots.txt 而未取得。",
    healthPublished: "公開中的紀錄 {n} 則",
    healthParsed: "已讀入的紀錄 {n} 則",
    sector_defence: "防衛",
    sector_trade: "貿易",
    sector_foreign_affairs: "外交",
    sector_coast_guard: "海巡／海保",
    sector_cross_strait: "兩岸",
    type_official: "官方",
    role_primary: "一次來源",
    role_china_stated_position: "中國自身表述的立場",
    methodFormulaEq: "指數(t) ＝ 將各官方紀錄的「每日強度 × 新近係數」加總，四捨五入至小數第一位，且不超過100",
    matrixLegend: "觀察等級是把30日指數分成1至4的顯示，30日指數上限為100。詳見下方「？」或方法頁。",
    indicators: "中→臺軍事十一項指標",
    latest: "最新已發布事件",
    empty: "此儲存格在視窗內沒有可核驗的官方事件。空白是刻意的。",
    none: "沒有找到對應的官方說明",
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
    v1Scope: "第1版僅涵蓋中→日與中→臺。日→中與臺→中不在第1版。",
    tzSite: "Europe/Zurich",
    methodTz: "本站顯示時刻與建置時刻使用瑞士時間（IANA Europe/Zurich；CET 為 +01:00，CEST 為 +02:00）。來源事件日期維持來源曆日，並在需要時標註來源時區（日本 JST、臺灣 UTC+8、美國 ET）。引文保留來源原文。",
    methodLead: "本站第1版記錄中→日與中→臺方面日本、臺灣與美國所公布的內容，不裁定誰對誰錯。日→中與臺→中不刊登。",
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
    islandsAlso: "",
    geoLegendNote: "",
    correctionsHeading: "更正紀錄",
    methodHistory: "計算方法與統計範圍變更紀錄",
    releaseHistory: "發布紀錄與下載",
    releaseLead: "已核對發布情形的版本，以發布日期和簡短提交編號記錄，同日發布的不同版本也能區分。發布日期與資料基準日分開標示。此處不是全部提交的清單，也未涵蓋所有過往發布的版本。2026-12-06 之前發布的版本未列入此紀錄。",
    releaseSnapshotNote: "ZIP 包含該次提交的程式碼和收錄資料，是固定快照，不含其後更新。舊版中的發布紀錄也保留當時內容。發布紀錄可能在後續網站更新時補入，因此最後一筆紀錄的內容不一定與目前網站相同。",
    releasePublished: "發布日期",
    releaseDataAsOf: "資料基準日",
    releaseCommit: "固定提交",
    releaseDownload: "下載此版程式碼與資料（ZIP）",
    releaseLedger: "閱讀發布紀錄（JSON）",
    releaseLoading: "正在載入發布紀錄。",
    releaseError: "無法載入發布紀錄，請使用下方 JSON 連結閱讀。",
    releaseChangeCorrections: "說明錯誤回報方式，以及更正已公布數值時的紀錄方式。",
    releaseChangeEditions: "說明日文、繁體中文與英文三個版本地位相同，以及自動化工具的使用情形。",
    releaseChangeMetadata: "從公開資料與已儲存紀錄中移除標示語言編寫來源或翻譯來源的資訊。",
    releaseChangeStaleNotice: "顯示「健康檢查」頁時，若距離紀錄中的資料更新時間已超過 36 小時，便顯示提示。",
    releaseChangeMethodHistory: "在「關於本站」頁新增計算方法與統計範圍變更紀錄。",
    methodInitial: "2026-12-05（Europe/Zurich）：首次發布。指數涵蓋中國對臺灣及日本的動向，依最近 30 天的紀錄計算（rolling_30d_v1）。這是首次發布，沒有先前公布的指數需要修訂。",
    correctionPolicy: "更正原則",
    correctionProcess: "如發現錯誤，請將網頁連結及錯誤所在寄至 daylight.editor@proton.me。經查證確有錯誤時，將予以更正。若更正已公布的數值，會註明更正日期及受影響的期間，並列出原值與更正後的數值。",
    staleUpdate: "距離上次資料更新已超過 36 小時。",
    correctionsEntry: "2026-12-05（Europe/Zurich）：已修訂地名用語。",
    recordKind_multilateral_statement: "多邊聲明（僅紀錄）",
    usG7: "美國／七大工業國視角",
    methodFormula: "每個方向×領域儲存格，在基準日 t，加總發生日落在 t 當日起算往前29日以內的已公布紀錄。",
    methodRecency: "經過日數 0–7 日為 1.00，8–14 日為 0.70，15–29 日為 0.40，30 日以上為 0。",
    methodMil: "軍事的每日強度：觀察等級1為0、2為4、3為8。引文中的架次或艘次，再加「架次÷10 + 艘次÷5」，此加算以4為上限。有航母或領海紀錄則再加6，外離島指標再加5。",
    methodEcon: "經濟的每日強度：出口管制、禁止或制裁為12，關稅或調查為8，官方提示紀錄為5。",
    methodOpinion: "輿論／資訊的每日強度：抗議或交涉為6，假訊息歸責為4，其他官方聲明為3。",
    methodAuthority: "來源權重：日本、臺灣、美國一次政府來源中最強者為確信度 90。重複不加分。中國政府網址僅作為「中國自身表述的立場」，不得單獨發布。",
    methodGate: "發布門檻：件數等數字必須出現在所引官方原文中。日本、臺灣或美國的列須有一次政府網址；中國自身表述的立場則須有中國政府的官方網址。",
    methodIndicators: "中→臺軍事起點分類（各指標觀察等級1–3，有領海或航母紀錄時為4）：渡航資訊、海軍部署、海警活動、GPS干擾、防空識別區、NOTAM、前進部署、海上民兵、商船／滾裝徵用、外離島／空域、海底電纜。過去30日無核驗紀錄則為觀察等級1（無證據），不臆測。",
    methodEmpty: "第1版涵蓋的儲存格若無可核驗事件則為空。不為範圍外的方向建列。",
    methodChinaRecord: "中→日經濟與輿論中，已核驗的中國政府公布（措施或談話本身）標為「中國自身表述的立場」，在本試作計入該格指數。日、臺、美卡片在無一次來源時維持空白。軍事事實的計分仍需日、臺或美一次來源。",
    methodJcgDaily: "中→日軍事指數使用海保連接水域／領海日次序列，而非月合計表（連接水域日=1，領海日=+6）。月表事件仍列出但不計分。",
    methodRecord: "日→中與臺→中不在第1版。「誰對誰・分領域動態」不列出該列或儲存格，也不顯示措施與態勢紀錄，不放「無資料」占位。",
    methodG7: "七大工業國外長聯合聲明等多邊文件屬日→中紀錄，第1版不刊登。",
    methodIslands: "地圖圖層本身不標島名。繁體中文的正文與圖例使用「釣魚臺列嶼」。不另列其他語言稱呼。首次之後正文用「該島群」。引文保留來源原文。",
    editionPolicy: "日文、繁體中文與英文三個版本地位相同。各版本的記述如有出入，本站將予以更正。引文保留來源使用的語言。",
    automationPolicy: "本站使用包括生成式 AI 在內的自動化工具蒐集紀錄、分類並編寫各語言版本。紀錄由系統自動蒐集與更新，未經人工逐筆核對，內容可能有誤。請循連結查閱第一手資料，核對數值與引文。如發現錯誤，請來信 daylight.editor@proton.me，經查證確有錯誤時，將予以更正。",
    automationFooter: "本站使用包括生成式 AI 在內的自動化工具自動蒐集與更新紀錄。紀錄未經人工逐筆核對，內容可能有誤。",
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
    statusOpened: "已取得頁面",
    statusPartial: "僅取得部分",
    statusBlocked: "未能取得",
    prcStatement: "中方表態",
    govTerms: "政府資料依各來源條款（例如統幕、海保為 PDL1.0）。本站文章為 CC BY 4.0，程式碼為 MIT。",
    fetchPolicy: "收集程式以 DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me) 表明身分，遵守 robots.txt，對同一主機的請求間隔至少 3 秒，每主機最多 15 次。",
    httpEvidence: "取得結果",
  },
  en: {
    nextPlannedUpdate: "Next planned update",
    nextUnscheduled: "Not yet scheduled",
    dataStatusLabel: "Data status",
    reloadData: "Reload published data",
    reloadNote: "Reload retrieves published data. It does not start a new collection.",
    dataLoading: "Loading published data…",
    dataReady: "Published data loaded.",
    dataFailed: "Published data could not be loaded. Check your connection and reload.",
    dataRetained: "Reload failed. Showing the last successfully loaded data.",
    noticesFailed: "Site notices could not be loaded.",
    dataUnknown: "No update timestamp is provided in the data.",
    navHistory: "Historical page coverage",
    historyIntro: "Coverage is shown by date. A gap in coverage does not imply that no activity occurred.",
    historyDateUncertain: "Date uncertain",
    historyLegendNote: "“Date uncertain” means a record exists, but its date cannot be determined. “Before coverage began” means the day falls before the start of coverage for that series.",
    historyCovered: "Covered",
    historyMissing: "Not covered",
    historyBefore: "Before coverage began",
    historyFrom: "From",
    historyTo: "To",
    historyInvalid: "Choose dates within the coverage period, with the start no later than the end.",
    historyLoadError: "Coverage could not be loaded.",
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
    navMatrix: "Who is pressing whom, by area",
    matrixHeading: "Who is pressing whom, by area",
    matrixHow: "Rows show who is pressing whom, columns are areas such as military, economic and opinion, and a darker cell means a higher observation level; select a cell to view its records and trend.",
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

    listEmpty: "No published events match these filters.",
    otherSides: "No official statement was found from the other sides.",
    evidenceNone: "No evidence",
    eventLevel: "This record’s intensity",
    eventLevelHelp: "The strength of this one record, on a scale of four. 1 is ordinary, 2 is somewhat strong, 3 is strong, and 4 is used when a territorial-sea or carrier record is present.",
    confidenceHelp: "Confidence is the score of the strongest Japan, Taiwan or US primary government source, with a maximum of 90. Extra copies of the same material do not add to it.",
    fetchRobots: "This page was not retrieved because robots.txt disallows it.",
    healthPublished: "{n} published records",
    healthParsed: "{n} records read",
    sector_defence: "Defence",
    sector_trade: "Trade",
    sector_foreign_affairs: "Foreign affairs",
    sector_coast_guard: "Coast guard",
    sector_cross_strait: "Cross-strait",
    type_official: "Official",
    role_primary: "Primary source",
    role_china_stated_position: "China's own stated position",
    methodFormulaEq: "index(t) = the rounded sum of each official record’s intensity × recency weight, capped at 100",
    matrixLegend: "Observation level is the 30-day index shown in four bands (1–4). The 30-day index is capped at 100. See the “?” below or the methodology page.",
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
    v1Scope: "Version 1 covers China→Japan and China→Taiwan only. Japan→China and Taiwan→China are not in version 1.",
    tzSite: "Europe/Zurich",
    methodTz: "Site-facing and build times use Swiss time (IANA Europe/Zurich; CET is +01:00, CEST is +02:00). Event dates from sources keep the source’s calendar date and are labelled with that source’s zone where relevant (Japan JST, Taiwan UTC+8, United States ET). Quotations keep the source’s original wording.",
    methodLead: "Version 1 records what Japan, Taiwan and the United States published on China→Japan and China→Taiwan. It does not decide who is right. Japan→China and Taiwan→China are not shown.",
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
    methodHistory: "Method and coverage history",
    releaseHistory: "Published versions and downloads",
    releaseLead: "Verified publications are recorded by publication date and short commit identifier, distinguishing releases made on the same day. The publication date is separate from the data reference date. This is neither a list of all commits nor a complete history of earlier publications. Versions published before 2026-12-06 are not listed.",
    releaseSnapshotNote: "Each ZIP contains the code and collected data at that fixed commit, without later updates. Release records inside older snapshots also reflect their own time. A publication may be recorded in a later site update, so the last entry need not match the current site content.",
    releasePublished: "Publication date",
    releaseDataAsOf: "Data reference date",
    releaseCommit: "Fixed commit",
    releaseDownload: "Download this version’s code and data (ZIP)",
    releaseLedger: "Read the publication records (JSON)",
    releaseLoading: "Loading publication records.",
    releaseError: "Publication records could not be loaded. Please use the JSON link below.",
    releaseChangeCorrections: "Explained how to report errors and how corrections to published figures are recorded.",
    releaseChangeEditions: "Explained the equal standing of Japanese, Traditional Chinese and English editions and the use of automated tools.",
    releaseChangeMetadata: "Removed language-origin and translation-origin metadata from public data and stored records.",
    releaseChangeStaleNotice: "When the Health page is displayed, a notice appears if more than 36 hours have elapsed since its recorded data update time.",
    releaseChangeMethodHistory: "Added a method and coverage history to the About page.",
    methodInitial: "2026-12-05 (Europe/Zurich): First public release. The index uses the preceding 30 days of records on developments from China toward Taiwan and Japan (rolling_30d_v1). There were no previously published index values to revise.",
    correctionPolicy: "Corrections policy",
    correctionProcess: "To report an error, email daylight.editor@proton.me with the page link and the passage or figure in question. We correct errors after verification. When a published figure is corrected, we give the correction date and the affected period and show both the original and corrected values.",
    staleUpdate: "More than 36 hours have passed since the last data update.",
    correctionsEntry: "2026-12-05 (Europe/Zurich): Place-name wording was revised.",
    recordKind_multilateral_statement: "Multilateral statement (record only)",
    usG7: "US / G7 perspective",
    methodFormula: "For each direction × domain cell, on date t, add the published records whose occurrence date falls in the 30 days up to t.",
    methodRecency: "Age 0–7 days = 1.00; 8–14 = 0.70; 15–29 = 0.40; 30+ = 0.",
    methodMil: "Military intensity: observation level 1 is 0, 2 is 4, and 3 is 8. If a primary quote gives aircraft or ship counts, add aircraft÷10 + ships÷5, up to 4. A carrier or territorial-sea record adds 6. The outlying-island indicator adds 5.",
    methodEcon: "Economic intensity: export-control, ban or sanctions = 12; tariff or investigation = 8; official advisory record = 5.",
    methodOpinion: "Opinion and information intensity: protest or demarche = 6; disinformation attribution = 4; other official statement = 3.",
    methodAuthority: "Source authority: the strongest Japan / Taiwan / US primary government source sets the confidence score (90). Extra copies add nothing. A Chinese government URL is labelled as China's own stated position (PRC statement). Those rows cite the official URL and are not treated as verified facts.",
    methodGate: "Publication gate: every number in the record must appear in a verbatim quote from the cited official source. Japan/Taiwan/US rows need a primary government URL. PRC statement rows need an official PRC government URL.",
    methodIndicators: "Starting taxonomy for China → Taiwan military (each observation level 1–3, 4 if a territorial-sea or carrier tag is present): travel information, naval deployment, coast guard activity, GPS interference, ADIZ activity, NOTAM, forward deployment, maritime militia, ro-ro / civilian ship requisition, outlying-island / airspace, subsea cables. An indicator without a verified official record in the last 30 days is shown as observation level 1 (no evidence), not as a guessed value.",
    methodEmpty: "If a v1 cell has no verifiable event, it is empty. The prototype does not invent rows for directions outside v1.",
    methodChinaRecord: "For China→Japan economic and opinion, a verified Chinese government publication of the measure or statement is stored as China's own stated position and, in this prototype, counts toward the cell index. Japan/Taiwan/US cards stay empty unless a matching primary exists. Military facts still require a Japan/Taiwan/US primary to be scored.",
    methodJcgDaily: "The China→Japan military index uses the JCG daily contiguous-zone and territorial-sea series instead of the monthly totals (contiguous-zone day = 1, territorial-sea day = +6). Monthly table events remain listed but are not scored.",
    methodRecord: "Japan→China and Taiwan→China are out of v1. The matrix has no rows or cells for them, no measures-and-posture views, and no empty placeholders that would imply coverage.",
    methodG7: "Multilateral texts such as a G7 foreign ministers’ joint statement belong to the Japan→China record and are not shown in v1.",
    methodIslands: "The map layer itself carries no island name. English body text uses “Diaoyutai / Senkaku Islands” at first mention and “the islands” thereafter. The legend lists the Japanese and Chinese names. Quotations keep the source’s original wording.",
    editionPolicy: "The Japanese, Traditional Chinese and English editions have equal standing. We correct discrepancies between editions and quote sources in their original language.",
    automationPolicy: "We use automated tools, including generative AI, to collect and classify records and prepare each language edition. Records are collected and updated automatically. They are not individually checked by a person and may contain errors. Follow the source links to check figures and quotations. Please report errors to daylight.editor@proton.me. We correct errors once verified.",
    automationFooter: "We use automated tools, including generative AI, to collect and update records automatically. Records are not individually checked by a person and may contain errors.",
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
    statusOpened: "Page retrieved",
    statusPartial: "Only part was retrieved",
    statusBlocked: "Could not retrieve",
    prcStatement: "PRC statement",
    govTerms: "Government data keeps each source’s own terms (for example PDL1.0 for Joint Staff and Coast Guard). Site text is CC BY 4.0; code is MIT.",
    fetchPolicy: "Collectors identify themselves with DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me), obey robots.txt, wait at least 3 seconds between requests to the same host, and make at most 15 requests per host.",
    httpEvidence: "Retrieval result",
  },
};

const LANGS = ["ja", "zh-Hant", "en"];
const STORAGE_KEY = "pm-lang";
const PAGE_KEYS = {
  index: "navMatrix",
  events: "navEvents",
  history: "navHistory",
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
  for (const pack of [COPY[LANG], COPY[COPY_MASTER], COPY.en]) {
    if (pack && Object.prototype.hasOwnProperty.call(pack, key) && pack[key] != null) {
      return pack[key];
    }
  }
  return key;
}

function locText(obj) {
  if (!obj) return "";
  if (typeof obj === "string") return obj;
  return obj[LANG] || obj.ja || obj.en || obj["zh-Hant"] || "";
}

function setLang(lang) {
  LANG = LANGS.includes(lang) ? lang : COPY_MASTER;
  localStorage.setItem(STORAGE_KEY, LANG);
  document.documentElement.lang = LANG === "zh-Hant" ? "zh-Hant" : LANG;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const val = t(el.getAttribute("data-i18n"));
    el.textContent = val;
    if (val) el.removeAttribute("hidden");
    else el.setAttribute("hidden", "");
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    el.setAttribute("placeholder", t(el.getAttribute("data-i18n-placeholder")));
  });
  document.querySelectorAll("[data-i18n-label]").forEach(el => {
    el.setAttribute("aria-label", t(el.dataset.i18nLabel));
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
      <div class="lang" role="group" aria-label="Language / 語言 / 言語">
        <button type="button" data-lang="en" lang="en" aria-label="English">EN</button>
        <span aria-hidden="true">｜</span>
        <button type="button" data-lang="zh-Hant" lang="zh-Hant" aria-label="繁體中文">CN</button>
        <span aria-hidden="true">｜</span>
        <button type="button" data-lang="ja" lang="ja" aria-label="日本語">JP</button>
      </div>
    </div>
    <aside class="legal-note" aria-label="disclaimer">
      <p data-i18n="legalDraft"></p>
    </aside>
    <nav class="nav">
      <a href="index.html" data-nav="index" data-i18n="navMatrix"></a>
      <a href="events.html" data-nav="events" data-i18n="navEvents"></a>
      <a href="history.html" data-nav="history" data-i18n="navHistory"></a>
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
  const feedHead = document.head;
  const feeds = [
    ["feed.xml", "ja"],
    ["feed-zh-Hant.xml", "zh-Hant"],
    ["feed-en.xml", "en"],
  ];
  feeds.forEach(([href, hreflang]) => {
    if (document.querySelector(`link[rel="alternate"][href="${href}"]`)) return;
    const link = document.createElement("link");
    link.rel = "alternate";
    link.type = "application/rss+xml";
    link.href = href;
    link.hreflang = hreflang;
    feedHead.appendChild(link);
  });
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
      <p data-i18n="automationFooter"></p>
      <p data-i18n="reuse"></p>
      <p class="downloads"><span data-i18n="downloads"></span>:
        <a href="data/events.json">events.json</a> ·
        <a href="data/events.csv">events.csv</a> ·
        <a href="data/scores.json">scores.json</a> ·
        <a href="feed.xml">feed.xml</a> ·
        <a href="feed-zh-Hant.xml">feed-zh-Hant.xml</a> ·
        <a href="feed-en.xml">feed-en.xml</a> ·
        <a href="weekly.xml">weekly.xml</a> ·
        <a href="weekly-zh-Hant.xml">weekly-zh-Hant.xml</a> ·
        <a href="weekly-en.xml">weekly-en.xml</a></p>
      <p data-i18n="govTerms"></p>
      <p class="place-note"><span data-i18n="geoLegendLabel"></span>：<span data-i18n="islandsTriple"></span>。 <span data-i18n="islandsAlso"></span> <span data-i18n="geoLegendNote"></span></p>
      <aside class="legal-note" aria-label="disclaimer">
        <p data-i18n="legalDraft"></p>
      </aside>`;
  }
  setLang(LANG);
  if (author) author.setAttribute("content", t("desk"));
}
