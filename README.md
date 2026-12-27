# EmotiSense · 我的情绪日志

**在电脑前忙了一天，哪些瞬间让你笑了，哪一刻又皱起了眉头？** EmotiSense 把表情变化记在本机的时间线上。你可以在旁边补一句当时发生的事，过几天再翻回来看看。

[![Journal checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/ci.yml) [![Lab checks](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml/badge.svg)](https://github.com/YifanLiu-AI/Test2504/actions/workflows/lab.yml) [![Offline HTML](docs/badges/offline.svg)](EmotiSense.html) [![MIT](https://img.shields.io/badge/license-MIT-087f73)](LICENSE)

**[下载 EmotiSense.html](https://github.com/YifanLiu-AI/Test2504/raw/refs/heads/main/EmotiSense.html)** · [带回以前的日志](docs/log_analysis.md) · [从源码启动](#从源码启动) · [English](docs/English.md)

[![3 月 8 日的示例日志。早晨平静、收到快递时惊讶，下午解出一道题后写下「如释重负」。](docs/demos/journal.png)](examples/week.json)

## 从今天开始记

1. 下载上面的 HTML 文件，用桌面浏览器打开。如果浏览器显示了源代码，保存网页为 `EmotiSense.html` 后再打开。
2. 点 **看看示例**，试着搜「散步」。点日期，看看出门之前发生了什么。
3. 回到自己的日志，点 **记一笔**。选一种心情，或者写下「又期待又紧张」。只有文字也可以。

想让电脑帮忙记，就点 **开始自动记录**。开启相机后，应用会留意七种表情，分别是**开心、平静、悲伤、生气、惊讶、害怕和厌恶**。表情稳定变化时才记一笔。一直保持同一个表情，时间线里只留一条。

## 电脑记得准吗？

看截图里 11:08 那一条。电脑看到皱眉，记成了「生气」，当时的人却只是在想一道题。点开这条，填上「困惑」，原来的判断还在详情里。感觉如何，你自己最清楚。

相机只在你开启后工作。点击停止、切到其他标签页或关闭页面，都会释放相机。没有检测到脸或出现多张脸时暂停判断。画面在本机处理，日志只保存时间、标签、来源和你写的内容。

## 带走你的日志

| 想做什么 | 点哪里 |
|---|---|
| 回看上周 | 选日历上有圆点的日期，或点「这七天」里的某一天 |
| 找回一句话 | 在「搜索整本日志」里输入关键词，点日期查看上下文 |
| 把某天写进日记 | 点「导出当天的文字日志」，得到一个 Markdown 文件 |
| 换浏览器或电脑 | 点「备份整本」，在另一台电脑点「导入」并确认新增数量 |
| 找回第一版的记录 | 直接导入 `emotion_log.txt`。SQLite 用户可以[转换旧数据库](docs/log_analysis.md#从-sqlite-带回记录) |

**日志保存在当前浏览器中。** 换浏览器、移动 HTML 或清理浏览器数据之前，先备份整本。遇到临时存储提示，务必在关页前备份。备份包含私人文字，请放在自己保管的地方。

## 从源码启动

想每次从同一个本机地址打开，安装 [uv](https://docs.astral.sh/uv/) 后运行下面三行。

```bash
git clone https://github.com/YifanLiu-AI/Test2504.git
cd Test2504
uv run --locked python -m journal
```

浏览器会打开 `http://127.0.0.1:8765/`。用完按 `Ctrl+C`。双击文件和本机地址各有自己的存储空间，可以用备份在两者间迁移。[安装与排查](docs/installation.md) · [Docker 启动](docs/installation.md#已经有-docker)

## 这个仓库里有什么？

| 入口 | 在这里能做什么 |
|---|---|
| [EmotiSense.html](EmotiSense.html) | 一份文件，离线记日志 |
| [journal/](journal/) | 编辑日历、搜索、备份和相机记录逻辑 |
| [examples/](examples/) | 用虚构的一周和旧版日志练习导入 |
| [docs/](docs/) | 读[产品需求](docs/PRD.md)、[开发指南](docs/DEVELOPMENT.md)和[数据格式](docs/log_analysis.md) |
| [scripts/](scripts/) | 自检、运行测试、构建可分发的压缩包 |
| [lab/](lab/) | 复现七类表情识别实验、逐类结果和误判分析 |
| [legacy/](legacy/) | 使用 v3 的 Python 应用、报告和训练工具 |

网页用轻量镜像核识别表情，无需神经网络。在同一批 7,178 张已裁好的人脸图上，网页判对 4,329 张（60.31%），完整实验版判对 4,505 张（62.76%），对照的 EfficientNet-B0 判对 4,131 张（57.55%）。真实取景还要先找到脸。最容易认错哪些表情，可以看[逐类结果和取景测试](docs/recognition.md)。

想在自己电脑上核对网页版的成绩？[一次运行两种方法](docs/recognition.md#在同一批图片上比一比)，不用从头训练。

## 参与开发

在仓库根目录运行 `uv run --locked python scripts/test.py`，另需 Node.js 22 或更新版本。测试使用虚构日志和模拟设备。要改旧版数据导入或报告，先跑一次[旧日志检查](docs/DEVELOPMENT.md#核对旧日志与报告)。每个用例都在独立的临时目录读写。

提交问题时，最好附上可复现的操作和一小段虚构数据。

代码采用 [MIT](LICENSE)。人脸检测参数来自 OpenCV，原始声明保留在[参数文件](journal/vision/models.js)和离线页面中。
