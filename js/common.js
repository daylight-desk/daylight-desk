// Full schema (dormant directions kept for collectors). Public v1 pages use DIRS only.
const DIRS_ALL = ["china_taiwan", "china_japan", "japan_china", "taiwan_china"];
const DIRS = ["china_taiwan", "china_japan"];
const DOMS = ["military", "economic", "opinion"];
const INDICATORS = [
  ["travel_advisories", "Travel information", "渡航情報", "渡航資訊"],
  ["naval_deployment", "Naval deployment", "海軍展開", "海軍部署"],
  ["coast_guard_activity", "Coast guard", "海警／海保", "海警活動"],
  ["gps_interference", "GPS interference", "GPS妨害", "GPS干擾"],
  ["adiz_activity", "ADIZ activity", "防空識別圏", "防空識別區"],
  ["notam", "NOTAM", "NOTAM", "NOTAM"],
  ["forward_deployment", "Forward deployment", "前方展開", "前進部署"],
  ["maritime_militia", "Maritime militia", "海上民兵", "海上民兵"],
  ["roro_civilian_ship_requisition", "Ro-ro / civilian ships", "民間船徴用", "商船／滾裝徵用"],
  ["outlying_island_pressure_airspace", "Outlying islands", "離島・空域", "外離島／空域"],
  ["subsea_cables", "Subsea cables", "海底ケーブル", "海底電纜"],
];

async function loadJSON(path) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const res = await fetch(path, { cache: "no-store", signal: controller.signal });
    if (!res.ok) throw new Error(path + " " + res.status);
    const reader = res.body.getReader();
    const chunks = [];
    let size = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > 5 * 1024 * 1024) {
        await reader.cancel();
        throw new Error("Published data exceeds size limit");
      }
      chunks.push(value);
    }
    const bytes = new Uint8Array(size);
    let offset = 0;
    chunks.forEach(chunk => { bytes.set(chunk, offset); offset += chunk.byteLength; });
    return JSON.parse(new TextDecoder().decode(bytes));
  } finally {
    clearTimeout(timeout);
  }
}

function cellOf(scores, dir, dom) {
  return (scores.cells || []).find((c) => c.direction === dir && c.domain === dom);
}

function isPublicDirection(dir) {
  return DIRS.includes(dir) && DIRS_ALL.includes(dir);
}

function publicEvents(data) {
  return (data.events || []).filter((e) => isPublicDirection(e.direction));
}

function eventsFor(data, dir, dom) {
  if (!isPublicDirection(dir)) return [];
  return publicEvents(data).filter((e) => e.direction === dir && e.domain === dom);
}

function indicatorLabel(id) {
  const row = INDICATORS.find((r) => r[0] === id);
  if (!row) return id;
  if (LANG === "ja") return row[2];
  if (LANG === "zh-Hant") return row[3];
  return row[1];
}

function obsClass(level) {
  const n = Number(level) || 1;
  return n >= 4 ? "g-obs-4" : n === 3 ? "g-obs-3" : n === 2 ? "g-obs-2" : "g-obs-1";
}

function obsFromGrade(g) {
  if (g === "alert") return 3;
  if (g === "elevated") return 2;
  return 1;
}

const INDEX_MAX = 100;
const OBS_LEVEL_MAX = 4;
const CONFIDENCE_MAX = 90;

function heatBucket(magnitude) {
  const m = Number(magnitude);
  if (!Number.isFinite(m) || m <= 0) return 0;
  if (m < 5) return 1;
  if (m < 12) return 2;
  if (m < 20) return 3;
  return 4;
}

function formatScale(value, max) {
  const sep = LANG === "en" ? "/" : "／";
  const shown = value == null || value === "" ? "—" : String(value);
  return `${shown}${sep}${max}`;
}

function obsLabel(level) {
  return `${t("obsLevel")} ${level}`;
}

function metricHint(id, text) {
  return `<button type="button" class="hint-btn" aria-expanded="false" aria-controls="${id}" aria-label="${t("hintLabel")}">?</button><p id="${id}" class="hint" hidden>${text}</p>`;
}

function bindHintButtons(root) {
  (root || document).querySelectorAll(".hint-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const hint = document.getElementById(btn.getAttribute("aria-controls"));
      const open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", open ? "false" : "true");
      if (hint) hint.hidden = open;
    });
  });
}

function currentIndicators(events, asOf) {
  const as = new Date(asOf + "T00:00:00Z");
  const out = {};
  INDICATORS.forEach(([id]) => {
    out[id] = { grade: "normal", level: 1, date: null };
  });
  events
    .filter((e) => e.direction === "china_taiwan" && e.domain === "military" && e.indicator)
    .forEach((e) => {
      const d = new Date((e.occurred_at || e.published_at) + "T00:00:00Z");
      const age = (as - d) / 86400000;
      if (age < 0 || age > 30) return;
      const cur = out[e.indicator];
      const level = e.observation_level || obsFromGrade(e.grade);
      if (!cur.date || level >= cur.level) {
        out[e.indicator] = { grade: e.grade || "normal", level, date: e.occurred_at };
      }
    });
  return out;
}

function formatSiteStamp(iso) {
  if (!iso) return "";
  return `${iso} (${t("tzSite")})`;
}

function formatAsOf(day, tz) {
  if (!day) return "";
  return `${day} (${tz || t("tzSite")})`;
}

function formatSourceDate(day, zone) {
  if (!day) return "";
  return zone ? `${day} (${zone})` : day;
}

function safeUrl(url) {
  try {
    const u = new URL(url);
    if (u.protocol === "http:" || u.protocol === "https:") return u.href;
  } catch (e) { /* ignore */ }
  return null;
}

function fillMsg(key, n) {
  return t(key).replace("{n}", String(n));
}

function sourceFieldLabel(kind, value) {
  const key = kind + "_" + (value || "");
  const label = t(key);
  return label && label !== key ? label : (value || "");
}
