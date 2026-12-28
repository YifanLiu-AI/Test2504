# 准备训练数据

训练表情分类器需要带类别的人脸图片。训练检测器需要原图和人脸框。两者的目录和标注方式不同，准备好后按[训练指南](training.md)选择对应脚本。

## 获取素材

在仓库根目录使用 `python scripts/download_datasets.py --help` 查看参数。下载前核对数据集地址、访问许可、体积和可用空间。下载器的预设为 `fer2013`、`raf_db` 和 `affectnet_subset`，仓库名见[下载脚本](../scripts/download_datasets.py)。外部数据集是否公开、是否需要授权由提供方决定。

下列命令选择 FER2013 预设，保存到 `data/raw/fer2013/`。下载完成后还要按实际格式整理训练集与验证集。

```bash
uv run --locked --python 3.11 --no-default-groups --extra train python scripts/download_datasets.py \
  --preset fer2013 --local-dir data/raw
```

也可改用 Hugging Face CLI 下载同一数据集。

```bash
uv run --locked --python 3.11 --no-default-groups --extra train hf download mrm8488/fer2013 \
  --repo-type dataset --local-dir data/raw/fer2013
```

有自己的仓库时，下载脚本可通过 `--repo-id 组织名/数据集名` 指定来源。`--local-dir` 指定父目录，下载器会追加仓库名。`--repo-type` 接受 `dataset` 和 `model`。

## 分类图片

```text
data/processed/emotion_cls/
├── train/
│   ├── angry/
│   ├── disgust/
│   ├── fear/
│   ├── happy/
│   ├── neutral/
│   ├── sad/
│   └── surprise/
└── val/                  同名的七个类别目录
```

每个目录放入对应图片。`ImageFolder` 按文件夹名排序确定类别编号。保留同样的类别名称与排序。若原数据提供官方划分，请保留测试集用于独立评测，避免把同一张图片放进训练和验证两边。

## 人脸框

```text
data/processed/face_det/
├── images/
│   ├── train/
│   └── val/
└── labels/
    ├── train/
    └── val/
```

为每张图片准备同名的 YOLO 标注文件。每行包含类别编号、中心点横纵坐标、宽度和高度，坐标与尺寸按图片宽高归一化。[默认配置](../configs/datasets/face_detection.yaml)只有一个类别 `0`，表示人脸。仅有表情标签的裁剪图无法提供原始画面中的人脸框。

训练图片、私人日志和模型权重留在本机。若要复现已发表在仓库中的镜像核和 B0 数字，使用 [lab 固定的数据清单](../lab/assets.json)和[实验步骤](../lab/README.md)。
