# 训练人脸检测器和表情分类器

[准备两种数据](datasets.md) · [GPU 建议](gpu_requirements.md) · [桌面运行](application.md) · [镜像核实验](../lab/README.md)

训练从项目根目录启动。先用下面两条命令查看可选参数，不需要安装深度学习框架。

```bash
python scripts/train_yolo_face.py --help
python scripts/finetune_emotion.py --help
```

真正训练时用 Python 3.11 和 `train` 依赖组。PyTorch、数据和初始权重可能需要数 GB 空间。原来的 `uv sync --extra train --extra models --extra dev` 可一次准备训练、识别和开发环境。下面的单项命令只安装训练所需环境。

## 人脸在哪里

为图片准备 YOLO 人脸框，核对[数据集配置](../configs/datasets/face_detection.yaml)的 `path`。不同的 Ultralytics 工作目录会影响相对路径解析，必要时将其改为数据根目录的绝对路径。

```bash
uv run --locked --python 3.11 --no-default-groups --extra train python scripts/train_yolo_face.py \
  --model yolov8n.pt --data configs/datasets/face_detection.yaml \
  --epochs 100 --imgsz 640 --batch 16 --device 0
```

[训练脚本](../scripts/train_yolo_face.py)把 `--model` 传给 Ultralytics。使用 YOLO11、YOLO26 或专门的人脸检测权重时，传入本机可用的兼容文件。`--device 0` 选择第一张 GPU，也可设为 `cpu`。结果位于 `outputs/train/face_detector/`，实验名默认 `yolo_face`，具体目录以训练器输出为准。

## 这张脸是什么表情

训练集和验证集都按同一组表情名称分文件夹。若有七个文件夹，设 `--num-classes 7`。脚本会在开始训练前核对两边的类别与编号。

```bash
uv run --locked --python 3.11 --no-default-groups --extra train python scripts/finetune_emotion.py \
  --data-root data/processed/emotion_cls --model resnet18 \
  --num-classes 7 --epochs 20 --batch-size 32 --num-workers 4 --device cuda
```

[微调脚本](../scripts/finetune_emotion.py)加载 timm 预训练骨干，将输入缩放至 224 × 224，训练时随机水平翻转。每轮打印训练损失、验证损失和验证准确率。`outputs/train/emotion_finetune/best.pt` 保存验证准确率最高的权重，`last.pt` 保存最后一轮权重。复用时保留骨干名称、类别文件夹顺序和预处理方式。[参数参考](../configs/finetune_emotion.yaml)列出了一个实验组合，脚本以命令行参数为准。

两项训练独立进行。桌面默认仍使用 OpenCV 人脸检测和配置中的表情模型。新权重需要匹配各自的模型和预处理代码才可用于推理。网页镜像核使用[单独的训练与打包流程](recognition.md)。
