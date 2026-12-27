# EmotiSense

[![Lab checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml) [![Application CI](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml) [![License MIT](https://img.shields.io/badge/license-MIT-087f73)](LICENSE) [![Release](https://img.shields.io/github/v/release/YifanLiu-AI/Test2504)](https://github.com/YifanLiu-AI/Test2504/releases)

**用传统视觉算法做一次可复现的表情分类实验。** 在 7,178 张 FER2013 测试图上，镜像核 v2 判对 4,505 张，EfficientNet-B0 对照判对 4,131 张。两者的训练数据不同。这里衡量的是预测与表情标签的一致性，不能从照片确定人的真实情绪。

[English research guide](lab/README.md) · [中文实验记录](lab/docs/实验记录.md) · [逐类结果](lab/results.json) · [历史应用 v3.1.0](https://github.com/YifanLiu-AI/Test2504/releases/tag/v3.1.0)

## 从零开始

安装 [uv](https://docs.astral.sh/uv/) 后，在仓库根目录执行。第一次会准备 Python 3.12、NumPy 和 Pillow。无需 GPU、API 密钥、摄像头或人脸图片。

```bash
cd lab
uv sync --locked
uv run --locked python demo.py
uv run --locked python report.py --check
uv run --locked python -m unittest discover -v
```

报告检查会核对八组混淆矩阵、配对计数和离线页面。仅凭仓库里的 JSON 即可用 `uv run --locked python report.py --from-results` 重新生成 HTML。

看到 `PASS · 42 train / 14 test · mirror invariant · synthetic textures only` 即可确认训练、求解和翻转一致性检查正常。演示使用合成纹理，不能替代下方的真实数据实验。

## 看结果，或自己重跑

| 方法 | 准确率 | 宏平均 F1 | M4 单张中位耗时 |
|---|---:|---:|---:|
| 一代镜像核 | 55.27% | 51.06% | 1.33 ms |
| EfficientNet-B0 | 57.55% | 52.92% | 12.44 ms |
| **二代镜像核** | **62.76%** | **61.18%** | **8.55 ms** |

把 [交互报告](lab/EmotiSense.html) 保存到本地后用浏览器打开，可切换 8 种方法、查看混淆矩阵和每类命中数。新版在惊讶和恐惧类合计多判对 283 张，在愤怒和厌恶类合计少判对 46 张。测试图像去重后仍领先 5.26 个百分点。结果仅适用于本次对照，尚未做独立人群验证。

仍在 `lab/` 中时，执行以下命令复现二代镜像核。数据约 195 MB，训练矩阵本身约 2.7 GiB，需额外预留特征及求解空间。输入来自固定版本的公开数据，下载后校验摘要。

```bash
uv run --locked python fetch.py
uv run --locked python train_v2.py
uv run --locked python replay.py
```

训练生成 `models/v2.npz` 和 `.tmp/v2.json`。[独立复核](lab/replay.py) 会从测试分片重新预测，跳过缓存的预测结果。看到 `MATCH` 和 `0 changed cells` 表示七类混淆矩阵的 49 格与公开记录完全相同。完整八组实验、多平台说明及逐图配对比较见 [复现指南](lab/README.md)。模型保存了训练样本特征，默认排除在 Git 和发行包之外。

## 旧应用与实验环境分开

| 路径 | 用途 | Python |
|---|---|---|
| [lab/](lab/) | 静态裁剪图分类、合成演示、离线评测 | 3.12 |
| [src/emotisense/](src/emotisense/) | 实时检测、SQLite 日志和会话报告 | 3.10–3.11 |
| [scripts/](scripts/) | 旧版数据准备、训练与发行打包 | 打包使用 3.11 |

从仓库根目录运行应用测试，不需要安装训练框架。

```bash
uv run --no-project --python 3.11 --with pytest==8.4.2 --with pyyaml==6.0.3 --with python-dotenv==1.2.1 python -m pytest -q tests
```

若需旧版应用，先阅读 [配置](config.yaml)，再从仓库根目录运行 `uv run --python 3.11 python main.py doctor`。该环境含较大的机器学习依赖。显式的 `--check-camera` 会访问摄像头；无参数运行应用会启动实时检测。最新源码的 `report --mode offline` 跳过外部分析器，历史发行版行为可能不同。实时模式启用外部分析且配置有效时可能向服务商发送日志，处理个人数据前请核对授权与配置。

## 贡献

算法改动请附开发集指标、推理耗时、逐类退步和复现命令。应用问题请提供 Python 版本、运行命令和最小脱敏输入。不要附上个人照片、原始日志、数据库、密钥或模型权重。源代码沿用 [MIT](LICENSE)，数据和第三方权重由各自的授权条款约束。
