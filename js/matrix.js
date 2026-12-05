let DATA, SCORES, NOTICES, selected = { direction: "china_taiwan", domain: "military" };

function isRecordCell(cell) {
  return cell && cell.view === "record";
}

function renderMatrix() {
  const root = document.getElementById("matrix");
  const heads = [`<div class="head"></div>`, ...DOMS.map((d) => `<div class="head">${t("domain_" + d)}</div>`)].join("");
  const rows = DIRS.map((dir) => {
    const side = `<div class="side">${t("dir_" + dir)}</div>`;
    const cells = DOMS.map((dom) => {
      const cell = cellOf(SCORES, dir, dom);
      const record = isRecordCell(cell);
      const n = eventsFor(DATA, dir, dom).length;
      const on = selected.direction === dir && selected.domain === dom;
      const level = cell && cell.observation_level;
      const inner = record
        ? `<div class="k">${t("recordView")}</div>
           <div class="v record-v">${t("recordCoverage")}</div>
           <div class="meta">${t("records")} ${n}${t("events")}</div>`
        : `<div class="k">${t("obsLevel")}</div>
           <div class="v ${obsClass(level)}">${level || 1}</div>
           <div class="meta">${t("index")} ${cell && cell.index != null ? cell.index : 0} · ${n}${t("events")}</div>
           <div class="fill" style="width:${Math.min(100, (cell && cell.index) || 0)}%"></div>`;
      return `<button type="button" class="cell${record ? " record" : ""}" data-dir="${dir}" data-dom="${dom}" aria-selected="${on}">${inner}</button>`;
    }).join("");
    return side + cells;
  }).join("");
  root.innerHTML = heads + rows;
  root.querySelectorAll(".cell").forEach((btn) => {
    btn.addEventListener("click", () => {
      selected = { direction: btn.dataset.dir, domain: btn.dataset.dom };
      renderAll();
    });
  });
}

function renderIndicators() {
  const box = document.getElementById("indicators");
  const status = currentIndicators(DATA.events, SCORES.as_of);
  box.innerHTML = INDICATORS.map(([id]) => {
    const g = status[id];
    const when = g.date ? ` · ${g.date}` : "";
    return `<div class="ind"><div class="${obsClass(g.level)}">${obsLabel(g.level)}</div><div>${indicatorLabel(id)}</div><div class="meta">${when}</div></div>`;
  }).join("");
}

function renderGeo() {
  const el = document.getElementById("geo-note");
  if (!el) return;
  el.innerHTML = `
    <div class="map-layer">
      <div class="map-layer-label">${t("geoLayer")}</div>
      <div class="map-layer-canvas" aria-hidden="true"></div>
    </div>
    <div class="map-legend">
      <div class="map-legend-k">${t("geoLegendLabel")}</div>
      <div>${t("islandsTriple")}</div>
      <div class="map-legend-note">${t("islandsAlso")}</div>
      <div class="map-legend-note">${t("geoLegendNote")}</div>
    </div>`;
}

function renderDetail() {
  const cell = cellOf(SCORES, selected.direction, selected.domain);
  const list = eventsFor(DATA, selected.direction, selected.domain);
  const record = isRecordCell(cell);
  const level = cell && cell.observation_level;
  document.getElementById("sel-title").textContent = record
    ? `${t("dir_" + selected.direction)} · ${t("domain_" + selected.domain)} · ${t("recordView")}`
    : `${t("dir_" + selected.direction)} · ${t("domain_" + selected.domain)} · ${t("obsLevel")} ${level || 1}`;
  const coverage = document.getElementById("coverage");
  if (coverage) {
    coverage.textContent = record ? t("recordCoverage") : `${t("index")} ${cell && cell.index != null ? cell.index : 0}`;
    coverage.hidden = false;
  }
  const trendLabel = document.getElementById("trend-label");
  if (trendLabel) trendLabel.textContent = record ? t("trendRecord") : t("trend");
  const trend = document.getElementById("trend");
  const series = cell ? cell.trend : [];
  if (record) {
    const max = Math.max(1, ...series.map((p) => p.event_count || 0));
    trend.innerHTML = series.map((p) => `<span title="${p.date}: ${p.event_count || 0}" style="height:${((p.event_count || 0) / max) * 100}%"></span>`).join("");
  } else {
    const max = Math.max(1, ...series.map((p) => p.index || 0));
    trend.innerHTML = series.map((p) => `<span title="${p.date}: ${p.index}" style="height:${((p.index || 0) / max) * 100}%"></span>`).join("");
  }
  const heat = document.getElementById("heat");
  const daily = cell ? cell.daily : [];
  heat.innerHTML = daily.map((p) => {
    const v = p.magnitude <= 0 ? 0 : p.magnitude < 5 ? 1 : p.magnitude < 12 ? 2 : p.magnitude < 20 ? 3 : 4;
    return `<i data-v="${v}" title="${p.date}: ${p.magnitude}"></i>`;
  }).join("");
  renderJcgChart(selected.direction === "china_japan" && selected.domain === "military");
  const recent = document.getElementById("recent");
  if (!list.length) {
    recent.innerHTML = `<div class="empty">${t("empty")}</div>`;
    return;
  }
  recent.innerHTML = `<table><thead><tr><th>${t("occurred")}</th><th></th><th>${t("sources")}</th></tr></thead><tbody>${
    list.slice(0, 12).map((e) => {
      const src = (e.sources || []).find((s) => s.role === "primary");
      const href = src ? safeUrl(src.url) : null;
      const extra = e.record_kind ? ` <span class="chip">${t("recordKind_" + e.record_kind) || e.record_kind}</span>` : "";
      return `<tr><td>${formatSourceDate(e.occurred_at, e.occurred_at_zone)}</td><td><a href="event.html?id=${encodeURIComponent(e.id)}">${locText(e.title)}</a>${extra}</td><td>${href ? `<a href="${href}" rel="noopener noreferrer">${src.publisher}</a>` : ""}</td></tr>`;
    }).join("")
  }</tbody></table>`;
}

