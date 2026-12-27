/* Frontal face locator. Each Haar feature compares sums over rectangles.
   The classifier rejects weak candidates at the first failing stage. */
"use strict";

function makeDetector(models) {
  // Compile rectangles into offsets relative to a window at one pyramid level.
  function prepare(model, width) {
    const stride = width + 1;
    return model.stages.map(([cut, trees]) => ({
      cut: cut - 1e-5,
      trees: trees.map(([threshold, left, right, ...rects]) => {
        const offsets = [];
        for (const [x, y, w, h, weight] of rects) {
          const a = y * stride + x;
          const b = a + h * stride;
          offsets.push(a, a + w, b, b + w, weight);
        }
        return { threshold, left, right, offsets };
      }),
    }));
  }

  function scale(src, width, height, x0, y0, spanX, spanY, w, h) {
    const dst = new Uint8Array(w * h);
    for (let j = 0; j < h; j++) {
      const y = Math.max(0, Math.min(height - 1, y0 + (j + 0.5) * spanY / h - 0.5));
      const iy = Math.floor(y), fy = y - iy;
      const top = iy * width, bottom = Math.min(iy + 1, height - 1) * width;
      for (let i = 0; i < w; i++) {
        const x = Math.max(0, Math.min(width - 1, x0 + (i + 0.5) * spanX / w - 0.5));
        const a = Math.floor(x), b = Math.min(a + 1, width - 1), fx = x - a;
        const u = src[top + a] * (1 - fx) + src[top + b] * fx;
        const v = src[bottom + a] * (1 - fx) + src[bottom + b] * fx;
        dst[j * w + i] = Math.round(u * (1 - fy) + v * fy);
      }
    }
    return dst;
  }

  function integral(img, w, h) {
    const stride = w + 1;
    const sums = new Float64Array(stride * (h + 1));
    const squares = new Float64Array(sums.length);
    for (let y = 0; y < h; y++) {
      let s = 0, q = 0;
      for (let x = 0; x < w; x++) {
        const value = img[y * w + x];
        s += value;
        q += value * value;
        const pos = (y + 1) * stride + x + 1;
        sums[pos] = sums[pos - stride] + s;
        squares[pos] = squares[pos - stride] + q;
      }
    }
    return [sums, squares];
  }

  const cache = new Map();
  function scan(gray, w, h, model, left, right, top, bottom, step, found) {
    const key = w;
    if (!cache.has(key)) {
      if (cache.size >= 48) cache.clear();
      cache.set(key, prepare(model, w));
    }
    const stages = cache.get(key);
    const [sum, sq] = integral(gray, w, h);
    const stride = w + 1, area = (model.width - 2) * (model.height - 2);
    const dx = model.width - 2, dy = (model.height - 2) * stride;
    const endX = Math.min(w - model.width, right);
    const endY = Math.min(h - model.height, bottom);
    for (let y = Math.max(0, top); y <= endY; y += step) {
      windowLoop: for (let x = Math.max(0, left); x <= endX; x += step) {
        const o = y * stride + x;
        const t = o + stride + 1;
        const s = sum[t] - sum[t + dx] - sum[t + dy] + sum[t + dx + dy];
        const q = sq[t] - sq[t + dx] - sq[t + dy] + sq[t + dx + dy];
        const norm = Math.sqrt(Math.max(0, area * q - s * s));
        if (norm < area * 6) continue;
        for (const stage of stages) {
          let score = 0;
          for (const node of stage.trees) {
            const a = node.offsets;
            let value = 0;
            for (let k = 0; k < a.length; k += 5) {
              value += (sum[o+a[k]] - sum[o+a[k+1]] - sum[o+a[k+2]] + sum[o+a[k+3]]) * a[k+4];
            }
            score += value < node.threshold * norm ? node.left : node.right;
          }
          if (score < stage.cut) continue windowLoop;
        }
        found(x, y);
      }
    }
  }

  function group(windows) {
    const sets = [];
    for (const hit of windows) {
      const same = sets.find(g => {
        const radius = Math.min(g.size, hit.size) * 0.3;
        return Math.abs(hit.x - g.x) < radius && Math.abs(hit.y - g.y) < radius
          && Math.max(g.size, hit.size) < Math.min(g.size, hit.size) * 1.85;
      });
      if (!same) {
        sets.push({ ...hit, votes: 1 });
      } else {
        same.votes++;
        for (const key of ["x", "y", "size"]) same[key] += (hit[key] - same[key]) / same.votes;
      }
    }
    sets.sort((a, b) => b.votes - a.votes);
    const distinct = [];
    for (const g of sets) {
      if (g.votes < 3) continue;
      if (distinct.some(a => Math.hypot(a.x - g.x, a.y - g.y) < Math.max(a.size, g.size) * .52)) continue;
      distinct.push(g);
    }
    return distinct;
  }

  function faces(src, width, height) {
    const model = models.face, side = Math.min(width, height);
    const hits = [];
    for (let size = Math.max(26, side * .21); size <= side * 1.01; size *= 1.145) {
      const w = Math.round(width * model.width / size);
      const h = Math.round(height * model.height / size);
      const gray = scale(src, width, height, 0, 0, width, height, w, h);
      scan(gray, w, h, model, 0, w, 0, h, Math.max(w, h) > 85 ? 2 : 1, (x, y) => {
        hits.push({ x: (x + model.width / 2) * width / w, y: (y + model.height / 2) * height / h, size });
      });
    }
    return group(hits);
  }

  function detect(gray, width, height, rank) {
    if (width * height !== gray.length || !Number.isInteger(width) || !Number.isInteger(height)
        || width < 36 || height < 36 || Math.max(width, height) > 512) {
      throw new RangeError("Expected one grayscale frame between 36 and 512 pixels per side");
    }
    const candidates = faces(gray, width, height);
    const face = candidates.length === 1 ? candidates[0] : null;
    if (!face || !rank) return { count: candidates.length, face, scores: null };
    // Air around the face varies by camera and distance. Average three
    // nearby crops instead of committing to exact Haar window boundaries.
    const scores = Array(7).fill(0);
    const factors = [.94, 1.03, 1.12];
    for (const factor of factors) {
      const size = face.size*factor;
      const crop = scale(gray, width, height, face.x-size/2, face.y+face.size*.02-size/2,
                         size, size, 48, 48);
      const value = rank(crop);
      for (let i = 0; i < 7; i++) scores[i] += value[i]/factors.length;
    }
    return { count: 1, face, scores };
  }
  return { detect, faces, group, scale, integral };
}
if (typeof module !== "undefined") module.exports = makeDetector;
