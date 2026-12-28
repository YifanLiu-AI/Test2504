# 安装 EmotiSense

## 桌面实时识别与报告

在仓库根目录使用 uv 和 Python 3.11。`uv sync --locked` 安装默认桌面程序，`uv run --locked python main.py doctor` 检查配置。准备使用摄像头后再运行 `uv run --locked python main.py`。使用其他模型、只生成报告或从已有环境继续，请看[桌面指南](application.md)。

## 只想记日志

下载 [EmotiSense.html](https://github.com/YifanLiu-AI/Test2504/raw/refs/heads/main/EmotiSense.html)，保存在一个长期使用的文件夹。用桌面浏览器打开。页面自带七类识别参数，断网也能写、查和导出。

首次使用先写一条，刷新页面，确认它还在。如果看到了「临时记录」，先备份。无痕窗口、隐私设置和本地文件的存储方式都可能影响持久保存。

## 想固定一个本机地址

安装 [uv](https://docs.astral.sh/uv/) 后，在源码根目录运行以下命令。启动器只用 Python 标准库。第一次缺少指定版本的 Python 时，uv 可能需要联网。

```bash
uv sync --locked --no-default-groups
uv run --locked --no-default-groups python -m journal --check
uv run --locked --no-default-groups python -m journal
```

访问 `http://127.0.0.1:8765/`。加 `--no-browser` 只打印地址。端口占用时，可以打开之前启动的实例，或使用 `--port 8766`。不同地址、不同浏览器或不同用户配置有各自的存储空间。通过[整本备份](log_analysis.md)迁移。

## 为什么没有出现自动记录？

- **没有授权提示**。先确认点了「开始自动记录」。如果从本地文件打开时浏览器不允许使用摄像头，请改用上面的本机地址。
- **摄像头占用或被拒绝**。关闭其他正在使用相机的应用，再检查系统与网站的摄像头权限。应用不需要麦克风。
- **能看到预览却没有新记录**。保持页面可见，调整到一人正对镜头，尽量用正面光。表情稳定变化才会记一条，同一种表情不会连续重复。
- **换标签页后停止**。离开页面会关闭相机。想一边工作一边记录，可以把日志放在单独的可见窗口里。浏览器或系统也可能暂停后台窗口。
- **某条记录不合适**。点开它，选新心情、写自己的词、加备注或删除。

## 已经有 Docker

```bash
docker compose up --build --wait
```

命令会等到页面可以访问后再返回。打开 `http://127.0.0.1:8765/`。容器只提供页面，端口映射到 `127.0.0.1:8765`。摄像头与日志仍在浏览器端。结束时运行 `docker compose down`。

桌面程序另用 [Dockerfile.desktop](../Dockerfile.desktop)。`make docker-build` 构建桌面镜像，可用 `docker compose run --rm emotisense python main.py report --mode offline` 汇总挂载的 `data/` 并将结果写入 `outputs/`。`make docker-run` 打开实时窗口，需要宿主机显式提供相机与显示服务。常规桌面使用建议直接在主机运行。
