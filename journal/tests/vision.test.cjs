"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const { expressionEvents, createCamera } = require("../camera.js");
const locator = require("../vision/detector.js")(require("../vision/models.js"));
const model = require("../vision/weights.js");
const rank = require("../vision/expression.js")(model);
const frame = i => ({ count:1, scores:Array.from({length:7},(_,k) => k===i?.8:.1) });

test("one entry per change, for every class including index zero and a return", () => {
  const visit = expressionEvents(), events = [];
  const sequence = [3,4,5,0,6,2,1,3];
  let time = 0;
  for (const label of sequence) {
    for (let k = 0; k < 50; k++) {
      const result = visit(frame(k===12 ? (label+1)%7 : label), time+=300);
      if (result.save) events.push(result.index);
    }
  }
  assert.deepEqual(events,sequence);
});
test("empty scenes, multiple faces and ties do not default to neutral", () => {
  const visit = expressionEvents();
  for (const count of [0,1,3]) {
    for (let i = 0; i < 12; i++) {
      const hit = visit({ count, scores:Array(7).fill(.3) },1000*count+i*100);
      assert.ok(!hit.save);
    }
  }
  assert.ok(!visit({count:1,scores:[NaN]},5000).save);
});
test("a missed frame does not duplicate an entry, returning after a gap does", () => {
  const visit = expressionEvents(), hits = [];
  let time = 0;
  for (const i of [6,6,6,6,-1,6,6,6,6,...Array(14).fill(-1),6,6,6,6]) {
    const r = visit(i < 0 ? { count:0 } : frame(i), time+=300);
    if (r.save) hits.push(r.index);
  }
  assert.deepEqual(hits,[6,6]);
});
test("a suspended tab cannot turn an isolated observation into a stable event", () => {
  const visit = expressionEvents();
  for (const t of [0,300,600,10000,10300,10600]) assert.ok(!visit(frame(4),t).save);
  assert.equal(visit(frame(4),10900).save,true);
});
test("the browser kernel is mirror invariant and uses the documented seven slots", () => {
  assert.deepEqual(model.labels, ["angry","disgusted","fearful","happy","neutral","sad","surprised"]);
  const input = Uint8Array.from({ length:2304 },(_,i)=>(i*i+17*i+(i>>2))%251);
  const reflected = input.map((_,i)=>input[i+47-2*(i%48)]);
  const a = rank(input), b = rank(reflected);
  assert.equal(a.length,7);
  assert.ok(a.every((v,i)=>Number.isFinite(v) && Math.abs(v-b[i])<1e-5));
  assert.throws(()=>rank(input.slice(1)));
});
test("detector geometry, grouping and flat fields", () => {
  const flat = new Uint8Array(240*180).fill(120);
  assert.deepEqual(locator.detect(flat,240,180,rank),{ count:0, face:null, scores:null });
  const [s,q] = locator.integral(new Uint8Array([1,2,3,4]),2,2);
  assert.equal(s.at(-1),10);
  assert.equal(q.at(-1),30);
  const boxes = [10,11,10,100,104,98].map(x=>({x,y:20,size:36}));
  assert.equal(locator.group(boxes).length,2);
  assert.throws(()=>locator.detect(flat,100,100));
});
test("the distributed HTML contains an independently runnable offline worker", () => {
  const page = fs.readFileSync(path.join(__dirname,"../../EmotiSense.html"),"utf8");
  const script = page.split('id="workerSource">')[1].split('</script>')[0];
  let result;
  const self = { postMessage(r) { result = r; } };
  new vm.Script(script).runInNewContext({ self,atob });
  self.onmessage({data:{ gray:new Uint8Array(80*80),width:80,height:80 }});
  assert.equal(result.count,0);
  assert.equal(result.scores,null);
  assert.deepEqual(Object.keys(result).sort(),["count","scores"]);
});

function device(patch = {}) {
  let ended, stopped=0, terminated=0, now=0, count=0, onTimer;
  const track = { stop(){stopped++;}, addEventListener(name,fn){ if (name==="ended") ended=fn; } };
  const stream = { getTracks:()=>[track] };
  const worker = { terminate(){ terminated++; },postMessage() {count++;} };
  const video = { srcObject:null, play:async()=>{} };
  const events = [], states=[];
  const cam = createCamera({
    getStream:async()=>stream, video,
    makeWorker:()=>worker, getFrame:()=>({gray:new Uint8Array(36*36),width:36,height:36}),
    clock:()=>now+=300, notify:state=>states.push(state), append:async i=>events.push(i),
    schedule:fn=>{ onTimer=fn;return 1; }, cancel:()=>{ onTimer=null; }, ...patch,
  });
  return { cam,video,worker,stream,events,states, end:()=>ended(), tick:()=>onTimer(),
    stats:()=>({stopped,terminated,count}) };
}
test("camera starts only explicitly and releases its track on device interruption",async () => {
  const d=device();
  assert.equal(d.cam.running(),false);
  await d.cam.start();await d.cam.start();
  assert.equal(d.stats().count,1);
  for(let k=0;k<7;k++){await d.worker.onmessage({data:frame(0)});d.tick();}
  assert.deepEqual(d.events,[0]);
  d.end();
  assert.equal(d.video.srcObject,null);
  assert.deepEqual(d.stats(),{stopped:1,terminated:1,count:8});
  assert.equal(d.states.at(-1),"ended");
  await d.worker.onmessage({data:frame(1)});
  assert.deepEqual(d.events,[0]);
});
test("late permission after cancellation immediately closes the incoming stream",async () => {
  let allow;
  const d=device({ getStream:()=>new Promise(resolve=>{allow=resolve;}) });
  const pending=d.cam.start();
  d.cam.stop("hidden");
  allow(d.stream);
  await pending;
  assert.equal(d.stats().stopped,1);
  assert.equal(d.video.srcObject,null);
  assert.equal(d.states.at(-1),"hidden");
});
test("permission denied and worker failure both leave the device off",async () => {
  for(const [name,state] of [["NotAllowedError","denied"],["NotReadableError","busy"],["NotFoundError","missing"]]){
    const d=device({getStream:async()=>{throw Object.assign(Error(),{name});}});
    await d.cam.start();
    assert.equal(d.states.at(-1),state);
    assert.equal(d.cam.running(),false);
  }
  const d=device();await d.cam.start();d.worker.onerror();
  assert.equal(d.stats().stopped,1);
  assert.equal(d.cam.running(),false);
});
test("an unresponsive worker or a failed write releases the camera",async () => {
  const d=device();await d.cam.start();d.tick();
  assert.equal(d.states.at(-1),"error");
  assert.equal(d.stats().stopped,1);
  const full=device({append:async()=>{throw Error("quota");}});
  await full.cam.start();
  for(let i=0;i<4;i++)await full.worker.onmessage({data:frame(5)});
  assert.equal(full.states.at(-1),"unsaved");
  assert.equal(full.stats().stopped,1);
});
