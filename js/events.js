let DATA;

function apply() {
  const q = (document.getElementById("q").value || "").toLowerCase();
  const dir = document.getElementById("dir").value;
  const dom = document.getElementById("dom").value;
  const cty = document.getElementById("cty").value;
  const rows = publicEvents(DATA).filter((e) => {
    if (dir && e.direction !== dir) return false;
    if (dom && e.domain !== dom) return false;
    if (cty && !(e.sources || []).some((s) => s.country === cty && s.role === "primary")) return false;
    if (!q) return true;
    const blob = JSON.stringify(e).toLowerCase();
    return blob.includes(q);
  });
  const tb = document.getElementById("rows");
  tb.innerHTML = rows.map((e) => {
    const src = (e.sources || []).find((s) => s.role === "primary") || {};
    const href = safeUrl(src.url);
    return `<tr>
      <td>${formatSourceDate(e.occurred_at, e.occurred_at_zone)}</td>
      <td>${t("dir_" + e.direction)}</td>
      <td>${t("domain_" + e.domain)}</td>
      <td><a href="event.html?id=${encodeURIComponent(e.id)}">${locText(e.title)}</a></td>
      <td>${href ? `<a href="${href}" rel="noopener noreferrer">${src.publisher || ""}</a>` : ""}</td>
    </tr>`;
  }).join("") || `<tr><td colspan="5">${t("listEmpty")}</td></tr>`;
  document.getElementById("count").textContent = String(rows.length);
}

function fillSelects() {
  const dir = document.getElementById("dir");
  const dom = document.getElementById("dom");
  const cty = document.getElementById("cty");
  dir.innerHTML = `<option value="">${t("all")}</option>` + DIRS.map((d) => `<option value="${d}">${t("dir_" + d)}</option>`).join("");
  dom.innerHTML = `<option value="">${t("all")}</option>` + DOMS.map((d) => `<option value="${d}">${t("domain_" + d)}</option>`).join("");
  if (cty) {
    const cur = cty.value;
    cty.innerHTML = `<option value="">${t("filterCountry")}</option>`
      + ["japan", "taiwan", "united_states"].map((c) => `<option value="${c}">${t(c)}</option>`).join("");
    cty.value = cur;
  }
}

async function boot() {
  mountChrome("events");
  DATA = await loadJSON("data/events.json");
  fillSelects();
  ["q", "dir", "dom", "cty"].forEach((id) => document.getElementById(id).addEventListener("input", apply));
  document.getElementById("reset").addEventListener("click", () => {
    document.getElementById("q").value = "";
    document.getElementById("dir").value = "";
    document.getElementById("dom").value = "";
    document.getElementById("cty").value = "";
    apply();
  });
  document.addEventListener("pm-lang", () => { fillSelects(); apply(); });
  apply();
}

boot();
