# EmotiSense

**给电脑看一张笑脸，它能认出来吗？** EmotiSense 看的是照片里的边缘和纹理。把照片左右翻转再看一次，两次的线索合在一起，就能从七种表情里挑出最像的三种。整个过程在本机 CPU 上完成。

[看交互报告](lab/EmotiSense.html) · [试一张照片](#试一张自己的照片) · [算法与数据](lab/docs/实验记录.md) · [English](lab/README.md)

[![Lab checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml) [![Application CI](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml) [![License MIT](https://img.shields.io/badge/license-MIT-087f73)](LICENSE) [![Release](https://img.shields.io/github/v/release/YifanLiu-AI/Test2504)](https://github.com/YifanLiu-AI/Test2504/releases)

[![在七类表情中，高兴的识别率最高，为 86.0%，其次是惊讶，为 75.7%。恐惧最低，为 43.5%。](lab/docs/expressions.svg)](lab/EmotiSense.html)

最有意思的是那些猜错的照片。1,247 张标成「悲伤」的照片里，有 200 张被认成了「中性」。换个方向看，1,233 张「中性」照片里又有 184 张被认成了「悲伤」。

想看看其他算法会不会犯同样的错？打开[报告文件](lab/EmotiSense.html)，点右上角的 **Download raw file**，用浏览器打开下载的 HTML。点任意一个算法名，就能看到它把哪种表情认成了哪一种。

## 不用神经网络，能做到什么程度？

在 FER2013 的同一组 7,178 张测试图上，镜像核第二版比这次用来对照的 EfficientNet-B0 **多认对 374 张**。

| 方法 | 认对的照片 | 准确率 | 单张耗时¹ |
|---|---:|---:|---:|
| 镜像核 v1 | 3,967 | 55.27% | 1.33 ms |
| EfficientNet-B0 | 4,131 | 57.55% | 12.44 ms |
| **镜像核 v2** | **4,505** | **62.76%** | **8.55 ms** |

¹ Apple M4 上逐张预测的中位数。两种方法的训练数据不同，开发时也看过早期测试结果。这里比的是照片与数据集标签的吻合程度。一个人的真实感受，单凭照片判断不了。[完整比较](lab/README.md#what-changed)

## 先跑个小例子

装好 [uv](https://docs.astral.sh/uv/) 后，把下面三行粘到终端。例子会生成七种纹理，拿 42 张训练，再拿 14 张测试。把图翻过来，预测也应该一样。

```bash
git clone https://github.com/YifanLiu-AI/Test2504.git
cd Test2504/lab
uv run --locked python demo.py
```

```text
PASS · 42 train / 14 test · mirror invariant · synthetic textures only
```

## 试一张自己的照片

在刚才的 `lab/` 目录训练一次即可。第一次要下载约 195 MB 数据，训练矩阵约占 2.7 GiB 内存，计算时还需要额外空间。

```bash
uv run --locked python fetch.py
uv run --locked python train_v2.py
uv run --locked python replay.py
```

看到 `MATCH` 就说明七类表情的 49 个计数都与上图所用的[原始结果](lab/results.json)一致。之后把一张正脸照片裁成正方形，保存为 `face.jpg`，再运行下面这行。照片只在本地处理。

```bash
uv run --locked python predict.py --method v2 face.jpg
```

你会得到三个标签和各自的分数。分数越高越相似，不能直接当成百分比。

## 继续探索

- **想知道多认对的 374 张从哪儿来？** [实验记录](lab/docs/实验记录.md)解释了两种纹理尺度和镜像核的作用。
- **想重跑所有八种方法？** [英文复现指南](lab/README.md#rebuild-all-eight-rows)包含模型来源、测试命令和计时方法。
- **想用早期的实时应用？** [v3.1.0 下载](https://github.com/YifanLiu-AI/Test2504/releases/tag/v3.1.0)和[应用开发说明](docs/application.md)单独保留。

[MIT](LICENSE) · 灵感来自 [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/)
