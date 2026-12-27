/* Seven-class mirror kernel for 48 x 48 grayscale crops. The portable
   coefficients come from lab/browser_model.py. All arrays here are local. */
"use strict";

function makeExpressionReader(params) {
  const uniform = new Uint8Array(256).fill(58);
  let next = 0;
  for (let code = 0; code < 256; code++) {
    let transitions = 0;
    for (let b = 0; b < 8; b++) transitions += ((code >> b) ^ (code >> ((b+1)%8))) & 1;
    if (transitions <= 2) uniform[code] = next++;
  }

  function decompress({ scales, codes }) {
    const bytes = atob(codes);
    const result = new Float32Array(bytes.length);
    const d = bytes.length / scales.length;
    if (!Number.isInteger(d)) throw new Error("Invalid coefficient block");
    for (let r = 0; r < scales.length; r++) {
      for (let j = 0; j < d; j++) {
        const v = bytes.charCodeAt(r*d+j);
        result[r*d+j] = (v >= 128 ? v-256 : v) * scales[r];
      }
    }
    return result;
  }

  function multiply(x, matrix, n) {
    const result = new Float64Array(n);
    let k = 0;
    for (let i = 0; i < n; i++) {
      let s = 0;
      for (let j = 0; j < x.length; j++) s += x[j] * matrix[k++];
      result[i] = s;
    }
    return result;
  }

  function compile(group) {
    const side = Number(group.key[1]), bins = group.key[0] === "s" ? 16 : 59;
    const table = [];
    for (let j = 0; j < 48; j++) {
      const pos = (j+.5)*side/48;
      const neighbors = [];
      for (let i = 0; i < side; i++) {
        const value = 1-Math.abs(pos-i-.5);
        if (value > 0) neighbors.push({ i, value });
      }
      table.push(neighbors);
    }
    const weights = [];
    for (let y = 0; y < side; y++) {
      for (let x = 0; x < side; x++) {
        weights.push(Math.exp(-2.5*((x+.5)/side-.5)**2 - 1.8*((y+.5)/side-.56)**2));
      }
    }
    const tap = [];
    for (const ys of table) {
      for (const xs of table) {
        const index = [];
        for (const a of ys) {
          for (const b of xs) index.push((a.i*side+b.i)*bins, a.value*b.value);
        }
        tap.push(index);
      }
    }
    const blocks = group.blocks.map(b => ({
      sign: b.sign, left: b.left, right: b.right, rank: b.projection.scales.length,
      projection: decompress(b.projection), triangle: decompress(b.triangle),
    }));
    return { key: group.key, bins, weights, tap, center: group.center, linear: decompress(group.linear), blocks };
  }
  const channels = params.groups.map(compile);
  const normalizer = params.prior.map(x => x**params.power);
  const reflect = n => n < 0 ? -n : n > 47 ? 94-n : n;
  function descriptor(group, gray, smooth) {
    const { bins, weights, tap, center } = group;
    const values = new Float64Array(center.length);
    const radius = Number(group.key[2]);
    const offsets = bins === 59 ? [1,49,48,47,-1,-49,-48,-47].map(n => n*radius) : null;
    for (let y = 0; y < 48; y++) {
      const above = 48*reflect(y-1), row = y*48, below = 48*reflect(y+1);
      for (let x = 0; x < 48; x++) {
        const pixel = row+x, entries = tap[pixel];
        if (bins === 16) {
          const l = reflect(x-1), r = reflect(x+1);
          const dx = gray[above+r]+2*gray[row+r]+gray[below+r] - gray[above+l]-2*gray[row+l]-gray[below+l];
          const dy = gray[below+l]+2*gray[below+x]+gray[below+r] - gray[above+l]-2*gray[above+x]-gray[above+r];
          const mag = Math.sqrt(Math.hypot(dx, dy));
          const angle = Math.atan2(dy, dx)*8/Math.PI, lo = Math.floor(angle);
          const a = (lo+16)%16, b = (lo+17)%16;
          const v1 = mag*(angle-lo), v0 = mag-v1;
          for (let k = 0; k < entries.length; k += 2) {
            values[entries[k]+a] += entries[k+1]*v0;
            values[entries[k]+b] += entries[k+1]*v1;
          }
        } else {
          let code = 0;
          const c = smooth[pixel];
          if (x >= radius && x+radius < 48 && y >= radius && y+radius < 48) {
            for (let b = 0; b < 8; b++) if (smooth[pixel+offsets[b]] >= c) code |= 1<<b;
          } else {
            const u = 48*reflect(y-radius), d = 48*reflect(y+radius);
            const l = reflect(x-radius), r = reflect(x+radius);
            const edge = [row+r,d+r,d+x,d+l,row+l,u+l,u+x,u+r];
            for (let b = 0; b < 8; b++) if (smooth[edge[b]] >= c) code |= 1<<b;
          }
          const slot = uniform[code];
          for (let k = 0; k < entries.length; k += 2) values[entries[k]+slot] += entries[k+1];
        }
      }
    }
    let ss = 0;
    for (let i = 0; i < weights.length; i++) {
      const end = (i+1)*bins;
      let sum = 0;
      for (let j = i*bins; j < end; j++) sum += values[j];
      const factor = weights[i]/Math.max(1e-6,Math.sqrt(sum));
      for (let j = i*bins; j < end; j++) {
        values[j] = Math.sqrt(values[j])*factor - center[j];
        ss += values[j]**2;
      }
    }
    const norm = Math.max(Math.sqrt(ss),1e-6);
    for (let j = 0; j < values.length; j++) values[j] /= norm;
    return values;
  }

  function quadratic(x, block, scores) {
    const { sign, left, right, rank, projection, triangle } = block;
    const both = new Float64Array(left.length);
    for (let j = 0; j < both.length; j++) both[j] = x[left[j]] + sign*x[right[j]];
    const z = multiply(both, projection, rank);
    let p = 0;
    for (let k = 0; k < 7; k++) {
      let score = 0;
      for (let i = 0; i < rank; i++) {
        let s = 0;
        for (let j = 0; j <= i; j++) s += z[j] * triangle[p++];
        score += z[i]*s;
      }
      scores[k] += score;
    }
  }
  return function rank(gray) {
    if (gray.length !== 2304) throw new Error("Expected a grayscale 48 by 48 crop");
    const smooth = new Uint16Array(2304);
    for (let y = 0; y < 48; y++) {
      const top = 48*reflect(y-1), middle = 48*y, bottom = 48*reflect(y+1);
      for (let x = 0; x < 48; x++) {
        const l = reflect(x-1), r = reflect(x+1);
        smooth[middle+x] = gray[top+l]+2*gray[top+x]+gray[top+r]
          + 2*(gray[middle+l]+2*gray[middle+x]+gray[middle+r])
          + gray[bottom+l]+2*gray[bottom+x]+gray[bottom+r];
      }
    }
    const scores = params.prior.slice();
    for (const channel of channels) {
      const x = descriptor(channel, gray, smooth);
      const linear = multiply(x, channel.linear, 7);
      for (let k = 0; k < 7; k++) scores[k] += linear[k];
      for (const block of channel.blocks) quadratic(x, block, scores);
    }
    return scores.map((s,k) => s / normalizer[k]);
  };
}
if (typeof module !== "undefined") module.exports = makeExpressionReader;
