const EconomicUpdates = (() => {
  const languages = new Set(["ja", "en", "zh-Hant"]);
  function render(root, data) {
    root.replaceChildren();
    root.hidden = true;
    if (data?.schema_version !== 1 || data.timezone !== "Europe/Zurich" || !Array.isArray(data.records) || data.records.length > 32) return;
    const records = data.records.filter(r => r.kind === "official_statistics_list_entry" && r.scope === "saved_list_entry_only" &&
      r.score_eligible === false && r.publication_date === null && r.source_url === "https://www.customs.go.jp/toukei/info/index.htm" &&
      /^[a-f0-9]{64}$/.test(r.original_sha256) && Number.isFinite(Date.parse(r.observed_at)) &&
      languages.has(LANG) && typeof r.title?.[LANG] === "string" && typeof r.summary?.[LANG] === "string");
    if (!records.length) return;
    root.hidden = false;
    const add = (parent, tag, value, cls) => {
      const node = document.createElement(tag);
      node.textContent = value;
      if (cls) node.className = cls;
      parent.append(node);
      return node;
    };
    add(root, "h2", t("economicUpdateHeading"));
    for (const r of records) {
      const article = document.createElement("article"); article.className = "source-update"; root.append(article);
      add(article, "h3", r.title[LANG]);
      add(article, "p", r.summary[LANG]);
      const list = document.createElement("dl"); list.className = "source-update-meta"; article.append(list);
      for (const [label, value] of [["economicObserved", UpdateTimes.format(Date.parse(r.observed_at))],
        ["economicSourceDate", r.source_date_text], ["economicPeriod", r.statistical_period_text]]) {
        const row = document.createElement("div"); list.append(row); add(row, "dt", t(label)); add(row, "dd", value);
      }
      const source = document.createElement("a"); source.href = r.source_url; source.rel = "noopener noreferrer"; source.textContent = t("economicSourceLink"); article.append(source);
      const details = document.createElement("details"); article.append(details);
      add(details, "summary", t("economicEvidence"));
      add(details, "blockquote", r.original_quote);
      add(details, "p", t("economicSavedOriginal"));
      const raw = document.createElement("a"); raw.href = "data/raw/" + r.original_sha256.slice(0, 2) + "/" + r.original_sha256;
      raw.textContent = "SHA-256: " + r.original_sha256; raw.className = "source-update-hash"; details.append(raw);
    }
  }
  async function boot() {
    const root = document.getElementById("economic-updates");
    if (!root) return;
    let data, failed = false, loading = false;
    const redraw = () => {
      if (failed) { root.hidden = false; root.textContent = t("economicLoadError"); }
      else render(root, data);
    };
    const refresh = async () => {
      if (loading) return;
      loading = true;
      try { data = await loadJSON("data/economic_updates.json"); failed = false; }
      catch (_) { failed = true; }
      finally { loading = false; redraw(); }
    };
    document.addEventListener("pm-lang", redraw);
    document.getElementById("reload-data")?.addEventListener("click", refresh);
    await refresh();
  }
  return { render, boot };
})();
EconomicUpdates.boot();
