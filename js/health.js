async function boot() {
  mountChrome("health");
  const data = await loadJSON("data/health.json");
  let catalog = { sources: [] };
  let status = { sources: [] };
  try { catalog = await loadJSON("data/sources.json"); } catch (err) { /* optional */ }
  try { status = await loadJSON("data/sources_status.json"); } catch (err) { /* optional */ }
  const byId = {};
  (catalog.sources || []).forEach((s) => { byId[s.id] = s; });
  (status.sources || []).forEach((s) => { byId[s.id] = Object.assign({}, byId[s.id] || {}, s, { name: (byId[s.id] || s).name }); });
  const draw = () => {
    const notes = (data.collector_notes || []).map((n) => {
      const spec = byId[n.source_id] || {};
      const name = locText(spec.name) || locText((spec.name || {}));
      const heading = name || t("navSources");
      const st = Object.assign({ status: n.status, blocked: n.blocked, http: [] }, spec);
      const robots = (st.http || []).some((h) => h.skipped === "robots" || /robots/i.test(h.error || ""));
      let state = t("statusOpened");
      if (n.blocked || n.status === "blocked") state = robots ? t("fetchRobots") : t("statusBlocked");
      else if (n.status === "partial") state = robots ? t("fetchRobots") : t("statusPartial");
      const parsed = n.parsed != null ? `<p>${fillMsg("healthParsed", n.parsed)}</p>` : "";
      return `<div class="card"><h3>${heading}</h3><p>${state}</p>${parsed}</div>`;
    }).join("");
    const published = data.v1_published_events != null ? data.v1_published_events : data.published_events || 0;
    const lastUpdate = Date.parse(data.collector_success_at);
    const stale = Date.now() - lastUpdate > 36 * 60 * 60 * 1000;
    document.getElementById("health").innerHTML = `
      <p>${t("updated")}: ${formatSiteStamp(data.collector_success_at)}</p>
      ${stale ? `<p class="legal-note">${t("staleUpdate")}</p>` : ""}
      <p>${t("asOf")}: ${formatAsOf(data.as_of, data.as_of_timezone)}</p>
      <p>${fillMsg("healthPublished", published)}</p>
      <div class="perspectives">${notes || ""}</div>
    `;
  };
  draw();
  document.addEventListener("pm-lang", draw);
}
boot();
