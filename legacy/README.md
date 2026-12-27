# EmotiSense v3

这里保留旧版 Python 运行环境。想打开新版日志，请回到[项目首页](../README.md)。要找回以前的文字或 SQLite 记录，直接使用[导入工具](../docs/log_analysis.md)。

在项目根目录运行以下命令。第一次会解析并安装旧版图像与机器学习依赖，下载量可能很大。

```bash
uv run --project legacy --python 3.11 python main.py doctor
uv run --project legacy --python 3.11 python main.py report --mode offline
```

[旧版实时检测](../docs/application.md) · [可选训练](../docs/training.md) · [源码](../src/emotisense/)
