"use strict";
(() => {
  const id = name => document.getElementById(name);
  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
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
    id("date").focus({preventScroll:true});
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
    return reload().catch(() => notice("日志读取失败，备份后重试。"));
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
    for (const [k,d] of week.entries()) {
      const n = counts[k];
      const btn = make("button", "barDay");
      btn.setAttribute("aria-label", d + "，" + n + " 条记录");
      btn.setAttribute("aria-pressed", String(d === selected));
      btn.onclick = () => go(d);
      btn.append(make("span","amount",String(n)),make("span","",Number(d.slice(5,7))+"/"+Number(d.slice(-2))));
      id("weekBars").append(btn);
    }
  }
  function flip(step) {
    const d = new Date(month + "-01T12:00:00");
    d.setMonth(d.getMonth() + step);
    month = Journal.date(d).slice(0, 7);
    renderCalendar();
  }
  function item(row) {
    const btn = make("button", "event");
    const time = make("time", "", row.at.slice(11,16));
    time.dateTime = row.at;
    time.title = row.at.replace("T", " ");
    const body = make("span", "eventText"), name = make("span", "itemName");
    const label = Journal.title(row);
    name.append(make("b", "", label), make("span", "tag " + row.source, details(row)));
    body.append(name);
    if (row.note) body.append(make("span", "note", row.note));
    btn.dataset.entryId = row.id;
    btn.append(time, body);
    btn.onclick = () => openEditor(row);
    return btn;
  }
  function render() {
    const query = search.value.trim();
    const visible = Journal.select(rows, day, query, source.value);
    const isToday = day === today();
    id("demoStrip").hidden = !demo;
    id("demo").hidden = demo;
    id("importButton").disabled = demo;
    id("backup").disabled = demo || !rows.length;
    id("cameraPanel").hidden = demo;
    id("warning").hidden = demo || !temporary;
    id("local").textContent = demo ? "虚构日志" :
      (temporary ? "临时存储" : "保存在当前浏览器");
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
        const link = make("button", "dateLabel", when);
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
    id("blankTitle").textContent = filtered ? "没有匹配的记录" : "当天暂无记录";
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
    id("original").textContent = fixed ? "原记录 · " + row.label + (row.score != null ? " " + row.score + "%" : "") : "";
    const choice = row ? Journal.title(row) : "随记";
    id("feeling").value = Journal.moods.includes(choice) ? "" : choice;
    pick(choice);
    ask(false);
    id("editor").showModal();
    id("note").focus();
  }
  id("write").onclick = () => openEditor();
  id("askDelete").onclick = () => { ask(true); id("keep").focus(); };
  id("keep").onclick = () => { ask(false); id("askDelete").focus(); };
  id("remove").onclick = () => persist(true);
  id("compose").onsubmit = event => {
    event.preventDefault();
    if (id("confirmDelete").hidden) persist(false);
  };
  let saving = false;
  async function persist(remove) {
    if (saving) return;
    saving = true;
    let stored = false;
    id("save").disabled = id("remove").disabled = true;
    try {
      let next;
      if (!remove) {
        const note = id("note").value.trim();
        const label = id("feeling").value.trim() || mood || "随记";
        if (label === "随记" && !note) throw Error("心情和备注至少填一项。");
        if (!edit || edit.source === "manual") {
          const time = id("when").value;
          next = Journal.manual(time.length === 16 ? time + ":00" : time, label, note, edit?.id);
        } else {
          const original = Journal.title({ ...edit, feeling: "" });
          next = Journal.entry({ ...edit, note, feeling: original === label ? "" : label });
        }
      }
      await active.change(next, edit);
      stored = true;
      changed();
      id("editor").close();
      if (next && !edit) choose(next.at.slice(0, 10));
      else if (next && !search.value.trim()) {
        day = next.at.slice(0,10);
        month = day.slice(0,7);
      }
      await reload();
      const target = [...id("entries").children].find(button => next && button.dataset.entryId === next.id);
      (target || id("write")).focus({preventScroll: true});
      say(remove ? "已删除这条记录" : demo ? "已记入示例" : temporary ? "已暂存，请及时备份" : "已记入本机日志");
    } catch (err) {
      const msg = stored ? "记录已更新，读取日志失败。" :
        err.name === "Error" ? err.message : "写入失败，检查存储空间后重试。";
      if (id("editor").open) {
        id("editorError").textContent = msg;
        if (id("confirmDelete").hidden) id("note").focus();
      }
      else notice(msg);
    } finally {
      saving = false;
      id("save").disabled = id("remove").disabled = false;
    }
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
  let importVersion = 0;
  id("importButton").onclick = () => fileInput.click();
  fileInput.onchange = async () => {
    const file = fileInput.files[0];
    fileInput.value = "";
    if (!file || demo) return;
    const request = ++importVersion;
    try {
      if (file.size > 64 * 1024 * 1024) throw Error("文件超过 64 MiB，请按日期拆分。");
      const content = await file.text();
      if (demo || request !== importVersion) return;
      const { add, skipped, ignored } = Journal.plan(rows, Journal.read(content));
      batch = add;
      id("importCount").textContent = "新增 " + add.length + " 条 · 重复 " + skipped +
        " 条 · 忽略 " + ignored + " 行";
      id("examples").replaceChildren();
      for (const row of add.slice(0,3)) {
        id("examples").append(make("p", "", row.at.replace("T"," ") + " · " + Journal.title(row) + " · " + details(row)));
      }
      id("examples").hidden = !add.length;
      id("importError").textContent = "";
      id("confirmImport").disabled = !add.length;
      id("previewImport").showModal();
    } catch (err) {
      if (request === importVersion) notice(err.name === "Error" ? err.message : "读取失败，需要 UTF-8 日志或 JSON 备份。");
    }
  };
  id("previewImport").onclose = () => { batch = null; };
  id("confirmImport").onclick = async () => {
    if (!batch?.length || demo) return;
    const list = batch;
    let merged = false;
    id("confirmImport").disabled = true;
    try {
      const n = await diary.merge(list);
      merged = true;
      changed();
      id("previewImport").close();
      choose(list[0].at.slice(0,10));
      await reload();
      say("已合并 " + n + " 条记录");
    } catch {
      if (id("previewImport").open) id("importError").textContent = "合并失败，检查存储空间后重试。";
      else notice(merged ? "已合并，重新读取日志失败。" : "合并失败，检查存储空间后重试。");
      id("confirmImport").disabled = false;
    }
  };

  const video = document.querySelector("video");
  const canvas = make("canvas");
  const isActive = () => camera.running();
  const states = {
    idle: "仅本机处理 · 不保存画面",
    opening: "等待摄像头授权",
    watching: "检测中", away: "未检测到人脸", many: "多张人脸，已暂停",
    denied: "相机权限被拒绝，授权后重试。",
    missing: "未找到相机，连接后重试。",
    busy: "相机被占用，释放后重试。",
    ended: "相机已断开，重连后重试。",
    hidden: "页面已切到后台，记录已停止。",
    unsaved: "保存失败，检查存储空间后重试。",
    error: "检测启动失败，可从本机服务重试。"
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
      id("deviceNote").hidden = !show;
      id("power").textContent = running ? "已开启" : "已关闭";
      id("toggleCamera").querySelector("span").textContent = running ? "停止自动记录" : "开始自动记录";
      id("live").textContent = state === "stable" ? "识别到 · " + Journal.expressions[index] : show ? states[state] : "";
      id("explain").hidden = show;
      id("explain").textContent = show ? "" : states[state];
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
    ++importVersion;
    if (isActive()) camera.stop();
    demo = !demo;
    active = demo ? Notebook.memory(Journal.sample(today())) : diary;
    choose(today());
    sync().then(() => id(demo ? "exitDemo" : "demo").focus());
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
      id("warning").textContent = "本机存储不可用。临时记录关闭后丢失，请先备份。";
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
