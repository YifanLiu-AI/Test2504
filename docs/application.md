# EmotiSense 实时应用

[回到镜像核实验](../README.md)

## 旧应用与实验环境分开

| 路径 | 用途 | Python |
|---|---|---|
| [lab/](../lab/) | 静态裁剪图分类、合成演示、离线评测 | 3.12 |
| [src/emotisense/](../src/emotisense/) | 实时检测、SQLite 日志和会话报告 | 3.10–3.11 |
| [scripts/](../scripts/) | 旧版数据准备、训练与发行打包 | 打包使用 3.11 |

从仓库根目录运行应用测试，不需要安装训练框架。

```bash
uv run --no-project --python 3.11 --with pytest==8.4.2 --with pyyaml==6.0.3 --with python-dotenv==1.2.1 python -m pytest -q tests
```

若需旧版应用，先阅读 [配置](../config.yaml)，再从仓库根目录运行 `uv run --python 3.11 python main.py doctor`。该环境含较大的机器学习依赖。显式的 `--check-camera` 会访问摄像头；无参数运行应用会启动实时检测。最新源码的 `report --mode offline` 跳过外部分析器，历史发行版行为可能不同。实时模式启用外部分析且配置有效时可能向服务商发送日志，处理个人数据前请核对授权与配置。

## 贡献

算法改动请附开发集指标、推理耗时、逐类退步和复现命令。应用问题请提供 Python 版本、运行命令和最小脱敏输入。不要附上个人照片、原始日志、数据库、密钥或模型权重。源代码沿用 [MIT](../LICENSE)，数据和第三方权重由各自的授权条款约束。