function renderJcgChart(on) {
  const block = document.getElementById("jcg-block");
  const chart = document.getElementById("jcg-chart");
  if (!block || !chart) return;
  const series = (SCORES && SCORES.jcg_daily) || [];
  if (!on || !series.length) {
    block.hidden = true;
    chart.innerHTML = "";
    return;
  }
  block.hidden = false;
  const maxC = Math.max(1, ...series.map((p) => p.contiguous_zone_ships || 0));
  const maxT = Math.max(1, ...series.map((p) => p.territorial_sea_ships || 0));
  const contig = series.map((p) => {
    const h = ((p.contiguous_zone_ships || 0) / maxC) * 100;
    return `<span title="${p.date}: ${p.contiguous_zone_ships} · ${t("islandsTriple")}" style="height:${h}%"></span>`;
  }).join("");
  const terr = series.map((p) => {
    const h = ((p.territorial_sea_ships || 0) / maxT) * 100;
    return `<span title="${p.date}: ${p.territorial_sea_ships} · ${t("islandsTriple")}" style="height:${h}%"></span>`;
  }).join("");
  chart.innerHTML = `
    <div class="jcg-legend">${t("jcgContig")}</div>
    <div class="jcg-row">${contig}</div>
    <div class="jcg-legend">${t("jcgTerr")}</div>
    <div class="jcg-row terr">${terr}</div>`;
}

function renderNoticesStrip() {
  const el = document.getElementById("notices-strip");
  if (!el) return;
  const items = (NOTICES && NOTICES.items) || [];
  if (!items.length) {
    el.hidden = true;
    el.innerHTML = "";
    return;
  }
  el.hidden = false;
  const preview = items
    .slice(0, 3)
    .map((item) => `<li><a href="${item.href || "alerts.html"}">${locText(item.title)}</a></li>`)
    .join("");
  el.innerHTML = `<h3><a href="alerts.html">${t("navNotices")}</a></h3>
    <p>${t("noticesLead")}</p>
    <ul>${preview}</ul>`;
}

function renderAll() {
  document.getElementById("asof").textContent = `${t("asOf")} ${formatAsOf(SCORES.as_of, SCORES.as_of_timezone || DATA.as_of_timezone)} · ${t("updated")} ${formatSiteStamp(DATA.updated_at)}`;
  renderNoticesStrip();
  renderGeo();
  renderMatrix();
  renderIndicators();
  renderDetail();
}

async function boot() {
  mountChrome("index");
  DATA = await loadJSON("data/events.json");
  SCORES = await loadJSON("data/scores.json");
  try {
    NOTICES = await loadJSON("data/alerts.json");
  } catch (err) {
    NOTICES = { items: [] };
  }
  const q = new URLSearchParams(location.search);
  if (isPublicDirection(q.get("dir")) && DOMS.includes(q.get("dom"))) {
    selected = { direction: q.get("dir"), domain: q.get("dom") };
  }
  renderAll();
  document.addEventListener("pm-lang", renderAll);
}

boot().catch((err) => {
  document.getElementById("matrix").textContent = String(err);
});
