# EmotiSense · 我的情绪日志

回想今天，上午那次皱眉，是生气，还是在解一道难题？EmotiSense 帮你记下电脑前的表情变化，也让你写下当时真正的感受。过几天再按日期翻回来，你能看到当时发生了什么。

[![EmotiSense checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml)
[![Reproduction checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml)
[![Offline HTML](docs/badges/offline.svg)](EmotiSense.html)
[![MIT](https://img.shields.io/badge/license-MIT-087f73)](LICENSE)

**[下载单文件日志](https://github.com/YifanLiu-AI/Test2504/raw/refs/heads/main/EmotiSense.html)** · [桌面实时识别](docs/application.md) · [日志与分析](docs/log_analysis.md) · [训练自己的模型](docs/training.md) · [镜像核实验](docs/recognition.md) · [English](docs/English.md)

[![示例日志。上午写下了困惑，下午解出题后补了一句如释重负。](docs/demos/journal.png)](examples/week.json)

## 选一种开始方式

| 我想做什么 | 从这里开始 |
| --- | --- |
| 现在就记一笔，或翻看以前的日子 | 用桌面浏览器打开 [EmotiSense.html](EmotiSense.html)，点「看看示例」或「记一笔」 |
| 在电脑前持续记录，分析一段时间里的变化 | 用 [Python 桌面程序](src/emotisense/app.py)打开摄像头，在 SQLite 留下每次判断，退出后查看报告 |
| 把电脑里的历史记录带进日记 | [导入文字日志或转换 SQLite](docs/log_analysis.md)，再给记录补上自己的感受 |
| 准备训练数据、检测人脸、微调分类器 | [数据集](docs/datasets.md) → [YOLO 和 PyTorch 训练](docs/training.md) → [评估识别效果](docs/recognition.md) |

## 让电脑帮你记

安装 [uv](https://docs.astral.sh/uv/) 后，在终端运行下面的命令。项目默认用 Python 3.11。`doctor` 检查配置和存储路径，默认跳过摄像头。

```bash
git clone https://github.com/YifanLiu-AI/Test2504.git
cd Test2504
uv sync --locked
uv run --locked python main.py doctor
```

准备好使用摄像头时，启动实时识别。第一次使用模型可能需要联网下载权重。按 **Q 或 Esc** 结束并生成报告。

```bash
uv run --locked python main.py
```

桌面程序通过 OpenCV 找到人脸，默认每 3 秒判断一次。HSEmotion 默认模型区分生气、轻蔑、厌恶、害怕、开心、平静、悲伤和惊讶。也可选择七分类模型、DeepFace、FER 或组合识别。详见[模型和相机设置](docs/application.md)。

| 文件 | 能看到什么 |
| --- | --- |
| `data/emotions.db` | 采样时间、表情标签和分数，包含没有达到文字日志阈值的记录 |
| `data/emotion.log` | 分数高于配置阈值的事件，默认严格高于 95% |
| `outputs/reports/` | 会话和历史统计，JSON 便于处理，Markdown 可以直接阅读 |

已有记录时，可以在不开摄像头的情况下重新生成报告，再把 SQLite 记录导成一份网页可读的备份。第二条命令请使用还不存在的文件名。

```bash
uv run --locked python main.py report --mode offline
uv run --locked python -m journal.convert data/emotions.db backup.json
```

在单文件日志中点「导入」，确认条数后合并。网页和桌面程序分别保存记录，导入后的修改只留在网页里。桌面程序的外部趋势分析默认关闭，开启方式和会发送的内容见[日志说明](docs/log_analysis.md)。

## 也可以自己写

打开下载的 `EmotiSense.html`，或在仓库里运行 `python -m journal`，通过 [127.0.0.1:8765](http://127.0.0.1:8765/) 使用日志。网页启动器只用 Python 标准库。

- 点「记一笔」，选一种心情，或写下「又期待又紧张」。只写一句话也行。
- 点「开始自动记录」，网页会留意**开心、平静、悲伤、生气、惊讶、害怕和厌恶**七类表情。一次稳定变化记一条。无人或画面里出现多张脸时暂停判断。
- 点开记录，把「生气」改成「困惑」，补上「这道题还没想明白」。原来的判断仍在详情里。
- 在日历里选一天，或搜索「散步」跳回那天。可以把当天导出成 Markdown，也可以备份整本日志。

网页在本机处理图像，不保存照片、录音或视频。停止自动记录、切换标签页或关闭页面会释放相机。**换浏览器、移动文件或清理浏览数据前，先点「备份整本」。** 双击文件和本机地址各自有独立的存储空间。

## 训练与复现

[人脸检测](scripts/train_yolo_face.py)使用带人脸框的图片和 Ultralytics YOLO，[表情分类](scripts/finetune_emotion.py)使用按类别分目录的图片和 timm / PyTorch。两项训练各有独立的输入与检查点。先查看[准备数据](docs/datasets.md)、[训练参数](docs/training.md)和 [GPU 建议](docs/gpu_requirements.md)。

网页端另有一套无需神经网络的镜像核。在 **FER2013** 的同一批 7,178 张裁剪人脸上，实验版比对照模型多判对 374 张，网页轻量版多判对 198 张。

| 方法 | 判对张数 | 准确率 |
| --- | ---: | ---: |
| [网页镜像核](lab/browser-results.json) | 4,329 | 60.31% |
| [完整实验版镜像核](lab/results.json) | 4,505 | 62.76% |
| [EfficientNet-B0 对照](lab/journal-vs-b0.json) | 4,131 | 57.55% |

对照使用 `enet_b0_8_va_mtl`，桌面默认模型为 `enet_b0_8_best_afew`。加入模拟取景和找脸后，网页在 7,178 张里找到 5,609 张单人脸，3,351 张标签吻合。真实光线、角度和连续记录效果需另测。[查看逐类误差与实验条件](docs/recognition.md) · [导出逐图判断](docs/recognition.md#找出两种方法判断不同的图片) · [复现实验](lab/README.md)

## 项目目录与测试

```text
main.py · src/emotisense/    实时识别、相机、SQLite、文字日志与报告
config.yaml · configs/       桌面设置、检测数据和微调参数
journal/ · EmotiSense.html   日历、自动记录、搜索、备份与离线页面
scripts/                     数据下载、两类训练、测试与打包
lab/                         镜像核训练、B0 对照与实验记录
examples/ · tests/           虚构日志、模拟设备和回归测试
```

```bash
uv run --locked --no-default-groups --extra dev python -m pytest -q tests
python scripts/test.py
```

第一条用模拟画面检查从识别到报告和日志导入的流程。第二条需要 Node.js 22+，覆盖网页交互、相机释放、备份和打包。两条都无需真实摄像头或训练数据。

[安装与 Docker](docs/installation.md) · [产品需求](docs/PRD.md) · [开发指南](docs/DEVELOPMENT.md) · [兼容环境](legacy/README.md)

代码采用 [MIT](LICENSE)。OpenCV 人脸检测参数的原始声明保留在[参数文件](journal/vision/models.js)和离线页面中。
