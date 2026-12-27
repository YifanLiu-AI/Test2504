# 继续使用 v3 检测器

[新版情绪日志](../README.md) · [导入 v3 数据](log_analysis.md) · [旧版环境](../legacy/)

旧版的 OpenCV 窗口、深度学习检测器和会话报告仍在 [src/emotisense/](../src/emotisense/)。它们使用独立的 Python 3.11 环境，首次安装可能需要数 GB 下载。只想看旧日志时，可以直接导入，不需要安装这个环境。

在仓库根目录先查看 [config.yaml](../config.yaml)。下列自检与离线报告不会主动打开相机。

```bash
uv run --project legacy --python 3.11 python main.py doctor
uv run --project legacy --python 3.11 python main.py report --mode offline
```

运行下面这条会打开旧版实时检测窗口，并访问摄像头。选择 `hsemotion` 等可选检测器时需要 `models` 依赖组，部分检测器在第一次使用时会下载权重。

```bash
uv run --project legacy --python 3.11 --extra models python main.py run
```

数据路径默认是 `data/emotions.db` 和 `data/emotion.log`。会话报告输出到 `outputs/reports/`。旧版外部分析默认关闭。同时开启 `api.enabled` 并配置服务后，旧版实时模式可能把日志发送给外部服务。新版单文件页面无需密钥。

维护旧版逻辑时可以单独运行轻量测试。

```bash
uv run --no-project --python 3.11 --with pytest==8.4.2 --with pyyaml==6.0.3 --with python-dotenv==1.2.1 python -m pytest -q tests
```
