"use strict";
(() => {
  const id = name => document.getElementById(name);
  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
  };
  const icon = name => {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg"), use = document.createElementNS(ns, "use");
    use.setAttribute("href", "#" + name);
    svg.setAttribute("aria-hidden", "true");
    svg.append(use);
    return svg;
  };
  const today = () => Journal.date(new Date());
  let day = today(), month = day.slice(0, 7), rows = [], diary, active, demo = false, temporary = false;
  let edit, mood, batch, timer, generation = 0, limit = 40, channel;
  const search = id("search"), source = id("source");
  const labelDay = d => Number(d.slice(5, 7)) + "月" + Number(d.slice(8, 10)) + "日";
  const details = row => {
    let result = Journal.names[row.source];
    if (row.source === "legacy") result += " · " + row.label + (row.score != null ? " " + row.score + "%" : "");
    return result + (row.feeling ? " · 已更正" : "");
  };
  function say(text) {
    clearTimeout(timer);
    id("toast").textContent = text;
    id("toast").hidden = false;
    timer = setTimeout(() => { id("toast").hidden = true; }, 3100);
  }
  function notice(text) {
    id("message").textContent = text;
    if (!id("notice").open) id("notice").showModal();
  }
  function changed() {
    if (!demo && !temporary) channel?.postMessage("refresh");
  }
  function choose(date) {
    day = date;
    month = date.slice(0, 7);
    search.value = "";
    source.value = "all";
    limit = 40;
  }
  function go(date) {
    choose(date);
    render();
    if (window.matchMedia("(max-width:740px)").matches) id("overline").scrollIntoView({ block: "start" });
  }
  async function reload() {
    const version = ++generation, db = active;
    const snapshot = await db.all();
    if (version !== generation || db !== active) return;
    rows = snapshot.map(Journal.entry);
    render();
  }
  function sync() {
    reload().catch(() => notice("暂时读不到本机日志。请先保留现有页面，备份后再试。"));
  }

  function renderCalendar() {
    const { byDay } = Journal.summary(rows);
    const start = new Date(month+"-01T12:00:00");
    const y = start.getFullYear(), m = start.getMonth();
    id("month").textContent = y + " 年 " + (m + 1) + " 月";
    id("prevMonth").disabled = month === "1000-01";
    id("nextMonth").disabled = month === "9999-12";
    const calendar = id("calendar");
    calendar.replaceChildren();
    let count = 0, days = 0;
    for (let i = 0; i < (start.getDay() + 6) % 7; i++) calendar.append(make("span"));
    for (let i = 1; i <= new Date(y, m + 1, 0).getDate(); i++) {
      const d = month + "-" + String(i).padStart(2, "0");
      const n = byDay.get(d) || 0;
      count += n;
      days += Number(n > 0);
      const btn = make("button", n ? "has" : "", i);
      if (d === today()) btn.classList.add("today");
      btn.setAttribute("aria-pressed", String(!search.value.trim() && d === day));
      btn.setAttribute("aria-label", d + "，" + n + " 条记录");
      btn.title = n + " 条记录";
      btn.onclick = () => go(d);
      calendar.append(btn);
    }
    id("monthTotal").textContent = "本月 " + days + " 天 · " + count + " 条";
  }
  id("jump").onchange = () => {
    const value = id("jump").value;
    if (Journal.validTime(value+"T00:00:00")) go(value);
  };
  function week(selected) {
    const panel = id("weekView");
    const { byDay } = Journal.summary(rows);
    const week = Array.from({ length: 7 }, (_,k) => Journal.move(selected,k-6));
    const counts = week.map(d => byDay.get(d) || 0);
    const total = counts.reduce((a,b) => a+b,0);
    panel.hidden = !!search.value.trim() || !total || selected < "1000-01-07";
    if (panel.hidden) return;
    id("weekInfo").textContent = counts.filter(Boolean).length + " 天有记录 · 共 " + total + " 条";
    id("weekBars").replaceChildren();
    const max = Math.max(...counts);
    for (const [k,d] of week.entries()) {
      const n = counts[k];
      const btn = make("button", "barDay");
      btn.setAttribute("aria-label", d + "，" + n + " 条记录");
      btn.setAttribute("aria-pressed", String(d === selected));
      btn.onclick = () => go(d);
      const bar = make("span","bar");
      bar.style.height = (n ? Math.round(35*n/max)+3 : 2) + "px";
      btn.append(make("span","amount",n || "·"),bar,make("span","",Number(d.slice(5,7))+"/"+Number(d.slice(-2))));
      id("weekBars").append(btn);
    }
  }
  function flip(step) {
    const d = new Date(month + "-01T12:00:00");
    d.setMonth(d.getMonth() + step);
    month = Journal.date(d).slice(0, 7);
    renderCalendar();
  }
  function face(label) {
    const forms = {
      "开心": ["","M5 13q7 11 14 0"], "微笑": ["","M5 13q7 11 14 0"],
      "惊喜": ["peach","M7 14q5 9 10 0z"], "惊讶": ["peach","M7 14q5 9 10 0z"],
      "平静": ["mint","M6 15q6 4 12 0"], "低落": ["blue","M7 18q5-6 10 0"],
      "紧张": ["blue","M7 16l3-2 3 2 4-2"], "生气": ["rose","M7 17l10-1M5 6l4 2m6 0 4-2"],
          "悲伤": ["blue","M7 18q5-6 10 0"], "害怕": ["blue","M9 17a3 3 0 1 0 6 0a3 3 0 1 0-6 0M5 7l4-2m6 0 4 2"],
      "厌恶": ["mint","M6 16q2 3 5 0t6 0M6 7l3 1m6 0 3-1"],
    };
    const [cls,mouth] = Object.hasOwn(forms,label) ? forms[label] : ["paper","M8 16h8"];
    const wrap = make("span", "face " + cls);
    wrap.setAttribute("aria-hidden", "true");
    if (label === "随记") { wrap.append(icon("pen")); return wrap; }
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
    svg.setAttribute("viewBox", "0 0 24 24");
    path.setAttribute("d", "M8 9v1.4m8-1.4v1.4" + mouth);
    svg.append(path); wrap.append(svg); return wrap;
  }
  function item(row) {
    const btn = make("button", "event");
    const time = make("time", "", row.at.slice(11,16));
    time.dateTime = row.at;
    time.title = row.at.replace("T", " ");
    const body = make("span", "eventText"), name = make("span", "itemName");
    const label = Journal.title(row);
    name.append(make("b", "", label), make("span", "tag " + row.source, details(row)));
    body.append(name, make("span", row.note ? "note" : "missing", row.note || "补一句当时发生的事…"));
    const pen = icon("pen");
    pen.classList.add("editIcon");
    btn.append(time, face(label), body, pen);
    btn.onclick = () => openEditor(row);
    return btn;
  }
  function render() {
    const query = search.value.trim();
    const visible = Journal.select(rows, day, query, source.value);
    const isToday = day === today();
    id("demoStrip").hidden = !demo;
    id("demo").textContent = demo ? "退出示例" : "看看示例";
    id("importButton").disabled = demo;
    id("backup").disabled = demo || !rows.length;
    id("cameraPanel").hidden = demo;
    id("warning").hidden = demo || !temporary;
    id("local").textContent = demo ? "示例内容只在此页里显示。" :
      (temporary ? "临时记录只在当前页面保留。" : "保存在这个浏览器。换设备、移动文件或清除浏览器数据前，记得备份整本日志。");
    id("overline").textContent = demo ? "示例日志" : (query ? "整本日志" :
      (isToday ? "今天的情绪日志" : day.slice(0, 4) + " 年 · 情绪日志"));
    const date = id("date");
    date.textContent = query ? "搜索结果" : labelDay(day);
    if (!query) date.append(make("small", "", "星期" + "日一二三四五六"[new Date(day + "T12:00:00").getDay()]));
    const { byDay, bySource } = Journal.summary(visible);
    id("facts").replaceChildren(make("strong", "", (query ? byDay.size + " 天 · " : "") + visible.length + " 条记录"));
    for (const [kind, n] of Object.entries(bySource)) {
      if (n) id("facts").append(make("span", "", Journal.names[kind] + " " + n + " 条"));
    }
    const list = id("entries");
    list.replaceChildren();
    let lastDate = "";
    for (const row of visible.slice(0, limit)) {
      const when = row.at.slice(0, 10);
      if (query && when !== lastDate) {
        const link = make("button", "dateLabel", when + " ›");
        link.onclick = () => go(when);
        list.append(link);
        lastDate = when;
      }
      list.append(item(row));
    }
    id("more").hidden = visible.length <= limit;
    id("blank").hidden = !!visible.length;
    id("dayEnd").hidden = query !== "" || !rows.some(row => row.at.startsWith(day));
    const filtered = query || source.value !== "all";
    id("blankTitle").textContent = filtered ? "没有找到匹配的记录" : (isToday ? "今天，想记下点什么？" : "这一天还没有记录");
    id("blankNote").textContent = filtered ? "试试换一个词，或查看全部来源。" :
      (isToday ? "选一种心情，写一句话，或开启自动记录。" : "日历上有小圆点的日期都可以翻看。");
    id("emptyAction").textContent = filtered ? "清除筛选" : (isToday ? "写下第一笔" : "补一笔");
    id("emptyAction").onclick = () => filtered ? go(day) : openEditor();
    id("jump").value = day;
    renderCalendar();
    week(day);
  }
  id("prevMonth").onclick = () => flip(-1);
  id("nextMonth").onclick = () => flip(1);
  id("today").onclick = () => go(today());
  id("more").onclick = () => { limit += 40; render(); };
  search.oninput = source.onchange = () => { limit = 40; render(); };
  document.querySelectorAll("[data-close]").forEach(button => {
    button.onclick = () => button.closest("dialog").close();
  });

  function pick(label) {
    mood = label;
    for (const button of id("moods").children) button.setAttribute("aria-pressed", String(button.textContent === mood));
  }
  for (const label of Journal.moods) {
    const option = make("button", "", label);
    option.type = "button";
    option.onclick = () => { id("feeling").value = ""; pick(label); };
    id("moods").append(option);
  }
  function ask(value) {
    id("confirmDelete").hidden = !value;
    id("editActions").hidden = value;
  }
  id("feeling").oninput = () => pick(id("feeling").value.trim() ? "" : "随记");
  function openEditor(row) {
    edit = row;
    const fixed = !!row && row.source !== "manual";
    id("editorTitle").textContent = row ? (fixed ? "补充这条记录" : "编辑手记") : "记一笔";
    id("when").disabled = fixed;
    id("when").value = row ? row.at : (search.value.trim() ? today() : day) + Journal.stamp(new Date()).slice(10);
    id("note").value = row?.note || "";
    id("editorError").textContent = "";
    id("askDelete").hidden = !row;
    id("original").hidden = !fixed;
    id("original").textContent = fixed ? "原记录 · " + row.label + (row.score != null ? " " + row.score + "%" : "") + "　可以改成你当时的感受。" : "";
    const choice = row ? Journal.title(row) : "随记";
    id("feeling").value = Journal.moods.includes(choice) ? "" : choice;
    pick(choice);
    ask(false);
    id("editor").showModal();
    id("note").focus();
  }
  id("write").onclick = () => openEditor();
  id("askDelete").onclick = () => { ask(true); id("keep").focus(); };
  id("keep").onclick = () => ask(false);
  id("remove").onclick = () => persist(true);
  id("compose").onsubmit = event => {
    event.preventDefault();
    if (id("confirmDelete").hidden) persist(false);
  };
  let saving = false;
  async function persist(remove) {
    if (saving) return;
    saving = true;
    try {
      let next;
      if (!remove) {
        const note = id("note").value.trim();
        const label = id("feeling").value.trim() || mood || "随记";
        if (label === "随记" && !note) throw Error("写一句话，或选一个心情。");
        if (!edit || edit.source === "manual") {
          const time = id("when").value;
          next = Journal.manual(time.length === 16 ? time + ":00" : time, label, note, edit?.id);
        } else {
          const original = Journal.title({ ...edit, feeling: "" });
          next = Journal.entry({ ...edit, note, feeling: original === label ? "" : label });
        }
      }
      await active.change(next, edit);
      changed();
      id("editor").close();
      if (next && !edit) choose(next.at.slice(0, 10));
      else if (next && !search.value.trim()) {
        day = next.at.slice(0,10);
        month = day.slice(0,7);
      }
      await reload();
      say(remove ? "已删除这条记录" : demo ? "已记入示例" : temporary ? "已暂存，请及时备份" : "已记入本机日志");
    } catch (err) {
      const msg = err.name === "Error" ? err.message : "操作未完成，请检查浏览器的存储空间。";
      if (id("editor").open) id("editorError").textContent = msg;
      else notice(msg);
    } finally { saving = false; }
  }

  function download(filename, text, type) {
    const href = URL.createObjectURL(new Blob([text], { type: type + ";charset=utf-8" }));
    const a = document.createElement("a");
    a.href = href;
    a.download = filename;
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(href), 30000);
  }
  id("backup").onclick = () => {
    if (!demo && rows.length) download("EmotiSense-" + today() + ".json", Journal.backup(rows), "application/json");
  };
  id("exportDay").onclick = () => download(
    (demo ? "示例-" : "") + day + ".md", Journal.markdown(day, rows), "text/markdown");
  const fileInput = id("importFile");
  id("importButton").onclick = () => fileInput.click();
  fileInput.onchange = async () => {
    const file = fileInput.files[0];
    fileInput.value = "";
    if (!file || demo) return;
    try {
      if (file.size > 64 * 1024 * 1024) throw Error("一次可导入 64 MB。请先按日期拆分日志。");
      const content = await file.text();
      if (demo) return;
      const { add, skipped, ignored } = Journal.plan(rows, Journal.read(content));
      batch = add;
      id("importCount").textContent = "新增 " + add.length + " 条，跳过重复记录 " + skipped +
        " 条，略过无法识别或属于分析文字的内容 " + ignored + " 行。";
      id("examples").replaceChildren();
      for (const row of add.slice(0,3)) {
        id("examples").append(make("p", "", row.at.replace("T"," ") + " · " + Journal.title(row) + " · " + details(row)));
      }
      id("examples").hidden = !add.length;
      id("importError").textContent = "";
      id("confirmImport").disabled = !add.length;
      id("previewImport").showModal();
    } catch (err) {
      notice(err.name === "Error" ? err.message : "文件读取失败，请选择 UTF-8 格式的文本或备份。");
    }
  };
  id("previewImport").onclose = () => { batch = null; };
  id("confirmImport").onclick = async () => {
    if (!batch?.length || demo) return;
    const list = batch;
    id("confirmImport").disabled = true;
    try {
      const n = await diary.merge(list);
      changed();
      id("previewImport").close();
      choose(list[0].at.slice(0,10));
      await reload();
      say("已合并 " + n + " 条记录");
    } catch {
      id("importError").textContent = "合并没有完成，请检查浏览器的存储空间。";
      id("confirmImport").disabled = false;
    }
  };

  const video = document.querySelector("video");
  const canvas = make("canvas");
  const isActive = () => camera.running();
  const states = {
    idle: "开启后，表情有变化时会自动记一笔。画面只在本机处理。",
    opening: "请在浏览器中允许使用摄像头。",
    watching: "正在观察表情", away: "请正对镜头", many: "画面里有多张脸，已暂停判断",
    denied: "没有摄像头权限。允许访问后可以重试，也可以直接写手记。",
    missing: "没有找到摄像头。连接设备后可以重试。",
    busy: "摄像头暂时不可用。请关闭占用相机的其他应用再试。",
    ended: "摄像头连接已中断，请重连后再开启。",
    hidden: "离开页面时已停止自动记录。回来后可重新开启。",
    unsaved: "这次表情没有保存。请先备份，检查浏览器存储后再开始。",
    error: "无法启动检测。请试试最新的桌面浏览器，或用本机启动命令打开。"
  };
  const camera = createCamera({
    video,
    getStream() {
      if (!navigator.mediaDevices?.getUserMedia) throw Error("Camera unavailable");
      return navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } }, audio: false
      });
    },
    makeWorker() {
      const url = URL.createObjectURL(new Blob([id("workerSource").textContent], { type: "text/javascript" }));
      try { return new Worker(url); } finally { URL.revokeObjectURL(url); }
    },
    getFrame(video) {
      const shrink = 240 / Math.max(video.videoWidth, video.videoHeight);
      const width = Math.round(video.videoWidth * shrink), height = Math.round(video.videoHeight * shrink);
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width; canvas.height = height;
      }
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(video, 0, 0, width, height);
      const { data } = ctx.getImageData(0, 0, width, height);
      ctx.clearRect(0, 0, width, height);
      const gray = new Uint8Array(width * height);
      for (let i = 0, j = 0; i < data.length; i += 4, j++) {
        gray[j] = (77*data[i] + 150*data[i+1] + 29*data[i+2]) >> 8;
      }
      return { gray, width, height };
    },
    notify(state, index) {
      const running = isActive(), show = running && state !== "opening";
      id("preview").hidden = !show;
      id("cameraPanel").classList.toggle("on", running);
      id("deviceNote").hidden = !running;
      id("power").textContent = running ? "已开启" : "已关闭";
      id("toggleCamera").querySelector("span").textContent = running ? "停止自动记录" : "开始自动记录";
      id("live").textContent = state === "stable" ? "识别到 · " + Journal.expressions[index] : show ? states[state] : "";
      id("explain").textContent = show ? "表情稳定变化时才记一笔。和真实感受不同，点记录就能更正。" : states[state];
    },
    async append(index) {
      if (document.hidden || demo || !isActive()) return;
      const row = Journal.automatic(Journal.stamp(new Date()), index);
      await diary.change(row);
      changed();
      await reload();
      say(row.at.slice(11,16) + " · " + row.label + (temporary ? " 已暂存，请备份" : " 已记入日志"));
    },
  });
  id("toggleCamera").onclick = () => {
    if (isActive()) camera.stop();
    else if (!demo && !document.hidden) camera.start();
  };
  id("exitDemo").onclick = id("demo").onclick = () => {
    if (!diary) return;
    if (isActive()) camera.stop();
    demo = !demo;
    active = demo ? Notebook.memory(Journal.sample(today())) : diary;
    choose(today());
    sync();
  };
  const leave = () => { if (isActive()) camera.stop("hidden"); };
  window.addEventListener("pagehide", leave);
  let previous = today();
  function rollover() {
    const now = today();
    if (now === previous) return;
    if (day === previous && !search.value.trim() && !id("editor").open) choose(now);
    previous = now;
    render();
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) leave();
    else if (active) { rollover(); sync(); }
  });
  setInterval(rollover, 30000);
  async function start() {
    document.querySelector("nav").inert = true;
    try {
      active = diary = await Notebook.open();
      await reload();
    } catch {
      temporary = true;
      active = diary = Notebook.memory();
      id("warning").textContent = "浏览器没有开放本地存储。本页只能临时记录，关闭前请点「备份整本」。";
      await reload();
    }
    document.querySelector("nav").inert = false;
    id("book").inert = false;
    if (typeof BroadcastChannel === "function" && !temporary) {
      try {
        channel = new BroadcastChannel("emotisense-notebook");
        channel.onmessage = () => { if (!demo) sync(); };
      } catch { /* Tab switching also refreshes the notebook. */ }
    }
  }
  start();
})();
