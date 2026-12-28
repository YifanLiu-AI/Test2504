# 已有的 Python 3.11 环境

如果你之前用 `uv run --project legacy` 运行 EmotiSense，可以继续在仓库根目录调用同一套命令。这里的依赖包含旧版 TensorFlow 和 DeepFace，安装量可能超过 1 GB。已有可用环境时请保留对应的模型文件与运行版本。

```bash
uv run --project legacy --python 3.11 python main.py doctor
uv run --project legacy --python 3.11 python main.py report --mode offline
```

打开桌面实时识别会使用摄像头。HSEmotion、FER 和组合模式使用 `--extra models`。

```bash
uv run --project legacy --python 3.11 --extra models python main.py run
```

新环境可以直接使用[根目录锁文件](../uv.lock)和[桌面指南](../docs/application.md)。两种环境共用 `src/emotisense/` 以及原有配置、SQLite 表和文本格式。切换环境前先退出正在采集的实例。

[日志与报告](../docs/log_analysis.md) · [训练](../docs/training.md) · [网页日志](../README.md)
