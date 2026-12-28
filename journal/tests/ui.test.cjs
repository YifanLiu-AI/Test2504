"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const vm = require("node:vm");
const Journal = require("../core.js");
const Notebook = require("../store.js");
const page = readFileSync(join(__dirname, "../../EmotiSense.html"), "utf8");
const ui = readFileSync(join(__dirname, "../ui/app.js"), "utf8");
const tick = () => new Promise(resolve => setImmediate(resolve));

async function mount(temporary = false) {
  const elements = new Map();
  const node = () => ({
    value: "", children: [], dataset: {}, attrs: {}, classList: { add() {}, toggle() {} },
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren(...nodes) { this.children = nodes; },
    setAttribute(name, value) { this.attrs[name] = value; },
    focus() { document.activeElement = this; },
    showModal() { this.open = true; },
    close() { this.open = false; this.onclose?.(); },
  });
  for (const [, id] of page.matchAll(/\sid="([\w-]+)"/g)) elements.set(id, node());
  const byId = name => {
    assert.ok(elements.has(name), "unknown element " + name);
    return elements.get(name);
  };
  byId("source").value = "all";
  const document = {
    getElementById: byId, createElement: node, querySelector: node, querySelectorAll: () => [],
    addEventListener() {}, hidden: false,
  };
  const db = Notebook.memory();
  vm.runInNewContext(ui, {
    Journal,
    Notebook: {...Notebook, async open() { if (temporary) throw Error(); return db; }},
    createCamera: () => ({running: () => false, start: () => assert.fail("camera started")}),
    document, window: {addEventListener() {}, matchMedia: () => ({matches:false})},
    setInterval() {}, setTimeout() {}, clearTimeout() {},
  });
  await tick();
  return {byId, db, document};
}

test("camera-free demo, search reset, keyboard focus and edit stay in the demo store", async () => {
  const {byId, db, document} = await mount();
  assert.equal(byId("blank").hidden, false);
  byId("demo").onclick();
  await tick();
  assert.equal(document.activeElement, byId("exitDemo"));
  assert.equal(byId("entries").children.length, 4);
  assert.equal(byId("weekBars").children.length, 7);
  assert.ok(byId("cameraPanel").hidden);
  byId("search").value = "不存在的示例内容";
  byId("search").oninput();
  assert.equal(byId("emptyAction").textContent, "清除筛选");
  byId("emptyAction").onclick();
  assert.equal(document.activeElement, byId("date"));
  byId("entries").children[0].onclick();
  assert.equal(document.activeElement, byId("note"));
  byId("askDelete").onclick();
  byId("keep").onclick();
  assert.equal(document.activeElement, byId("askDelete"));
  byId("note").value = "临时修改";
  byId("compose").onsubmit({preventDefault() {}});
  await tick();
  assert.equal(document.activeElement, byId("entries").children[0]);
  byId("exitDemo").onclick();
  await tick();
  assert.equal(document.activeElement, byId("demo"));
  assert.equal(byId("entries").children.length, 0);
  assert.deepEqual(await db.all(), []);
});

test("temporary storage, invalid file, preview and explicit import preserve visible state", async () => {
  const {byId} = await mount(true);
  assert.equal(byId("warning").hidden, false);
  const file = byId("importFile");
  file.files = [{size: 80000000}];
  await file.onchange();
  assert.match(byId("message").textContent, /64 MiB/);
  byId("notice").close();
  file.files = [{size: 1200, text: async () => Journal.backup(Journal.sample("2025-03-08"))}];
  await file.onchange();
  assert.ok(byId("previewImport").open);
  assert.equal(byId("entries").children.length, 0);
  await byId("confirmImport").onclick();
  assert.equal(byId("entries").children.length, 4);
  assert.equal(byId("backup").disabled, false);
});

test("portable journal and lab use semantic controls with dark and reduced-motion styles", () => {
  const lab = readFileSync(join(__dirname, "../../lab/EmotiSense.html"), "utf8");
  for (const html of [page, lab]) {
    assert.doesNotMatch(html, /<svg\b|border-left\s*:|createElementNS\(/i);
    assert.match(html, /prefers-color-scheme:\s*dark/);
    assert.match(html, /prefers-reduced-motion:\s*reduce/);
    assert.match(html, /:focus-visible/);
  }
});

test("offline laboratory retains sorting, all seven classes and the selected method", () => {
  const lab = readFileSync(join(__dirname, "../../lab/EmotiSense.html"), "utf8");
  const script = /<script>([\s\S]*?)<\/script>/.exec(lab)[1];
  const nodes = {};
  let focus = false;
  const document = {
    getElementById(id) {
      return nodes[id] ??= {
        value: id === "sort" ? "accuracy" : "", options: [],
        add(option) { this.options.push(option); },
        querySelector() { return { focus() { focus = true; } }; },
      };
    },
    createElement() { return { get innerHTML() { return this.textContent; } }; },
  };
  vm.runInNewContext(script, {document, Option: function (text, value) { this.text = text; this.value = value; }});
  assert.equal(nodes.model.options.length, 8);
  assert.equal(nodes.matrix.innerHTML.match(/scope="row"/g).length, 7);
  assert.equal(nodes.classes.innerHTML.match(/scope="row"/g).length, 7);
  const original = nodes.ranking.innerHTML;
  nodes.sort.value = "bytes";
  nodes.sort.onchange();
  assert.notEqual(nodes.ranking.innerHTML, original);
  nodes.ranking.onclick({target:{dataset:{i:"0"}}});
  assert.equal(focus, true);
  assert.ok(nodes.summary.textContent.includes(nodes.model.options[0].text));
  assert.match(nodes.ranking.innerHTML, /aria-pressed="true" data-i="0"/);
});

test("a slow import cannot reopen its preview after a switch to the demo and back", async () => {
  const {byId} = await mount();
  let resolve;
  const file = byId("importFile");
  file.files = [{size: 1200, text: () => new Promise(done => { resolve = done; })}];
  const load = file.onchange();
  byId("demo").onclick();
  await tick();
  byId("exitDemo").onclick();
  await tick();
  resolve(Journal.backup(Journal.sample("2025-03-08")));
  await load;
  assert.ok(!byId("previewImport").open);
  assert.equal(byId("entries").children.length, 0);
});
