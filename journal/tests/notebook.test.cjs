"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const J = require("../core.js");
const Store = require("../store.js");
const example = name => fs.readFileSync(path.join(__dirname, "../../examples",name),"utf8");
const day = "2025-03-08";
const rows = J.sample(day);

test("the example opens on the four events in the product guide", () => {
  assert.equal(J.backup(rows), example("week.json").replace(/\r\n/g,"\n"));
  assert.deepEqual(J.select(rows,day,"").map(J.title), ["如释重负","困惑","惊讶","平静"]);
  const summary = J.summary(J.select(rows,day,""));
  assert.equal(summary.byDay.get(day),4);
  assert.deepEqual(summary.bySource, {manual:1, camera:3, legacy:0});
  assert.deepEqual(summary.periods,[0,3,1,0]);
});
test("calendar dates stay local across leap day and New Year", () => {
  assert.equal(J.move("2024-03-01",-1),"2024-02-29");
  assert.equal(J.move("2024-12-31",1),"2025-01-01");
  assert.equal(J.stamp(new Date(2025,0,1,0,0,3)),"2025-01-01T00:00:03");
  assert.equal(J.validTime("2026-02-29T00:00:00"),false);
  assert.equal(J.validTime("2024-02-29T24:00:00"),false);
});
test("all seven expressions and freely named feelings survive a round trip", () => {
  const events = J.expressions.map((label,i) => J.automatic(day+"T08:05:0"+i,i));
  assert.deepEqual(events.map(J.title),["生气","厌恶","害怕","开心","平静","悲伤","惊讶"]);
  events.push(J.manual(day+"T08:05:59","又期待又紧张",""));
  events.push(J.manual(day+"T08:08:08","随记","跑通了\n≠ 结束"));
  events.push(J.entry({ ...events[0], id:"pre-release",label:"微笑" }));
  assert.deepEqual(J.read(J.backup(events)).rows,J.sort(events));
  assert.throws(() => J.automatic(day+"T08:08:08",7));
});
test("corrections stay searchable and export preserves both descriptions", () => {
  const corrected = J.select(rows,day,"困惑")[0];
  assert.equal(corrected.label,"生气");
  assert.deepEqual(J.select(rows,day,"生气"),[corrected]);
  assert.equal(J.select(rows,day,"散步").length,1);
  assert.equal(J.select(rows,day,"happy","legacy").length,1);
  assert.equal(J.select(rows,day,"","camera").length,3);
  const md = J.markdown(day,rows);
  assert.match(md,/困惑 · 自动记录 · 原记录 生气/);
  assert.doesNotMatch(md,/绕着湖/);
  assert.ok(md.indexOf("09:12") < md.indexOf("10:24"));
});
test("the 2025 timestamped format imports without counting analysis as an event", () => {
  const text = example("emotion_log.txt");
  const loaded = J.read("\uFEFF"+text);
  const preview = J.plan([],loaded);
  assert.equal(preview.add.length,2);
  assert.equal(preview.skipped,1);
  assert.equal(preview.ignored,1);
  assert.equal(preview.add[1].score,98);
  assert.equal(preview.add[1].label,"happy");
  assert.equal(preview.add[0].at,"2025-03-02T16:51:22");
  assert.equal(J.plan(preview.add,J.read(text)).add.length,0);
});
test("reject malformed timestamps and backups before committing a batch", () => {
  for (const input of ["","{","{}", "[]","2025-02-30 01:00:00 检测到高强度情绪：happy (100%)",
    "2025-03-30 01:00:00 检测到高强度情绪：happy (101%)"]) {
    assert.throws(() => J.read(input));
  }
  for (const patch of [{id:"../"},{source:"__proto__"},{label:""},{score:101},
    {at:"2025-03-02T25:00:00"},{note:"x".repeat(1001)},{source:"camera",label:"custom"}]) {
    const text = JSON.stringify({format:"emotisense.journal/1", entries:[rows[0],{...rows[1], ...patch}]});
    assert.throws(() => J.read(text));
  }
  assert.throws(() => J.manual(day+"T00:00:00","随记","  "));
});
test("stale editors cannot overwrite other tabs or restore a deleted event", async () => {
  const book = Store.memory(rows);
  const edited = J.entry({...rows[1],note:"对方早一天寄出了。"});
  await book.change(edited,rows[1]);
  await assert.rejects(book.change(rows[1],rows[1]));
  assert.equal(await book.merge(rows),0);
  assert.deepEqual((await book.all())[1],edited);
  await book.change(null,edited);
  await assert.rejects(book.change(rows[1],edited));
  assert.equal((await book.all()).length,rows.length-1);
});
test("backup merge is repeatable, and demo edits remain separate",async () => {
  const personal = Store.memory(), demo = Store.memory(J.sample(day));
  const batch = J.read(example("week.json")).rows;
  assert.equal(await personal.merge([...batch,...batch]),rows.length);
  assert.equal(await personal.merge(batch),0);
  await demo.change(undefined,rows[0]);
  assert.equal((await personal.all()).length,rows.length);
  assert.equal((await demo.all()).length,rows.length-1);
});
test("plain text stays literal on Markdown export",() => {
  const note = J.manual(day+"T20:15:00","随记","<video> **经历**\n# 另一行");
  const result = J.markdown(day,[note]);
  assert.ok(!result.includes("<video>"));
  assert.match(result,/\n> \\# 另一行/);
});
