// Published metadata only. An enabled flag must accompany any future plan.
const UpdateTimes = (() => {
  const zone = "Europe/Zurich";
  function instant(value) {
    if (typeof value !== "string") return null;
    const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d{1,9})?(Z|[+-]\d{2}:\d{2})$/.exec(value);
    if (!m) return null;
    const [year, month, day, hour, minute, second] = m.slice(1, 7).map(Number);
    const calendar = new Date(Date.UTC(year, month - 1, day));
    if (calendar.getUTCFullYear() !== year || calendar.getUTCMonth() !== month - 1 || calendar.getUTCDate() !== day || hour > 23 || minute > 59 || second > 59) return null;
    if (m[7] !== "Z" && (Number(m[7].slice(1, 3)) > 23 || Number(m[7].slice(4)) > 59)) return null;
    const ms = Date.parse(value);
    return Number.isFinite(ms) ? ms : null;
  }
  function nextPlanned(data, now = Date.now()) {
    if (!data || data.update_schedule_enabled !== true) return null;
    const ms = instant(data.next_planned_update_at);
    return ms !== null && ms > now ? ms : null;
  }
  function format(ms, lang) {
    const locale = lang === "ja" ? "ja-JP" : lang === "zh-Hant" ? "zh-Hant" : "en-GB";
    return new Intl.DateTimeFormat(locale, {
      timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
      timeZoneName: "shortOffset",
    }).format(ms) + ` (${zone})`;
  }
  return Object.freeze({ instant, nextPlanned, format });
})();
