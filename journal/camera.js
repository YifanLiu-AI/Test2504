"use strict";
// One entry per stable change. Wait for four agreeing frames out of five.
// A gap in observations cannot artificially extend a run.
function expressionEvents() {
  let window = [], last = null, previous = null, gap = null;
  return function observe({ count, scores }, now) {
    if (last !== null && (now < last || now - last > 1400)) {
      window = [];
      if (now - last > 3500 || now < last) previous = null;
    }
    last = now;
    if (count !== 1) {
      if (gap === null) gap = now;
      if (now - gap >= 3500) previous = null;
      window = [];
      return { state: count > 1 ? "many" : "away" };
    }
    gap = null;
    if (!scores || scores.length !== 7 || !Array.from(scores).every(Number.isFinite)) {
      window = [];
      return { state: "watching" };
    }
    const order = [0,1,2,3,4,5,6].sort((a,b) => scores[b] - scores[a]);
    const winner = order[0];
    const margin = scores[winner] - scores[order[1]];
    window.push({ winner, margin, now });
    if (window.length > 5) window.shift();
    const group = window.filter(r => r.winner === winner);
    if (group.length < 4 || now - group[0].now < 750 ||
        group.reduce((s,r) => s+r.margin, 0)/group.length < 0.035) {
      return { state: "watching" };
    }
    const save = winner !== previous;
    previous = winner;
    return { state: "stable", index: winner, save };
  };
}

function createCamera({ video, getStream, makeWorker, getFrame, notify, append,
                        clock = () => performance.now(), schedule = setTimeout, cancel = clearTimeout }) {
  let token = 0, stream, worker, timer, active = false;
  const stopTracks = media => media?.getTracks().forEach(track => track.stop());
  function stop(reason = "idle") {
    ++token;
    active = false;
    cancel(timer);
    worker?.terminate();
    worker = null;
    video.srcObject = null;
    const current = stream;
    stream = null;
    stopTracks(current);
    notify(reason);
  }
  async function start() {
    if (active) return;
    const run = ++token;
    active = true;
    notify("opening");
    const observe = expressionEvents();
    try {
      const media = await getStream();
      // Permission can be granted after closing the panel or switching tabs.
      if (token !== run) { stopTracks(media); return; }
      stream = media;
      for (const track of stream.getTracks()) {
        track.addEventListener("ended", () => { if (run === token) stop("ended"); });
      }
      video.srcObject = stream;
      await video.play();
      if (run !== token) return;
      worker = makeWorker();
      const send = () => {
        if (run !== token) return;
        try {
          const { gray, width, height } = getFrame(video);
          worker.postMessage({ gray, width, height }, [gray.buffer]);
          timer = schedule(() => { if (run === token) stop("error"); }, 8000);
        } catch { stop("error"); }
      };
      worker.onerror = () => { if (run === token) stop("error"); };
      worker.onmessage = async ({ data }) => {
        if (run !== token) return;
        cancel(timer);
        const result = observe(data, clock());
        notify(result.state, result.index);
        if (result.save) {
          try { await append(result.index); }
          catch { if (run === token) stop("unsaved"); return; }
        }
        if (run === token) timer = schedule(send, 280);
      };
      notify("watching");
      send();
    } catch (err) {
      if (run !== token) return;
      const reason = { NotAllowedError: "denied", NotFoundError: "missing",
        NotReadableError: "busy", SecurityError: "denied" }[err?.name];
      stop(reason || "error");
    }
  }
  return { start, stop, running: () => active };
}
if (typeof module !== "undefined") module.exports = { expressionEvents, createCamera };
