async function boot() {
  mountChrome("health");
  const data = await loadJSON("data/health.json");
  const draw = () => {
    const notes = (data.collector_notes || []).map((n) => {
      const blocked = n.blocked ? "blocked" : "ok";
      return `<div class="card"><h3>${n.source || "collector"}</h3><p>${blocked}</p><pre>${JSON.stringify(n, null, 2)}</pre></div>`;
    }).join("");
    document.getElementById("health").innerHTML = `
      <p>${t("updated")}: ${formatSiteStamp(data.collector_success_at)}</p>
      <p>${t("asOf")}: ${formatAsOf(data.as_of, data.as_of_timezone)}</p>
      <p>${t("events")}: ${data.v1_published_events != null ? data.v1_published_events : data.published_events || 0}</p>
      ${notes || ""}
    `;
  };
  draw();
  document.addEventListener("pm-lang", draw);
}
boot();
