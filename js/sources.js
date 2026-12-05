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
    const statusLabel = (code) => {
      if (code === "opened") return t("statusOpened");
      if (code === "partial") return t("statusPartial");
      return t("statusBlocked");
    };
    document.getElementById("src").innerHTML = Object.keys(groups)
      .map((g) => {
        const cards = groups[g]
          .map((s) => {
            const href = safeUrl(s.url);
            const st = byId[s.id] || {};
            const http = (st.http || [])
              .slice(0, 6)
              .map((h) => {
                const code = h.status == null ? "—" : h.status;
                return `<li>${code} ${h.bytes || 0}B ${h.error || ""}</li>`;
              })
              .join("");
            const stance = s.role === "china_stated_position" ? `<p>${t("prcStatement")}</p>` : "";
            return `<div class="card">
              <h3>${locText(s.name)}</h3>
              <p>${s.sector || ""} · ${s.type || ""} · ${s.role || ""} · ${statusLabel(st.status || s.status)}</p>
              ${stance}
              ${href ? `<p><a href="${href}" rel="noopener noreferrer">${href}</a></p>` : ""}
              <p>${t("httpEvidence")}</p>
              <ul>${http || "<li>—</li>"}</ul>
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
