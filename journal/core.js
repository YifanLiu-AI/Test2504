/* The notebook stores wall-clock times as seen by the writer, including on
   trips. A date is a calendar key. Never convert it to UTC for grouping. */
"use strict";
const Journal = (() => {
  const format = "emotisense.journal/1";
  // Index order matches the lab's seven labels and the embedded coefficients.
  const expressions = ["生气", "厌恶", "害怕", "开心", "平静", "悲伤", "惊讶"];
  const moods = ["开心", "平静", "悲伤", "生气", "惊讶", "害怕", "厌恶", "随记"];
  const names = { manual: "手记", camera: "自动记录", legacy: "旧日志" };
  const dictionary = {
    happy: "开心", neutral: "平静", surprise: "惊讶", surprised: "惊讶",
    anger: "生气", angry: "生气", sad: "悲伤", fear: "害怕",
    fearful: "害怕", disgust: "厌恶", disgusted: "厌恶",
  };
  const pad = n => String(n).padStart(2, "0");
  const date = d => [d.getFullYear(), pad(d.getMonth() + 1), pad(d.getDate())].join("-");
  const stamp = d => date(d) + "T" + [d.getHours(), d.getMinutes(), d.getSeconds()].map(pad).join(":");
  const move = (day, n) => {
    const d = new Date(day + "T12:00:00");
    d.setDate(d.getDate() + n);
    return date(d);
  };
  function validTime(s) {
    if (typeof s !== "string" || !/^[1-9]\d{3}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(s)) return false;
    const d = new Date(s + "Z");
    return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 19) === s;
  }
  function title(entry) {
    if (entry.feeling) return entry.feeling;
    const key = entry.label.toLowerCase();
    return Object.hasOwn(dictionary, key) ? dictionary[key] : entry.label;
  }
  function entry(row) {
    if (!row || typeof row !== "object") throw Error("有一条记录读不出来。");
    const { id, at, label, note, source, score = null, feeling = "" } = row;
    const ok = typeof id === "string" && /^[a-zA-Z0-9_-]{1,240}$/.test(id)
      && validTime(at) && typeof label === "string" && label.trim() === label
      && label.length > 0 && label.length <= 40 && !/[\u0000-\u001f]/.test(label)
      && typeof note === "string" && note.length <= 1000 && !note.includes("\0")
      && typeof source === "string" && Object.hasOwn(names, source)
      && (score === null || (source === "legacy" && Number.isFinite(score) && score >= 0 && score <= 100))
      && (source !== "camera" || expressions.includes(label) || label === "微笑")
      && typeof feeling === "string" && feeling.length <= 40 && feeling.trim() === feeling
      && !/[\u0000-\u001f]/.test(feeling) && (!feeling || source !== "manual")
      && (label !== "随记" || note.trim());
    if (!ok) throw Error("请检查记录的时间、来源、心情和文字长度。");
    return { id, at, source, label, note, score, ...(feeling ? { feeling } : {}) };
  }
  function key() {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    return Array.from(bytes, n => n.toString(16).padStart(2, "0")).join("");
  }
  function manual(at, label, note, id = key()) {
    return entry({ id, at, source: "manual", label, note: note.trim() });
  }
  function automatic(at, index) {
    if (!Number.isInteger(index) || !expressions[index]) throw Error("未知表情");
    return entry({ id: key(), at, source: "camera", label: expressions[index], note: "" });
  }
  function sort(rows) {
    return [...rows].sort((a,b) => b.at.localeCompare(a.at) || b.id.localeCompare(a.id));
  }
  function select(rows, day, query, source = "all") {
    const q = query.trim().toLowerCase();
    return sort(rows.filter(row => {
      if (source !== "all" && source !== row.source) return false;
      if (!q) return row.at.startsWith(day);
      return [row.at, title(row), row.label, names[row.source], row.note]
        .some(s => s.toLowerCase().includes(q));
    }));
  }
  function summary(rows) {
    const byDay = new Map(), bySource = { manual: 0, camera: 0, legacy: 0 };
    const periods = [0, 0, 0, 0];
    for (const row of rows) {
      const day = row.at.slice(0, 10), hour = Number(row.at.slice(11, 13));
      byDay.set(day, (byDay.get(day) || 0) + 1);
      bySource[row.source]++;
      periods[Math.floor(hour / 6)]++;
    }
    return { byDay, bySource, periods };
  }
  function backup(rows) {
    return JSON.stringify({ format, entries: sort(rows).map(entry) }, null, 2) + "\n";
  }
  function read(text) {
    const data = text.replace(/^\uFEFF/, "").trim();
    if (!data) throw Error("文件是空的。");
    let rows = [], ignored = 0;
    if (data.startsWith("{") || data.startsWith("[")) {
      let document;
      try { document = JSON.parse(data); } catch { throw Error("JSON 文件不完整，请重新选择备份。"); }
      if (document?.format !== format || !Array.isArray(document.entries)) {
        throw Error("请选择 EmotiSense 的 JSON 备份或以前的文本日志。");
      }
      rows = document.entries.map(entry);
    } else {
      // Match only the detector's whole log lines. Ignore commentary, API
      // summaries and malformed dates. Keep the original word and percentage.
      const re = /^(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d:\d\d)\s+检测到高强度情绪[：:]\s*([\p{L}_-]{1,40})\s*[（(](\d{1,3}(?:\.\d{1,6})?)%[)）]$/u;
      for (const line of data.split(/\r?\n/)) {
        if (!line.trim()) continue;
        const m = re.exec(line.trim());
        if (!m) { ignored++; continue; }
        const at = m[1] + "T" + m[2], label = m[3], score = Number(m[4]);
        const word = Array.from(label, ch => ch.codePointAt(0).toString(36)).join("_");
        const id = "log-" + at.replace(/\D/g, "") + "-" + word + "-" + String(score).replace(".", "_");
        try { rows.push(entry({ id, at, source: "legacy", label, score, note: "" })); }
        catch { ignored++; }
      }
    }
    if (!rows.length) throw Error("没有可读的记录。请选择旧版 emotion_log.txt 或日志备份。");
    return { rows, ignored };
  }
  function plan(current, imported) {
    const seen = new Set(current.map(r => r.id));
    const add = [];
    for (const row of imported.rows) {
      if (seen.has(row.id)) continue;
      seen.add(row.id);
      add.push(row);
    }
    return { add: sort(add), skipped: imported.rows.length - add.length, ignored: imported.ignored };
  }
  function markdown(day, rows) {
    const quote = s => s.replace(/([\\`*_{}\[\]()#+!|<>~-])/g, "\\$1").replace(/\r?\n/g, "\n> ");
    const selected = sort(rows.filter(r => r.at.slice(0, 10) === day)).reverse();
    const head = "# " + day + " · 情绪日志\n\n" + selected.length + " 条记录\n";
    return head + selected.map(r => {
      const info = r.source === "legacy" || r.feeling ? " · 原记录 " + quote(r.label) + (r.score != null ? " " + r.score + "%" : "") : "";
      return "\n## " + r.at.slice(11) + " · " + quote(title(r)) + " · " + names[r.source] + info
        + "\n" + (r.note ? "\n> " + quote(r.note) + "\n" : "");
    }).join("");
  }
  function sample(today) {
    return [
      entry({ id:"example-first", at:today+"T09:12:00", source:"camera", label:"平静", note:"戴上耳机，开始写第一段。" }),
      entry({ id:"example-visit", at:today+"T10:24:00", source:"camera", label:"惊讶", note:"没想到昨天寄的东西今天就到了。" }),
      entry({ id:"example-change", at:today+"T11:08:00", source:"camera", label:"生气", feeling:"困惑", note:"这道题到底是哪里算错了？" }),
      manual(today+"T15:46:00", "如释重负", "终于算对了，出去散个步。", "example-afternoon"),
      manual(move(today,-1)+"T12:03:00", "开心", "午饭后散步，绕着湖走了一圈。", "example-walk"),
      manual(move(today,-3)+"T18:33:00", "惊讶", "收到了远方寄来的明信片。", "example-letter"),
      entry({ id:"example-old",at:move(today,-5)+"T10:38:46",label:"happy",score:98,source:"legacy",note:"" }),
    ];
  }
  return { expressions, moods, names, date, stamp, move, validTime, title, entry, manual, automatic,
           sort, select, summary, backup, read, plan, markdown, sample };
})();
if (typeof module !== "undefined") module.exports = Journal;
