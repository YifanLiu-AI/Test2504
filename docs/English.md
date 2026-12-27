# EmotiSense · a local mood journal

[Download the offline page](https://github.com/YifanLiu-AI/Test2504/raw/refs/heads/main/EmotiSense.html) · [中文](../README.md) · [Research and reproduction](../lab/README.md)

Open the HTML file in a desktop browser. Your day appears as a timeline. You can type a feeling in your own words, add context to a moment, or let the camera record a change in expression.

![Example day with three automatic entries and a handwritten note](demos/journal.png)

The interface is in Chinese. Pick **看看示例** to explore a fictional week. **退出示例** brings you back to your own notebook.

| I want to… | Choose |
|---|---|
| Add a note or name a feeling | 记一笔 → 保存 |
| Turn the camera on or off | 开始自动记录 / 停止自动记录 |
| Correct a guess | Open the entry, pick or type a feeling, then choose 保存 |
| Find an old entry | 搜索整本日志 |
| Export a day as Markdown | 导出当天的文字日志 |
| Move to another computer | 备份整本 on the first device, 导入 on the second |

Camera access is optional. The seven visible expressions are happiness, neutrality, sadness, anger, surprise, fear and disgust. The page waits for a stable change before creating a record. It pauses judgment when no face or several faces are present. A hidden tab stops the camera. The page saves no pictures, audio or video.

Your notes live in this browser. **Back up before moving the file, switching browsers or clearing browser data.** Keep the JSON private. If temporary storage is indicated, export before closing the page.

To use a stable address, run `uv run --locked python -m journal` from the repository root. The launcher opens `http://127.0.0.1:8765/`. Import a backup to move between the file and local address.

The [browser classifier](../lab/browser_model.py) matched 4,329 of 7,178 cropped FER2013 labels. The [larger research classifier](../lab/README.md) matched 4,505. The [raw browser results](../lab/browser-results.json) also include a separate test with simulated framing. These scores measure agreement with image labels. You can always replace a guessed label with your own description.
