# 桌面实时识别

实时程序使用 OpenCV 4 的 Haar 级联分类器检测人脸与眼睛。项目锁文件固定了兼容版本，更新环境时请保留 `opencv-python<5` 约束。

把电脑放在平常工作的地方，打开摄像头，按 **Q 或 Esc** 结束。程序会把当天的表情判断保存在本地，你可以用报告看整体分布，或把记录导入[网页日志](../README.md)后逐条补充。

## 启动和退出

使用 Python 3.11 和 uv，在项目根目录检查配置与记录目录。检查路径时会创建缺失的数据库和日志目录。

```bash
uv sync --locked
uv run --locked python main.py doctor
```

加 `--check-camera` 才会短暂打开并释放摄像头。以下命令启动实时窗口。省略 `run` 的原始写法 `uv run python main.py` 也可以。

```bash
uv run --locked python main.py run
```

默认摄像头编号为 0，目标画面 640 × 360，每两帧处理一次，至少间隔三秒进行一次表情判断。程序选用检测到的第一张脸，适合一个人在镜头前记录。首次加载模型可能需要下载权重。退出时释放设备、关闭窗口并生成 [JSON 与 Markdown 报告](log_analysis.md)。

## 选模型

在 [config.yaml](../config.yaml) 的 `emotion` 下配置。使用独立配置文件时，把 `--config my-config.yaml` 放在子命令前，如 `python main.py --config my-config.yaml doctor`。相对数据路径从当前工作目录解析。

| `detector_type` | 说明 |
| --- | --- |
| `hsemotion` | 默认使用 `enet_b0_8_best_afew`。八类中包括轻蔑。七分类可选择 `enet_b2_7` |
| `deepface` | 由 DeepFace 预测，保留原有的 `anger_threshold` 过滤 |
| `fer` | 使用 FER，可用 `fer_use_mtcnn` 选择检测方式 |
| `ensemble` | 按 `ensemble_models` 组合 HSEmotion 和 FER，平均每类分数 |

默认安装的是 CPU 版 HSEmotion ONNX。`hsemotion_runtime: auto` 优先选择 ONNX，在只有原 PyTorch 包的环境中继续使用该包。也可明确选择 `onnx` 或 `torch`。沿用已有模型时保留原来的运行环境、模型名与权重，避免将不同后端的分数混在同一次对照中。

需要原 PyTorch 版 HSEmotion、DeepFace、FER 或组合识别时，先确认磁盘空间。`models` 包含 PyTorch 和 TensorFlow，下载量可能超过 1 GB。选择好配置后，用以下命令启动相机。

```bash
uv run --locked --python 3.11 --extra models python main.py --config config.yaml run
```

## 从网页和命令行使用

| 命令 | 行为 |
| --- | --- |
| `python main.py`、`python main.py run` | 启动桌面相机 |
| `python main.py doctor` | 查看配置、数据库、日志目录和可选分析服务状态 |
| `python main.py report --mode offline` | 仅在本机汇总已有记录 |
| `python main.py report --mode realtime` | 读取现有记录，配置了外部分析时可调用服务，不开启相机 |
| `python -m journal`、`python main.py journal` | 启动本机网页日志，网页内另行开启相机 |
| `python main.py --check` | 检查单文件与源码一致后退出 |

`python main.py legacy run` 和原 [`legacy` 环境](../legacy/README.md)继续可用。网页的 `--port`、`--no-browser` 选项可直接传给 `python main.py`。

## 常见问题

- **有记录但文字日志为空**　SQLite 保存每次判断。文本仅追加高于 `high_confidence_threshold` 的事件。请先查看离线报告的数据库计数。
- **看到缺少 API 密钥的提示**　本地记录与离线报告无需密钥。外部趋势分析由 `api.enabled` 控制。
- **没有画面**　检查系统相机授权、`video.camera_index` 与其他程序占用情况。需要验证设备时，单独执行 `uv run --locked python main.py doctor --check-camera`。
- **模型文件无法加载**　核对模型名、运行后端和已下载文件的格式。已有 PyTorch 模型与 ONNX 模型各自使用对应解释器及文件。
