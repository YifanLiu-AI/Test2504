# 从实时记录到情绪报告

[桌面程序](application.md) · [网页日志](../README.md) · [虚构的一周](../examples/week.json)

## 什么会被记下来

桌面程序每次判断写入 `data/emotions.db` 的 `emotion_records` 表。`timestamp` 为 Unix 秒数，`emotion` 保存模型给出的标签，`probability` 是百分制分数。只有启用 `data.enable_logging` 且分数严格高于 `emotion.high_confidence_threshold`，才会追加到 `data/emotion.log`。默认阈值是 95。`emotion.max_data_records` 只限制内存中的记录，不会清除 SQLite 历史。

按 Q 或 Esc 退出后，到 `outputs/reports/` 查看 `realtime-report-时间戳.json` 和同名 Markdown。要重新汇总历史，在仓库根目录运行以下命令，无需模型或摄像头。

```bash
uv run --locked --no-default-groups python main.py report --mode offline
```

- `memory_stats` 统计当前进程保留的记录。新启动的离线进程中这部分通常为空。
- `db_stats` 汇总数据库全部记录，包括总条数、按标签计数和平均置信度。
- `log_lines` 统计文字文件行数。文件可能还包含分析段落，行数和数据库记录总数可以不同。
- `analysis_text` 保存可选趋势分析。离线模式跳过外部服务。

**外部分析**　默认关闭。只有在主动开启 `api.enabled` 并配置 `DEEPSEEK_API_KEY` 后，实时会话结束或 `report --mode realtime` 才可能将文字日志最近一段发往配置的服务。`product.report_sample_size` 默认取最近 500 行。请先检查这些文字是否适合发送。密钥保存在本机环境，网页日志不需要密钥。

## 从 emotion_log.txt 带回记录

点击「导入」，选择第一版的 `emotion_log.txt` 或桌面程序的 `data/emotion.log`。先看新增数量与样本，再点「确认导入」。会直接跳到最新导入的那一天。

```text
2025-03-02 09:18:09 检测到高强度情绪：happy (98%)
2025-03-02 16:51:22 检测到高强度情绪：surprise (97%)
```

试试[旧版示例文件](../examples/emotion_log.txt)。它有两条不同的记录、一条重复记录和一行分析文字。第一次导入新增两条，再导入同一个文件新增零条。日志里能读到「开心」和「惊讶」，原标签与分数也在。分析文字和无法解析的行会单独计数。

## 从 SQLite 带回记录

1. 退出桌面程序，在仓库根目录运行下面的命令。输出文件名请选一个新的。
2. 点网页里的「导入」，选刚生成的 JSON。确认日期和条数后，再合并。
3. 抽查几天的记录，保留原始数据库和备份。

```bash
python -m journal.convert data/emotions.db backup-v3.json
```

转换器只读 `emotion_records` 表的 `id`、`timestamp`、`emotion` 和 `probability`。默认使用当前电脑的时区。如果当时在别的时区，转换时可以加 `--zone Asia/Shanghai` 或 `--zone UTC`。使用区域名需要系统时区数据库。不同的旧版文件可能收录同一次检测，优先选择较完整的来源。文本和数据库按各自的标识去重，二者混合导入可能出现重叠。

## 先看清楚，再备份

整本备份是 UTF-8 JSON。文件头是 `emotisense.journal/1`。每个条目有稳定的 `id`、记录时的本地时间 `at`、来源 `source`、原始标签 `label` 和备注 `note`。旧版分数放在 `score`，自己更正的心情放在 `feeling`。跨时区恢复会保留当时看到的钟表时间。

```json
{
  "format": "emotisense.journal/1",
  "entries": [
    {
      "id": "example-change",
      "at": "2025-03-08T11:08:00",
      "source": "camera",
      "label": "生气",
      "note": "这道题到底是哪里算错了？",
      "score": null,
      "feeling": "困惑"
    }
  ]
}
```

合并只补缺失的 ID。如果本机已经有一条记录，它和你后来写的备注都会保留。要完整重建备份，导入到空白日志。每次可导入 64 MiB。删除记录只影响当前日志，过去保存在其他地方的备份仍包含原文。

「导出当天的文字日志」保存选定日期的全部记录，按时间从早到晚排列。用 Markdown 阅读器或普通文本编辑器即可打开。要恢复整本日志，请选择 JSON 备份。
