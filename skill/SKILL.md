---
name: fanqie-downloader
description: 下载番茄小说(fanqienovel.com)完整书籍。需要SVIP账号Cookie。当用户提到"下载番茄小说"、"fanqie"、"番茄小说下载"、提供fanqienovel.com链接时触发。
---

# 番茄小说下载器

通过 SVIP 账号 Cookie 从 fanqienovel.com 下载完整小说，输出为 TXT 文件。

## 调用方式

```
/fanqie <书籍URL或ID>
```

示例：
```
/fanqie https://fanqienovel.com/page/6835392756689406980
/fanqie 6835392756689406980
```

## Script Directory

**Important**: 下载脚本位于本 skill 的 `scripts/` 子目录。

1. 确定本 SKILL.md 所在目录为 `SKILL_DIR`
2. 脚本路径 = `${SKILL_DIR}/scripts/download.py`

## 执行流程

### 1. 解析用户输入

从用户消息中提取书籍 ID（19位数字）或 URL。用正则 `\d{10,}` 提取 ID。

如果用户没有提供书籍 ID 或 URL，提示用户：
> 请提供番茄小说的书籍 URL 或 ID。例如：`/fanqie https://fanqienovel.com/page/6835392756689406980`

### 2. 检查 Cookie

检查当前工作目录下是否存在 `cookie.txt` 且内容非空：

```bash
test -s cookie.txt && echo "OK" || echo "MISSING"
```

如果 Cookie 文件不存在或为空，提示用户：

> Cookie 文件不存在或为空。请按以下步骤获取：
> 1. 用浏览器打开 fanqienovel.com 并登录 SVIP 账号
> 2. F12 打开开发者工具 → Application → Cookies
> 3. 复制所有 Cookie 值（完整字符串）
> 4. 粘贴到项目目录下的 `cookie.txt` 文件中（单行纯文本）

### 3. 执行下载

运行下载脚本（在后台运行，因为耗时较长）：

```bash
python "${SKILL_DIR}/scripts/download.py" <book_id> --cookie-file cookie.txt --output-dir .
```

**关键参数：**
- `<book_id>`: 书籍ID或完整URL
- `--cookie-file`: Cookie 文件路径，默认当前目录的 `cookie.txt`
- `--output-dir`: TXT 输出目录，默认当前目录

**注意事项：**
- 1000 章的书大约需要 10 分钟，使用 `run_in_background` 执行
- 脚本有断点续传功能，中断后重新运行会从上次位置继续
- 每章间隔 0.3-0.8 秒，避免被封

### 4. 报告结果

脚本最后一行输出 `##RESULT## {...}` 格式的 JSON 摘要，包含：

```json
{
  "success": true,
  "book_name": "书名",
  "author": "作者",
  "total_chapters": 1037,
  "downloaded_chapters": 1037,
  "failed_chapters": 0,
  "output_path": "/path/to/书名.txt",
  "file_size_mb": 3.3
}
```

根据结果向用户报告：
- 成功：书名、作者、章节数、文件大小、保存位置
- 失败：错误信息，并建议检查 Cookie 是否过期

### 5. Cookie 过期处理

如果下载失败且提示"无法解析页面数据"，说明 Cookie 已过期。提示用户重新获取 Cookie 并更新 `cookie.txt`。

## 依赖

脚本需要以下 Python 包（使用前确认已安装）：

```bash
pip install requests lxml tqdm
```
