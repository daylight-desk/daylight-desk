// The clock chooses a Swiss day to display; only recorded evidence supplies a result.
const DailyChecks = (() => {
  const zone = "Europe/Zurich";
  const scope = ["japan_maff", "japan_customs", "taiwan_mof", "china_mofcom"];
  function dayAt(ms) {
    const parts = new Intl.DateTimeFormat("en-CA", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(ms);
    const p = Object.fromEntries(parts.map(v => [v.type, v.value]));
    return `${p.year}-${p.month}-${p.day}`;
  }
  function sameScope(value) {
    return Array.isArray(value) && value.length === 4 && new Set(value).size === 4 && scope.every(s => value.includes(s));
  }
  function view(data, now = Date.now()) {
    const day = dayAt(now);
    const empty = { day, state: "unverified", records: [], checked_sources: [], unchecked_sources: scope, confirmed_sources: [], confirmation: {status: "none"} };
    if (!data || data.schema_version !== 2 || data.timezone !== zone || !sameScope(data.scope) || !Array.isArray(data.records)) return empty;
    const stamp = r => UpdateTimes.instant(r.reviewed_at || r.checked_at || r.observed_at);
    const records = data.records.filter(r => r.day === day).sort((a, b) => stamp(a) - stamp(b));
    const previous = data.records.filter(r => UpdateTimes.instant(r.checked_at) !== null && Date.parse(r.checked_at) <= now).sort((a, b) => Date.parse(a.checked_at) - Date.parse(b.checked_at)).at(-1);
    if (!records.length) return { ...empty, state: "not_run", records, last_checked_at: previous && previous.checked_at };
    const latest = records.at(-1), at = stamp(latest);
    const programAt = UpdateTimes.instant(latest.checked_at);
    const rows = Array.isArray(latest.source_results) ? latest.source_results : [];
    const fresh = rows.filter(r => r.complete && Array.isArray(r.collection_days) && r.collection_days.length === 1 && r.collection_days[0] === day).map(r => r.source).filter(s => scope.includes(s));
    const days = [...new Set(rows.flatMap(r => r.collection_days || []))].sort();
    const proof = latest.confirmation || {};
    const confirmed = Array.isArray(latest.confirmed_sources) ? latest.confirmed_sources.filter(s => fresh.includes(s)) : [];
    const executionAt = UpdateTimes.instant(proof.finished_at);
    const hasRun = proof.status === "verified" && executionAt !== null && executionAt <= now && dayAt(executionAt) === day && /^[a-f0-9]{64}$/.test(proof.run_reference || "") && /^[a-f0-9]{64}$/.test(proof.response_digest || "");
    let state = latest.state;
    if (!["partial", "no_new_information", "no_confirmation", "unverified", "failed", "historical_review"].includes(state)) state = "unverified";
    if (latest.context === "offline_replay" || (days.length && !days.includes(day))) state = "historical_review";
    if (state === "no_new_information" && (!hasRun || !sameScope(fresh) || !sameScope(confirmed) || !sameScope(proof.confirmed_sources) || latest.target_day !== day || latest.context !== "recorded_batch" || latest.new_verified_events !== 0)) state = "no_confirmation";
    if (at === null || at > now || dayAt(at) !== latest.day || programAt === null || programAt > now) state = "unverified";
    const ties = records.filter(r => stamp(r) === at);
    if (new Set(ties.map(r => r.state)).size > 1 || records.some(r => r.completion_invalid && r.batch_id === latest.batch_id)) state = "unverified";
    return {...latest, checked_at: programAt !== null && programAt <= now ? latest.checked_at : null, day, state, records, collection_days: days,
      checked_sources: state === "unverified" ? [] : fresh, unchecked_sources: scope.filter(s => !fresh.includes(s)),
      confirmed_sources: hasRun && state !== "historical_review" && state !== "unverified" ? confirmed : [],
      confirmation: hasRun && state !== "historical_review" ? proof : {status: "none"},
      last_checked_at: previous && previous.checked_at};
  }
  function render(root, data, now = Date.now()) {
    if (!root) return;
    const result = view(data, now);
    root.replaceChildren();
    const add = (tag, text, cls) => {
      const node = document.createElement(tag);
      node.textContent = text;
      if (cls) node.className = cls;
      root.append(node);
      return node;
    };
    add("h2", t("dailyHeading"));
    add("p", `${result.day} (${zone})`, "daily-day");
    add("p", t("dailyScope"));
    add("p", t("daily_" + result.state), "daily-result");
    if (result.state === "historical_review") {
      add("p", `${t("dailyBatchDay")}: ${(result.collection_days || []).join(", ")} (${zone})`);
      const reviewed = UpdateTimes.instant(result.reviewed_at || result.checked_at);
      if (reviewed !== null) add("p", `${t("dailyRechecked")}: ${UpdateTimes.format(reviewed)}`);
      add("p", t("dailyCoverageNote"), "daily-note");
      return result;
    }
    add("p", t(result.confirmation && result.confirmation.status === "verified" ? "dailyRunVerified" : "dailyNoRun"));
    if (result.records.length) {
      add("p", `${t("dailyRuns")}: ${result.records.length}`);
      const names = values => values.map(s => t("dailySource_" + s)).join(LANG === "en" ? ", " : "、");
      if (result.checked_sources.length) add("p", `${t("dailyChecked")}: ${names(result.checked_sources)}`);
      if (result.confirmed_sources.length) add("p", `${t("dailyConfirmed")}: ${names(result.confirmed_sources)}`);
      const changed = (result.source_results || []).filter(r => r.category === "changed_pending" || r.changed_originals > 0).map(r => r.source);
      const unavailable = (result.source_results || []).filter(r => r.category === "unavailable" || r.failed_requests > 0).map(r => r.source);
      const awaiting = result.unchecked_sources.filter(s => !changed.includes(s) && !unavailable.includes(s));
      if (changed.length) add("p", `${t("dailyChangedPending")}: ${names(changed)}`);
      if (unavailable.length) add("p", `${t("dailyUnavailable")}: ${names(unavailable)}`);
      if (awaiting.length) add("p", `${t("dailyUnchecked")}: ${names(awaiting)}`);
      if (result.checked_at) add("p", `${t("dailyCompleted")}: ${UpdateTimes.format(Date.parse(result.checked_at))}`);
      if (result.collection_days && result.collection_days.length) add("p", `${t("dailyBatchDay")}: ${result.collection_days.join(", ")} (${zone})`);
      const checkedUrls = (result.source_results || []).filter(row => row.complete && row.collection_days && row.collection_days.length === 1 && row.collection_days[0] === result.day).flatMap(row => row.urls || []);
      if (checkedUrls.length) {
        const details = add("details", "");
        const summary = document.createElement("summary"); summary.textContent = t("dailyUrls"); details.append(summary);
        const list = document.createElement("ul"); details.append(list);
        checkedUrls.forEach(value => {
          if (typeof value !== "string" || !value.startsWith("https://")) return;
          const item = document.createElement("li"), link = document.createElement("a");
          link.href = value; link.textContent = value; item.append(link); list.append(item);
        });
      }
    }
    if (!result.checked_at && result.last_checked_at) add("p", `${t("dailyLastRecorded")}: ${UpdateTimes.format(Date.parse(result.last_checked_at))}`);
    add("p", t("dailyCoverageNote"), "daily-note");
    return result;
  }
  function watch(root, getData) {
    let shownDay = dayAt(Date.now());
    // This timer only changes the displayed day; it never checks, fetches or confirms.
    return setInterval(() => {
      const day = dayAt(Date.now());
      if (day !== shownDay) { shownDay = day; render(root, getData()); }
    }, 60000);
  }
  return { dayAt, view, render, watch };
})();
