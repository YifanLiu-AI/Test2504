// Read verified FER2013 crops from lab/check_frames.py. No files or devices.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const model = require("../journal/vision/weights.js");
const rank = require("../journal/vision/expression.js")(model);
const input = fs.readFileSync(0);
const withLocator = process.argv.includes("--frames");
const withPredictions = process.argv.includes("--predictions");
if (withPredictions && withLocator) throw Error("Use aligned crops for paired scores");
const predictions = [];
if (!input.length || input.length % 2305) throw Error("Expected label + 2304 bytes per crop");
const width = 240, height = 180;
let detected;
const self = { postMessage(message) { detected = message; } };
const page = fs.readFileSync(path.join(__dirname,"..","EmotiSense.html"), "utf8");
const source = page.split('id="workerSource">')[1].split('</script>')[0];
new vm.Script(source).runInNewContext({ self, atob });
const scale = require("../journal/vision/detector.js")(require("../journal/vision/models.js")).scale;
const matrix = model.labels.map(() => Array(7).fill(0));
const missing = Array(7).fill(0), multiple = Array(7).fill(0);
let smallMargin = 0;
for (let i = 0; i < input.length; i += 2305) {
  const row = input[i];
  const pixels = input.subarray(i+1, i+2305);
  let scores;
  if (withLocator) {
    const gray = new Uint8Array(width*height).fill(125);
    const scaled = scale(pixels, 48, 48, 0, 0, 48, 48, 100, 100);
    for (let y = 0; y < 100; y++) {
      gray.set(scaled.subarray(y*100, y*100+100), (40+y)*width+70);
    }
    self.onmessage({ data: { gray, width, height } });
    if (detected.count !== 1) {
      (detected.count > 1 ? multiple : missing)[row]++;
      continue;
    }
    scores = detected.scores;
  } else scores = rank(pixels);
  const ordered = scores.slice().sort((a,b) => b-a);
  smallMargin += Number(ordered[0] - ordered[1] < .035);
  const predicted = scores.indexOf(ordered[0]);
  matrix[row][predicted]++;
  if (withPredictions) predictions.push(predicted);
}
const correct = matrix.reduce((s,line,k) => s+line[k], 0);
const report = { mode: withLocator ? "framed" : "cropped", samples: input.length/2305,
  correct, labels: model.labels, matrix, missing, multiple, smallMargin };
console.log(JSON.stringify(withPredictions ? { ...report, predictions } : report, null, 2));
if (process.argv.includes("--check")) {
  const recorded = require("../lab/browser-results.json");
  require("node:assert/strict").deepEqual(report,recorded[report.mode]);
}
