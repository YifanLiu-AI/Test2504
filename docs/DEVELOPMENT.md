# 改一处功能，怎样确认日志还好用？

[产品需求](PRD.md) · [数据约定](log_analysis.md) · [识别测试](recognition.md) · [项目首页](../README.md)

从使用者想做的事开始。比如「改了心情以后，旧备注还找得到吗？」先在 [examples/week.json](../examples/week.json) 里定位一条虚构的记录，再用一个小测试说明期望。保留旧格式的读取能力，最后回到离线页面走一遍相同操作。

## 环境

| 工作 | 环境 | 入口 |
|---|---|---|
| 记日志 | 桌面浏览器 | 仓库根目录的 `EmotiSense.html` |
| 构建与检查 | Python 3.10–3.14、根目录 [uv.lock](../uv.lock)、Node.js 22+ | `uv run --locked --no-default-groups python scripts/test.py` |
| 复现实验 | Python 3.12、[lab/uv.lock](../lab/uv.lock) | 在 `lab/` 内运行 `uv run --locked --no-default-groups python demo.py` |
| 桌面检测与报告 | Python 3.11、根目录锁文件和可选模型 | [运行说明](application.md) |

```bash
uv sync --locked --no-default-groups
uv run --locked --no-default-groups python -m journal --check
uv run --locked --no-default-groups python -m journal.build
uv run --locked --no-default-groups python scripts/test.py
uv run --locked --no-default-groups python -m journal
```

macOS 和 Linux 也可用 `sh scripts/install.sh --check` 做快速自检。Windows 可以直接执行上面的 uv 命令。页面不需要 npm 依赖。

## 核对旧日志与报告

在仓库根目录运行这条命令，检查配置、SQLite 写入和报告导出。无需安装旧版界面或启动摄像头。

```bash
uv run --locked --no-default-groups --extra dev python -B -m pytest -p no:cacheprovider -q tests
```

测试用合成帧验证八类表情、文字阈值、退出报告和网页导入，用模拟后端检查训练参数与检查点。每个用例使用自己的临时目录，跳过本地 `.env`，生成的日志、数据库和报告都留在测试目录内。

## 文件放在哪里？

```text
journal/
├── ui/             页面、样式、时间线与操作
├── core.js         记录格式、日期、查询、导入与导出
├── store.js        IndexedDB 事务与独立的示例日志
├── camera.js       相机开关、设备释放与连续帧判断
├── vision/         本机找脸、七类打分和 Worker
├── tests/          页面、相机、旧数据库和打包回归测试
├── convert.py      只读转换旧版 SQLite
├── build.py        生成根目录的单文件页面
└── __main__.py     只在本机提供日志页面
```

编辑源文件后运行 `python -m journal.build`。提交时同时包含源码和重新生成的 HTML。`python -m journal.build --check` 对照内容，不写文件。

## 发布前走一遍

1. 运行 `python scripts/test.py`，覆盖七类变化、错误恢复、保存冲突、备份往返和压缩包内容。用 `make check` 额外执行格式检查与 v3 迁移测试。
2. 打开单文件，写一条自定义感受，刷新后搜索。导入旧日志样例两次，检查第二次不会新增。更正记录，再导出当天和整本。
3. 需要实际相机时，在本人授权的设备测试不同光线、角度和说话动作。确认离开、拒绝授权和切换标签页都能正常停止。记录误记和漏记的情况即可。
4. 运行 `uv run --locked --no-default-groups python scripts/release_bundle.py`。`dist/` 中会有独立页面、ZIP、tar.gz 和 SHA-256 校验文件。网页包使用明确的文件清单。从 Git 工作树打包时，另附 `HEAD` 的源码归档，提交前的本地改动不在源码包中。

## 改动检测参数时

[OpenCV 4.12.0 原始人脸级联](https://github.com/opencv/opencv/blob/4.12.0/data/haarcascades/haarcascade_frontalface_alt.xml)的校验值固定在 [import_cascades.py](../scripts/import_cascades.py) 中。将该 XML 放进本地目录，运行 `python scripts/import_cascades.py 目录 --check`。表情分类参数的来源见[非神经网络训练与复现](recognition.md)。

不要把真实照片、日志、数据库或账号信息放进样例。可以贡献虚构的记录、改动前后的复现命令和遇到的问题。
