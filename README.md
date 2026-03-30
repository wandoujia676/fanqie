# 番茄小说下载器

从 [fanqienovel.com](https://fanqienovel.com) 下载完整小说，支持 SVIP 账号全章节下载。

## 功能

- **SVIP 全章节下载** — 付费章节全部可下载
- **字体混淆解码** — 自动解码番茄小说的字体加密
- **断点续传** — 中断后重新运行自动从上次位置继续
- **Claude Code Skill** — 支持 `/fanqie` 斜杠命令快速调用

## 快速开始

### 1. 安装依赖

```bash
pip install requests lxml tqdm
```

### 2. 准备 Cookie

1. 浏览器登录 fanqienovel.com（需要 SVIP 账号）
2. F12 → Application → Cookies，复制完整 Cookie 字符串
3. 保存到项目目录下的 `cookie.txt`（单行纯文本）

### 3. 下载小说

```bash
python download_novel.py <书籍URL或ID> [cookie字符串]
```

示例：
```bash
# 提供 cookie 文件
python skill/scripts/download.py 6835392756689406980 --cookie-file cookie.txt

# 交互式输入 cookie
python download_novel.py https://fanqienovel.com/page/6835392756689406980
```

## Claude Code Skill

将 `skill/` 目录复制到 `~/.claude/skills/fanqie-downloader/` 即可使用：

```bash
cp -r skill/ ~/.claude/skills/fanqie-downloader/
```

然后在 Claude Code 中使用：
```
/fanqie https://fanqienovel.com/page/6835392756689406980
```

## 其他工具

- **book_source_server.py** — Legado 阅读 App 书源服务器（端口 8080）
- **generate_qr.py** — 生成书源导入二维码

## 注意事项

- 需要 SVIP 账号才能下载完整内容
- Cookie 有效期约 60 天，过期后需重新获取
- 下载速度约每章 1 秒，1000 章约 10-15 分钟
- 请勿用于商业用途，仅供个人阅读
