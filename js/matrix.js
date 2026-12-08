let DATA, SCORES, NOTICES, CHECKS, selected = { direction: "china_taiwan", domain: "military" };
DailyChecks.render(document.getElementById("daily-checks"), null);
DailyChecks.watch(document.getElementById("daily-checks"), () => CHECKS);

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
           <div class="v ${obsClass(level)}">${formatScale(level || 1, OBS_LEVEL_MAX)}</div>
           <div class="meta">${t("index")} ${formatScale(cell && cell.index != null ? cell.index : 0, INDEX_MAX)} · ${n}${t("events")}</div>
           <div class="fill" style="width:${Math.min(100, (cell && cell.index) || 0)}%"></div>`;
      return `<button type="button" class="cell${record ? " record" : ""}" data-dir="${dir}" data-dom="${dom}" aria-pressed="${on}">${inner}</button>`;
    }).join("");
    return side + cells;
  }).join("");
  root.innerHTML = heads + rows;
  root.querySelectorAll(".cell").forEach((btn) => {
    btn.addEventListener("click", () => {
      selected = { direction: btn.dataset.dir, domain: btn.dataset.dom };
      renderAll();
      root.querySelector(`[data-dir="${selected.direction}"][data-dom="${selected.domain}"]`).focus();
    });
  });
  let note = document.getElementById("matrix-legend");
  if (!note) {
    note = document.createElement("p");
    note.id = "matrix-legend";
    note.className = "matrix-legend";
    root.insertAdjacentElement("afterend", note);
  }
  note.textContent = t("matrixLegend");
}

function renderIndicators() {
  const box = document.getElementById("indicators");
  const status = currentIndicators(DATA.events, SCORES.as_of);
  box.innerHTML = INDICATORS.map(([id]) => {
    const g = status[id];
    const empty = !g.date;
    const when = empty ? t("evidenceNone") : g.date;
    return `<div class="ind"><div class="${obsClass(g.level)}">${t("obsLevel")} ${formatScale(g.level || 1, OBS_LEVEL_MAX)}</div><div>${indicatorLabel(id)}</div><div class="meta">${when}</div></div>`;
  }).join("");
}


function renderDetail() {
  const cell = cellOf(SCORES, selected.direction, selected.domain);
  const list = eventsFor(DATA, selected.direction, selected.domain);
  const record = isRecordCell(cell);
  const level = cell && cell.observation_level;
  const heading = `${t("dir_" + selected.direction)} · ${t("domain_" + selected.domain)}`;
  document.getElementById("sel-title").textContent = record
    ? `${heading} · ${t("recordView")}`
    : heading;
  const stats = document.getElementById("cell-stats");
  if (stats) {
    if (record) {
      stats.innerHTML = "";
      stats.hidden = true;
    } else {
      const idx = cell && cell.index != null ? cell.index : 0;
      stats.hidden = false;
      stats.innerHTML = `
        <div class="metric">
          <div class="metric-k">${t("obsLevel")}</div>
          <div class="metric-row">
            <span class="metric-v ${obsClass(level)}">${formatScale(level || 1, OBS_LEVEL_MAX)}</span>
            ${metricHint("obs-hint", t("obsHelp"))}
          </div>
        </div>
        <div class="metric">
          <div class="metric-k">${t("index")}</div>
          <div class="metric-row">
            <span class="metric-v">${formatScale(idx, INDEX_MAX)}</span>
            ${metricHint("index-hint", t("indexHelp"))}
          </div>
        </div>`;
      bindHintButtons(stats);
    }
  }
  const coverage = document.getElementById("coverage");
  if (coverage) {
    coverage.textContent = record ? t("recordCoverage") : "";
    coverage.hidden = !record;
  }
  const trendLabel = document.getElementById("trend-label");
  if (trendLabel) trendLabel.textContent = record ? t("trendRecord") : t("trend");
  const trend = document.getElementById("trend");
  const series = cell ? cell.trend : [];
  const valueOf = (p) => (record ? (p.event_count || 0) : (p.index || 0));
  const scaleMax = record ? Math.max(1, ...series.map(valueOf)) : INDEX_MAX;
  const trendMaxEl = document.getElementById("trend-max");
  if (trendMaxEl) trendMaxEl.textContent = String(scaleMax);
  const trendStart = document.getElementById("trend-start");
  const trendEnd = document.getElementById("trend-end");
  if (trendStart) trendStart.textContent = series.length ? series[0].date : "";
  if (trendEnd) trendEnd.textContent = series.length ? series[series.length - 1].date : "";
  const plot = document.getElementById("trend-plot");
  if (plot) {
    const first = series.length ? series[0].date : "";
    const last = series.length ? series[series.length - 1].date : "";
    const kind = record ? t("trendRecord") : t("trend");
    plot.setAttribute("role", "img");
    plot.setAttribute("aria-label", `${kind}. ${first} → ${last}. ${t("heatLegendDir")}. 0–${scaleMax}.`);
  }
  trend.innerHTML = series.map((p) => {
    const val = valueOf(p);
    const h = (val / scaleMax) * 100;
    return `<span title="${p.date}: ${val}" style="height:${h}%"></span>`;
  }).join("");
  const heat = document.getElementById("heat");
  const daily = cell ? cell.daily : [];
  const heatFirst = daily.length ? daily[0].date : "";
  const heatLast = daily.length ? daily[daily.length - 1].date : "";
  heat.setAttribute("role", "img");
  heat.setAttribute("aria-label", `${t("heat")}. ${heatFirst} → ${heatLast}. ${t("heatLegendDir")}.`);
  heat.innerHTML = daily.map((p) => {
    const v = heatBucket(p.magnitude);
    const label = `${p.date}: ${p.magnitude}`;
    return `<span data-v="${v}" title="${label}" aria-label="${label}"></span>`;
  }).join("");
  const meta = document.getElementById("heat-meta");
  if (meta) {
    const swatches = [0, 1, 2, 3, 4].map((v) =>
      `<span class="heat-swatch"><span data-v="${v}" aria-hidden="true"></span>${t("heatBucket" + v)}</span>`
    ).join("");
    meta.innerHTML = `
      <div class="heat-legend" aria-label="${t("heat")}">
        ${swatches}
      </div>
      <p class="heat-axis">${heatFirst} → ${heatLast} · ${t("heatLegendDir")}</p>`;
  }
  renderJcgChart(selected.direction === "china_japan" && selected.domain === "military");
  const recent = document.getElementById("recent");
  if (!list.length) {
    recent.innerHTML = `<div class="empty">${t("empty")}</div>`;
    return;
  }
  recent.innerHTML = `<table role="table"><thead role="rowgroup"><tr role="row"><th id="recent-date" scope="col">${t("occurred")}</th><th id="recent-event" scope="col">${t("navEvents")}</th><th id="recent-source" scope="col">${t("sources")}</th></tr></thead><tbody role="rowgroup">${
    list.slice(0, 12).map((e) => {
      const src = (e.sources || []).find((s) => s.role === "primary");
      const href = src ? safeUrl(src.url) : null;
      const extra = e.record_kind ? ` <span class="chip">${t("recordKind_" + e.record_kind) || e.record_kind}</span>` : "";
      return `<tr role="row"><td role="cell" headers="recent-date">${formatSourceDate(e.occurred_at, e.occurred_at_zone)}</td><td role="cell" headers="recent-event"><a href="event.html?id=${encodeURIComponent(e.id)}">${locText(e.title)}</a>${extra}</td><td role="cell" headers="recent-source" data-label="${t("sources")}">${href ? `<a href="${href}" rel="noopener noreferrer">${src.publisher}</a>` : ""}</td></tr>`;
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
  const first = series[0].date;
  const last = series[series.length - 1].date;
  const row = (key, max, extraClass) => {
    const bars = series.map((p) => {
      const val = p[key] || 0;
      const h = (val / max) * 100;
      return `<span title="${p.date}: ${val}" style="height:${h}%"></span>`;
    }).join("");
    return `
      <div class="chart-frame">
        <div class="chart-yscale" aria-hidden="true">
          <span class="chart-max">${max}</span>
          <span class="chart-base">0</span>
        </div>
        <div class="chart-plot jcg-plot ${extraClass || ""}" role="img" aria-label="${t(key === "contiguous_zone_ships" ? "jcgContig" : "jcgTerr")}. ${first} → ${last}. ${t("heatLegendDir")}. 0–${max}.">
          <div class="jcg-row">${bars}</div>
        </div>
        <span></span>
        <div class="chart-x">
          <span>${first}</span>
          <span>${last}</span>
        </div>
      </div>`;
  };
  chart.innerHTML = `
    <div class="jcg-legend">${t("jcgContig")}</div>
    ${row("contiguous_zone_ships", maxC, "")}
    <div class="jcg-legend">${t("jcgTerr")}</div>
    ${row("territorial_sea_ships", maxT, "terr")}`;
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

let planExpiryTimer;

function renderUpdateTimes() {
  clearTimeout(planExpiryTimer);
  const putTime = (id, ms, fallback) => {
    const target = document.getElementById(id);
    target.replaceChildren();
    if (ms === null) {
      target.textContent = fallback;
      return;
    }
    const time = document.createElement("time");
    time.dateTime = new Date(ms).toISOString();
    time.textContent = UpdateTimes.format(ms, LANG);
    target.append(time);
  };
  putTime("data-updated-at", UpdateTimes.instant(DATA.updated_at), t("dataUnknown"));
  const now = Date.now();
  const next = stateKey === "dataReady" ? UpdateTimes.nextPlanned(DATA, now) : null;
  document.getElementById("next-planned-row").hidden = next === null;
  putTime("next-planned-update", next, t("nextUnscheduled"));
  if (next !== null) {
    // Expiry only updates this row; it never collects or reloads data.
    planExpiryTimer = setTimeout(renderUpdateTimes, Math.min(next - now + 1, 2147483000));
  }
}

function renderAll() {
  DailyChecks.render(document.getElementById("daily-checks"), CHECKS);
  renderUpdateTimes();
  document.getElementById("asof").textContent = `${t("asOf")} ${formatAsOf(SCORES.as_of, SCORES.as_of_timezone || DATA.as_of_timezone)}`;
  renderNoticesStrip();
  renderMatrix();
  renderIndicators();
  renderDetail();
}

let loading = false, stateKey = "dataLoading", noticesFailed = false;

function renderStatus() {
  const status = document.getElementById("data-state");
  status.textContent = t(stateKey) + (noticesFailed ? `${LANG === "en" ? " " : ""}${t("noticesFailed")}` : "");
  status.classList.toggle("load-error", stateKey === "dataFailed" || stateKey === "dataRetained");
  document.getElementById("reload-data").disabled = loading;
  document.getElementById("dashboard").setAttribute("aria-busy", String(loading));
  if (DATA) renderUpdateTimes();
}

async function reloadData() {
  if (loading) return;
  loading = true;
  stateKey = "dataLoading";
  renderStatus();
  try {
    const [data, scores, notices, checks] = await Promise.all([
      loadJSON("data/events.json"),
      loadJSON("data/scores.json"),
      loadJSON("data/alerts.json").catch(() => null),
      loadJSON("data/daily_checks.json").catch(() => null),
    ]);
    if (!Array.isArray(data.events) || !Array.isArray(scores.cells) || !scores.as_of) {
      throw new Error("Invalid published data");
    }
    DATA = data;
    CHECKS = checks;
    SCORES = scores;
    noticesFailed = !notices || !Array.isArray(notices.items);
    NOTICES = noticesFailed ? null : notices;
    stateKey = "dataReady";
    renderAll();
    ["dashboard", "latest-section", "indicator-section"].forEach(id => {
      document.getElementById(id).hidden = false;
    });
  } catch (err) {
    stateKey = DATA ? "dataRetained" : "dataFailed";
  } finally {
    loading = false;
    renderStatus();
  }
}

function boot() {
  mountChrome("index");
  const q = new URLSearchParams(location.search);
  if (isPublicDirection(q.get("dir")) && DOMS.includes(q.get("dom"))) {
    selected = { direction: q.get("dir"), domain: q.get("dom") };
  }
  document.addEventListener("pm-lang", () => {
    if (DATA && SCORES) renderAll();
    renderStatus();
  });
  document.getElementById("reload-data").addEventListener("click", reloadData);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && DATA) renderUpdateTimes();
  });
  reloadData();
}

boot();
