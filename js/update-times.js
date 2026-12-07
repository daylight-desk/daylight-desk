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
  function format(ms) {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: zone, calendar: "gregory", numberingSystem: "latn",
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit",
      minute: "2-digit", second: "2-digit", hourCycle: "h23",
    }).formatToParts(ms);
    const p = Object.fromEntries(parts.filter(part => part.type !== "literal").map(part => [part.type, part.value]));
    const wall = Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day), Number(p.hour), Number(p.minute), Number(p.second));
    const offset = Math.round((wall - Math.floor(ms / 1000) * 1000) / 1000);
    const abs = Math.abs(offset);
    const hours = Math.floor(abs / 3600);
    const minutes = Math.floor(abs % 3600 / 60);
    const seconds = abs % 60;
    const tail = minutes || seconds ? `:${String(minutes).padStart(2, "0")}${seconds ? `:${String(seconds).padStart(2, "0")}` : ""}` : "";
    const offsetText = `UTC${offset >= 0 ? "+" : "-"}${hours}${tail}`;
    return `${p.year.padStart(4, "0")}-${p.month}-${p.day} ${p.hour}:${p.minute}:${p.second} (${offsetText}, ${zone})`;
  }
  return Object.freeze({ instant, nextPlanned, format });
})();
