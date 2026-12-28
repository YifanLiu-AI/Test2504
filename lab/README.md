# EmotiSense Lab

[![Python 3.12](https://img.shields.io/badge/Python-3.12-306998)](pyproject.toml) [![Reproduction checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml) [![Locked with uv](../docs/badges/uv.svg)](uv.lock) [![FER2013 accuracy](../docs/badges/accuracy.svg)](results.json)

**Can hand-built image descriptors compete with a pretrained expression classifier?** We combine overlapping gradient histograms and two scales of binary texture patterns in a mirror-invariant kernel. Both training and prediction use NumPy and Pillow. Neural models are optional comparisons.

[中文实验记录](docs/实验记录.md) · [Results JSON](results.json) · [Downloadable report](EmotiSense.html) · [Training recipe](train_v2.py) · [Data manifest](assets.json)

## Open the results offline

Two files have the same name. Choose the one for the task you have in mind.

| I want to… | Open in a browser |
|---|---|
| Explore the confusion matrices and compare methods | [lab/EmotiSense.html](EmotiSense.html) |
| Write a note or revisit a day in the journal | [EmotiSense.html at the repository root](../EmotiSense.html) |

Both pages work from a downloaded checkout. For the report alone, [download the single HTML file](https://github.com/YifanLiu-AI/Test2504/raw/refs/heads/main/lab/EmotiSense.html). The report contains aggregate counts. No face images, model weights or Python environment are needed to read it.

## Try the journal

[Open the product guide](../README.md) to record a day, or [see the English walkthrough](../docs/English.md). The single-file journal uses a compact quadratic mirror kernel. It carries quantized coefficients, with no training images. It matched 4,329 of 7,178 cropped FER2013 labels (60.31%). The larger research model reported below matched 4,505 (62.76%).

[Browser implementation](../journal/vision/expression.js) · [Training code](browser_model.py) · [Cropped and framed results](browser-results.json)

With the verified data and Node.js 22+, run `uv run --locked python check_frames.py --check` to compare the JavaScript classifier with the recorded matrix. Add `--frames` to run the embedded worker with a synthetic surround and face localization.

## Compare the shipped journal with EfficientNet-B0

From `lab/` with [uv](https://docs.astral.sh/uv/) and Node.js 22 or later, run one command. It downloads four test shards and one B0 checkpoint, about 55 MB in addition to the Python environment. It uses the JavaScript classifier included with the journal and needs no training data or GPU. ONNX Runtime is used only for the B0 reference.

```bash
uv run --locked --extra neural python head_to_head.py --fetch --check
```

To find the individual crops where the classifiers disagree, save the predictions to a new file. After the first run the four test shards and B0 checkpoint are already in the local cache.

```bash
uv run --locked --extra neural python head_to_head.py --check --predictions .tmp/paired.csv
```

Each of the 7,178 rows contains a zero-based sample index, the test label, the B0 prediction and the journal prediction. Label IDs 0–6 mean angry, disgusted, fearful, happy, neutral, sad and surprised, in that order. Run with `--v2` after [training the research model](#reproduce-the-main-result) to append a `v2` column. Use a different filename for every run. The CSV contains only numbers, in test-shard order, including repeated crops. `--check` still compares the aggregate results and paired counts against the published reports.

The journal matched 4,329 labels and B0 matched 4,131 on the same 7,178 crops. The journal alone was right on 1,294, B0 alone on 1,096. Both were right on 3,035 and both missed 1,753. The paired difference was **+2.76 percentage points** (95% image bootstrap interval +1.42 to +4.08). On the first occurrence of each unique grayscale crop the difference was +2.78 points. See the [paired counts](journal-vs-b0.json) and [implementation](head_to_head.py).

Omit `--fetch` to work from cached files. Add `--json` to send aggregates to stdout or `--v2` to include your locally trained v2 weights. With `--check`, status 0 indicates a match, 1 reports a difference, and 2 indicates missing inputs or an execution error. No camera is involved. These are labels on aligned crops. In particular, the journal missed more anger and disgust examples than B0 did.

## Try the training code on synthetic data

From the **lab** directory with [uv](https://docs.astral.sh/uv/), run the following. No face photos, weights, camera, tokens or GPU are required. The initial dependency install needs a connection.

```bash
uv sync --locked
uv run --locked python demo.py
uv run --locked python report.py --check
uv run --locked python -m unittest discover -v
```

Expect `PASS · 42 train / 14 test · mirror invariant · synthetic textures only`. Five data-dependent tests are opt-in. The compact model tests also check label order, quantization and reflection symmetry using generated features. The demo fits the real kernel on generated patterns and checks flipped predictions. It does **not** estimate facial-expression accuracy. To inspect the recorded experiments without installing Python, open the checked-out `EmotiSense.html` in a browser.

The report check verifies all eight confusion matrices, paired counts and the generated HTML. Use `uv run --locked python report.py --from-results` to rebuild the page from the recorded JSON alone. Running without flags assembles a new report from a full experiment. Regenerated timing labels use the local operating system and CPU architecture.

The [per-class chart](docs/expressions.svg) comes from the same JSON file. Run `uv run --locked python chart.py --check` to verify the chart, or drop `--check` to redraw it after updating the results.

## Reproduce the main result

```bash
uv run --locked python fetch.py
uv run --locked python train_v2.py
uv run --locked python replay.py
```

The first command uses curl to retrieve pinned [FER2013 WebDataset](https://huggingface.co/datasets/clip-benchmark/wds_fer2013) shards (about 195 MB) into `.tmp/` and checks their hashes. The second writes `models/v2.npz` and `.tmp/v2.json`. Training is CPU-only. The dense training matrix alone needs about 2.7 GiB. Allow additional RAM for features and the solver, especially outside macOS. The reference machine had 16 GiB.

[Replay](replay.py) loads the trained model and recomputes all 7,178 predictions from the verified test shards. It ignores cached predictions. Compare with the committed `results.json` before rebuilding the report.

```text
MATCH | 4505/7178 | accuracy 62.76% | macro F1 61.18% | 0 changed cells
```

Exit codes are 0 for an exact match of all 49 confusion matrix cells, 1 for different counts and 2 for missing or invalid inputs. Add `--json` to see each changed cell. Counts can match even when individual errors differ. Different numerical libraries can also move borderline predictions.

For an optional single prediction, use `uv run --locked python predict.py --method v2 /path/to/consented-face-crop.jpg`. Use a centered, square face crop that you have permission to process. Prediction prints the three highest scores. They are uncalibrated label scores. There is no face detector or inference about a person's inner state. Keep crops, reference features and weights out of commits.

## What changed

| Method | Correct / 7,178 | Accuracy | Macro F1 | Median CPU time |
|---|---:|---:|---:|---:|
| Mirror kernel v1 | 3,967 | 55.27% | 51.06% | 1.33 ms |
| EfficientNet-B0 reference | 4,131 | 57.55% | 52.92% | 12.44 ms |
| **Mirror kernel v2** | **4,505** | **62.76%** | **61.18%** | **8.55 ms** |

Apple M4, one image per request, eight warm-ups followed by the same 256 images. Timing includes preprocessing and excludes model loading, decoding and detection. v2 stores approximately 78 MiB of reference data. It is considerably larger and slower than v1.

- **Split.** Remove 703 training entries identical to a test image and another 1,064 duplicate training entries. Shuffle the remaining 26,942 with seed 42. Use 3,000 for model selection, then refit on the full filtered training set. Keep all test images for the primary metric.
- **Representation.** Pool 16 gradient orientations over a 6×6 grid (45%). Add oriented uniform binary patterns at radius 2 on a 5×5 grid (30%) and radius 1 on a 4×4 grid (25%). Center, normalize and quantize each reference vector to signed 8-bit values.
- **Decision.** Average the original and reflected polynomial kernels. For dot product t use 0.14t + 0.6t² + t³ + t⁴. Solve kernel ridge regression with regularization 0.12, then divide scores by class priors raised to 0.25. See [kernel code](multiscale.py).
- **Limits.** Relative to B0 the improvement was 5.21 percentage points (paired image bootstrap 95% interval 3.87–6.55). Surprise and fear contributed 283 additional hits. Anger and disgust lost 46. Removing duplicate test images left a 5.26-point difference. Development was iterative with earlier test results visible. The comparison uses different training sources, has no subject-level separation and requires independent validation before generalization.

## Rebuild all eight rows

Run in order in a fresh checkout. This also retrieves four optional [EmotiEffLib](https://github.com/sb-ai-lab/EmotiEffLib) baselines, about 95 MB. On a laptop, plug in power and close other compute-heavy jobs before timing. Each script replaces its own generated output. The last script also replaces `results.json` and `EmotiSense.html` with local measurements.

```bash
uv sync --locked --extra neural
uv run --no-sync python fetch.py --neural
for script in classic nonlinear fisher train_v2 benchmark compare_b0 paired timing report; do
  uv run --no-sync python "$script.py" || exit 1
done
EMOTISENSE_FULL=1 uv run --no-sync python -m unittest discover -v
```

Compare integer confusion matrices before comparing timings. If a digest check fails, confirm the URL, expected length and upstream revision in the manifest. For missing artifacts, rerun the corresponding training stage. On Windows use the same Python commands individually and set `EMOTISENSE_FULL` in your shell.

## Explore the development split

After fetching the dataset, run `uv run --locked python multiscale.py` to compare one, two and three feature channels on the 3,000 held-out training examples. The older ablations require the development cache. Generate it with `uv run --locked python mirror2.py` before running `uv run --locked python -m experiments.ablate`. These experiments are optional and require memory comparable to training.

## Attribution and contributions

Inspired by [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/). The comparison data and model files remain subject to their upstream terms. No third-party weights or images are distributed here. For changes to the model, report the validation split, feature dimensions, latency samples, regressions by class and the exact command. Please leave private faces and local file paths out of bug reports.
