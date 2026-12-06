# Pressure Monitor

A static ledger in three equal language versions (日本語, 繁體中文 and English) of **recorded official evidence** of military, economic and opinion/information pressure. None is designated as the master text or a translation.

**v1 (MVP)** covers two directions only:

- China → Taiwan
- China → Japan

Japan → China and Taiwan → China are **not in v1**. Public pages do not show those rows, cells, or measures-and-posture views, and do not leave empty placeholders that would imply coverage. Schema and collector paths for those directions stay dormant.

It does **not** measure intent, capability, or truth. Chinese government statements are stored only as a labelled counterpart (“China's own stated position”) and are never the sole evidence for a published row.

Editorial byline: **Daylight Desk** (日本語：デイライト・デスク). Traditional Chinese pages use the English name; there is no Chinese-language name yet.

**Licenses:** code is [MIT](LICENSE) (copyright holder Daylight Desk, 2026). Articles, summaries and derived data are [CC BY 4.0](LICENSE-CONTENT). Do not add analytics.

## Publication records and fixed downloads

The About page renders `releases.json`, the single list of verified publications.
Reader-facing labels and change descriptions live in all three packs in
`js/i18n.js`; each record refers to those description keys. This is publication
history, not a commit log. The first entry records the verified publication of
`5cf1adfe98391363254d467d3063e57451a69b51` on 2026-12-06 (Europe/Zurich),
with data referenced to 2026-12-05. It makes no claim about the publication dates
of other commits. The existing method and corrections histories remain separate.

For each future actual publication, retain the preceding records and append one
record after the deployed full commit and publication date have been verified.
Include `published_on` (Europe/Zurich calendar date), the full 40-character `commit`,
`data_as_of` from that version's generated scores, and `changes` keys describing
substantive differences from the preceding recorded publication in all three
language packs. Keep records in publication order, oldest first. These
descriptions are part of each historical record: retain keys used by older entries
and add new keys for later changes rather than rewriting those descriptions. The
displayed identifier is the publication date plus the first seven commit characters; the
full SHA resolves any ambiguity and pins both the commit link and ZIP download.
Two actual publications on the same day have separate commit identifiers. Do not
create a version for an unchanged tree, infer deployment from a commit alone, or
replace earlier records with a rolling description of the latest version.

A publication is recorded in a subsequent reviewed site update. Its record refers
to the already published commit, never to the commit containing its own record.
This avoids self-referential hashes. There may therefore be a gap between a site
publication and its entry in the ledger; neither the last entry nor an archived
copy of this ledger is labelled as the current or latest site. Every snapshot
preserves its own files and the history available at that time. Review and publish
ledger updates through the existing approved process; these instructions add no
automation, tags, release objects or changes to publication permissions.

The ZIP is the repository tree at the full fixed SHA, including code and collected
data. It does not include later corrections or the repository's full Git history.
Serve its extracted root with a normal static HTTP server to view it; opening an
HTML file directly is insufficient for JSON loading.

## Architecture

No backend. A collector writes JSON; the browser reads JSON.

```
collectors/          deterministic fetchers → data/queue/pending.json
data/queue/          human review (approve / reject)
data/seed_events.json
python3 -m collectors publish
        → data/events.json
        → data/scores.json
        → data/health.json
        → feed.xml
        → weekly.xml
        → data/alerts.json
        → data/weekly.json
index.html …         static pages (no tracker, no CDN fonts, no social posting)
```

One published row is one direction × domain event, not one article. Staged publishing: fetchers never write `events.json`. Optional LLM extraction is off unless `PRESSURE_MONITOR_LLM=1` (API key from the environment only; none in the repo).

## Time zone

Site-facing clocks, JSON export timestamps, RSS `lastBuildDate`, and build metadata use **IANA `Europe/Zurich`** (CET `+01:00` / CEST `+02:00`). `python3 -m collectors check-tz` is an allowlist: those generated timestamps must carry a Zurich offset, or a source-event date must carry an explicit source-zone label.

Event dates from sources keep the source calendar date and are labelled with the source’s own zone where relevant (Japan `JST`, Taiwan `UTC+8`, United States `ET`). Quotations keep the source’s original wording.

Git commits in this repo should use `TZ=Europe/Zurich` (see `git-local.config`).

## Run the site locally

```bash
python3 -m collectors serve --port 8080
# open http://127.0.0.1:8080/
```

Or any static server from the repository root.

## Collectors

Install PDF text extraction (Joint Staff and Coast Guard PDFs):

```bash
python3 -m pip install -r requirements.txt
```

```bash
python3 -m collectors fetch
python3 -m collectors fetch --only japan_jcg
```

Fetchers (v1 first batch, last ~60 days). Collectors identify themselves with `DaylightDeskCollector/1.0 (+https://daylight-desk.pages.dev/sources.html; daylight.desk@proton.me)`, obey `robots.txt`, wait at least 3 seconds between requests to the same host, and make at most 15 requests per host. Raw snapshots are stored under `data/raw/` with SHA-256 and a UTC fetch time. Only rows with an official government URL are published. PRC government texts are labelled 中方表态 / PRC statement.

| Source | What it reads | Output |
| --- | --- | --- |
| Taiwan MND | `mnd.gov.tw` PLA-activity list and articles | queue candidates |
| Japan Joint Staff Office | press list (or a third-party archive of that list) and official PDFs | queue candidates |
| Japan Coast Guard | monthly `data_R8_m.pdf` plus the index page | queue candidates |
| Taiwan Coast Guard | news RSS; titles naming PRC coast-guard activity | queue candidates |
| Japan MAFF | pages on PRC import rules | queue candidates |
| Taiwan MOFA | statements RSS | queue candidates |
| Japan Customs | trade-statistics announcement page | queue candidates |
| Taiwan MOF | export-value CSV | queue candidates |
| PRC MFA | regular press conferences (PRC statement) | queue candidates |
| PRC TAO | press conferences (PRC statement) | queue candidates |
| PRC MOFCOM | spokesman pages (PRC statement; skipped when robots.txt disallows) | queue candidates |

Per-source opened / partial / blocked status with HTTP evidence is written to `data/sources_status.json` and shown on the sources page. JSON and CSV downloads are linked in the footer.

If a listing URL is blocked, the collector records the HTTP evidence and does not invent rows.

## Review queue → `events.json`

```bash
python3 -m collectors review list
python3 -m collectors review approve --id <id>
python3 -m collectors review reject --id <id> --note "numbers not in quote"
python3 -m collectors publish
```

Import extra seed events (same schema as `data/seed_events.json`) into the review queue — they are **not** published:

```bash
python3 -m collectors import --file data/import/extra.example.json
python3 -m collectors ingest-cn-jp --file /path/to/cn_jp_seed_events.json --jcg /path/to/cn_jp_jcg_daily.json
```

`ingest-cn-jp` maps the inbox schema, loads all rows into the review queue, approves verified non-duplicates, leaves unverified rows in the queue, copies the JCG daily series, and publishes. Extra fields `additional_source_urls` and `report_dates` are kept.

`publish` validates every row:

1. At least one Japan / Taiwan / US primary government URL and publication date.
2. Every integer in `assets` appears in a verbatim quote from that primary source (whitespace and full-width digits normalised).
3. A China-only source cannot pass the gate.

Seeded, already-reviewed events live in `data/seed_events.json` and are included at publish time.

Rebuild seed JSON after editing `collectors/build_seed.py`:

```bash
python3 -m collectors.build_seed
python3 -m collectors publish
```

## Scoring formula (`rolling_30d_v1`) and observation levels

China → Taiwan and China → Japan cells are scored. Japan → China and Taiwan → China are out of v1 (not shown). Internally they remain an unscored record so collectors can stay dormant without a schema break.

Display uses a neutral **observation level 1–4** (観察レベル / 觀察等級). Evacuation-style wording is not used.

For scored cells, on date *t*:

```
index(t) = min(100, round( Σ magnitude(e) × recency(age) ))
```

over published, score-eligible events in that cell with `occurred_at` in `[t-29, t]`.

Observation level: index 0 → 1; 1–14 → 2; 15–39 → 3; 40+ → 4.

| Age (days) | recency |
| ---: | ---: |
| 0–7 | 1.00 |
| 8–14 | 0.70 |
| 15–29 | 0.40 |
| ≥30 | 0 |

Military magnitude: observation level 1=0, 2=4, 3=8, plus `min(4, aircraft/10 + ships/5)` when those counts are quoted. Carrier or territorial-sea tag +6. Outlying-island indicator +5.

Economic: export-control / ban / sanctions 12; tariff or investigation 8; official advisory record 5.

Opinion: protest/demarche 6; disinformation attribution 4; other official statement 3.

**G7 / multilateral statements** belong to the Japan→China record and are not shown in v1.

Source authority (confidence chip): the strongest JP/TW/US primary source sets 90. Echoes add nothing.

The map layer itself carries no island name. Japanese pages use only 尖閣諸島, with no annotation of other names. Traditional Chinese pages use only 釣魚臺列嶼, with no annotation of other names. English first mention is Diaoyutai / Senkaku Islands, later mentions the islands; the English legend lists the Japanese and Chinese names. Quotations keep the source’s original wording.

China → Taiwan military also shows eleven indicators (observation level 1–4): travel information, naval deployment, coast guard activity, GPS interference, ADIZ activity, NOTAM, forward deployment, maritime militia, ro-ro/civilian ship requisition, outlying-island/airspace, subsea cables. Missing evidence is observation level 1, not invented. Freight and semiconductor indicators are **not yet calculated** in v1; they are listed on the method page only.

Notices of change are **on this site and via RSS only**. There is no social posting. A weekly summary page is published as `weekly.html` / `weekly.xml`. Readers can turn the RSS feed into email themselves; this site does not send email.

Titles and summaries have three equal language versions. Events, queue records and seed records contain no master-language or translation-origin metadata.

## Tests

```bash
python3 -m unittest tests/test_score.py
```

## Privacy

The tree contains no personal names, emails, device identifiers, or local paths of the operator. Collector logs must not paste source-page contact bylines into `events.json`.
