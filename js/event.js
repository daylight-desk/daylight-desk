function card(title, persp) {
  const href = safeUrl(persp.url);
  return `<section class="card ${persp.label ? "china" : ""}">
    <h3>${title}</h3>
    <p class="quote">${persp.quote || ""}</p>
    <p>${persp.publisher || ""} · ${formatSourceDate(persp.published_at, persp.published_at_zone)}</p>
    ${href ? `<p><a href="${href}" rel="noopener noreferrer">${href}</a></p>` : ""}
    ${persp.note ? `<p class="missing">${persp.note}</p>` : ""}
  </section>`;
}

async function boot() {
  mountChrome("events");
  const data = await loadJSON("data/events.json");
  const id = new URLSearchParams(location.search).get("id");
  const event = (data.events || []).find((e) => e.id === id && isPublicDirection(e.direction));
  const root = document.getElementById("event");
  if (!event) {
    root.innerHTML = `<div class="empty">${t("notFound")}</div>`;
    return;
  }
  const draw = () => {
    const srcLine = (s) => {
      const href = safeUrl(s.url);
      return `<li>${s.publisher} · ${formatSourceDate(s.published_at, s.published_at_zone)}${href ? ` — <a href="${href}" rel="noopener noreferrer">${href}</a>` : ""}<br><span class="quote">${s.quote || ""}</span></li>`;
    };
    const primaries = (event.sources || []).filter((s) => s.role === "primary");
    const chinaSrcs = (event.sources || []).filter((s) => s.role === "china_stated_position");
    const otherSrcs = (event.sources || []).filter((s) => s.role !== "primary" && s.role !== "china_stated_position");
    const p = event.perspectives || {};
    const titleMark = textOriginLabel(event, "title");
    const summaryMark = textOriginLabel(event, "summary");
    const recordBits = [];
    if (event.view === "record" || event.score_eligible === false) {
      recordBits.push(`<span class="chip">${t("recordView")}</span>`);
    }
    if (event.record_kind) {
      recordBits.push(`<span class="chip">${t("recordKind_" + event.record_kind) || event.record_kind}</span>`);
    }
    if ((event.tags || []).includes("us_g7_perspective") || (event.tags || []).includes("g7")) {
      recordBits.push(`<span class="chip">${t("usG7")}</span>`);
    }
    const obs = event.observation_level || obsFromGrade(event.grade);
    const usTitle = (event.tags || []).includes("g7") ? t("usG7") : t("united_states");
    const sides = [
      [t("japan"), p.japan],
      [t("taiwan"), p.taiwan],
      [usTitle, p.united_states],
      [t("chinaLabel"), p.china_stated_position],
    ];
    const found = sides.filter(([, persp]) => persp && persp.status === "found");
    const missing = sides.some(([, persp]) => !persp || persp.status !== "found");
    const sideHtml = found.map(([title, persp]) => card(title, persp)).join("");
    const rest = missing ? `<p class="other-sides">${t("otherSides")}</p>` : "";
    const conf = event.confidence_score
      ? `<span class="chip metric-chip">${t("confidence")} ${formatScale(event.confidence_score, CONFIDENCE_MAX)} ${metricHint("confidence-hint", t("confidenceHelp"))}</span>`
      : "";
    const levelChip = event.score_eligible === false || !event.grade
      ? ""
      : `<span class="chip metric-chip ${obsClass(obs)}">${t("eventLevel")} ${formatScale(obs, OBS_LEVEL_MAX)} ${metricHint("event-level-hint", t("eventLevelHelp"))}</span>`;
    root.innerHTML = `
      <p class="brand-kicker">${t("dir_" + event.direction)} · ${t("domain_" + event.domain)} · ${formatSourceDate(event.occurred_at, event.occurred_at_zone)}</p>
      <h2>${locText(event.title)}</h2>
      ${titleMark ? `<p class="meta origin-mark">${titleMark}</p>` : ""}
      <p>${locText(event.summary)}</p>
      ${summaryMark ? `<p class="meta origin-mark">${summaryMark}</p>` : ""}
      <div class="event-chips">${recordBits.join(" ")}${conf}${event.indicator ? `<span class="chip">${indicatorLabel(event.indicator)}</span>` : ""}${levelChip}</div>
      <div class="perspectives">${sideHtml}</div>
      ${rest}
      ${primaries.length ? `<h2>${t("sources")}</h2><ul>${primaries.map(srcLine).join("")}</ul>` : ""}
      ${chinaSrcs.length ? `<h2>${t("chinaLabel")}</h2><ul>${chinaSrcs.map(srcLine).join("")}</ul>` : ""}
      ${otherSrcs.length ? `<ul>${otherSrcs.map(srcLine).join("")}</ul>` : ""}
      ${
        (event.additional_source_urls || []).length
          ? `<h2>${t("additionalUrls")}</h2><ul>${event.additional_source_urls.map((u) => {
              const href = safeUrl(u);
              return href ? `<li><a href="${href}" rel="noopener noreferrer">${href}</a></li>` : "";
            }).join("")}</ul>`
          : ""
      }
      ${
        (event.report_dates || []).length
          ? `<p class="meta">${t("reportDates")}: ${event.report_dates.join(", ")}</p>`
          : ""
      }
    `;
    bindHintButtons(root);
  };
  draw();
  document.addEventListener("pm-lang", draw);
}

boot();
