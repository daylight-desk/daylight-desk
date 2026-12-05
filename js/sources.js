function fetchReason(st) {
  const http = st.http || [];
  const robots = http.some((h) => h.skipped === "robots" || /robots/i.test(h.error || ""));
  if (robots || st.status === "blocked") return robots ? t("fetchRobots") : t("statusBlocked");
  if (st.status === "partial") return t("statusPartial");
  if (st.status === "opened") return t("statusOpened");
  return t("statusBlocked");
}

async function boot() {
  mountChrome("sources");
  const data = await loadJSON("data/sources.json");
  let status = { sources: [] };
  try {
    status = await loadJSON("data/sources_status.json");
  } catch (err) {
    status = { sources: [] };
  }
  const byId = {};
  (status.sources || []).forEach((s) => {
    byId[s.id] = s;
  });
  const draw = () => {
    const groups = {};
    (data.sources || []).forEach((s) => {
      (groups[s.group] = groups[s.group] || []).push(s);
    });
    const labels = {
      taiwan: t("taiwan"),
      japan: t("japan"),
      united_states: t("united_states"),
      china_stated_position: t("prcStatement"),
    };
    document.getElementById("src").innerHTML = Object.keys(groups)
      .map((g) => {
        const cards = groups[g]
          .map((s) => {
            const href = safeUrl(s.url);
            const st = byId[s.id] || {};
            const meta = [
              sourceFieldLabel("sector", s.sector),
              sourceFieldLabel("type", s.type),
              sourceFieldLabel("role", s.role),
            ].filter(Boolean).join(" · ");
            return `<div class="card">
              <h3>${locText(s.name)}</h3>
              <p>${meta}</p>
              <p>${fetchReason(st)}</p>
              ${href ? `<p><a href="${href}" rel="noopener noreferrer">${href}</a></p>` : ""}
            </div>`;
          })
          .join("");
        return `<h2>${labels[g] || g}</h2><div class="perspectives">${cards}</div>`;
      })
      .join("");
  };
  draw();
  document.addEventListener("pm-lang", draw);
}
boot();
