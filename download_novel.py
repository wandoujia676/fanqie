#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄小说下载器
从 fanqienovel.com 下载免费小说
"""

import re
import sys
import json
import time
import random
import os
import requests
from lxml import etree
from tqdm import tqdm

# 确保输出编码正确
sys.stdout.reconfigure(encoding='utf-8')

# 解码范围
CODE = [[58344, 58715], [58345, 58716]]

# 脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def load_charset():
    """从本地或远程加载字符映射表"""
    charset_path = os.path.join(SCRIPT_DIR, 'charset.json')

    # 如果本地没有，从 GitHub 下载
    if not os.path.exists(charset_path):
        print("正在下载字符映射表...")
        resp = requests.get(
            'https://raw.githubusercontent.com/ying-ck/fanqienovel-downloader/refs/heads/main/src/charset.json',
            timeout=15
        )
        resp.raise_for_status()
        with open(charset_path, 'w', encoding='utf-8') as f:
            f.write(resp.text)

    with open(charset_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def decode_content(text, charset, mode=0):
    """解码混淆的文字内容"""
    result = []
    for char in text:
        uni = ord(char)
        if CODE[mode][0] <= uni <= CODE[mode][1]:
            bias = uni - CODE[mode][0]
            if 0 <= bias < len(charset[mode]) and charset[mode][bias] != '?':
                result.append(charset[mode][bias])
            else:
                result.append(char)
        else:
            result.append(char)
    return ''.join(result)


def get_headers(cookie):
    """生成请求头"""
    return {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Cookie': cookie
    }


def get_novel_info(novel_id, cookie):
    """获取小说信息和章节列表"""
    url = f'https://fanqienovel.com/page/{novel_id}'
    resp = requests.get(url, headers=get_headers(cookie), timeout=30)
    resp.raise_for_status()

    match = re.search(r'window\.__INITIAL_STATE__\s*=\s*(\{.+?\});', resp.text, re.DOTALL)
    if not match:
        print("错误：无法解析页面数据，请检查Cookie是否有效")
        return None

    data = json.loads(match.group(1))
    page = data.get('page', {})

    chapters = []
    for volume in page.get('chapterListWithVolume', []):
        for ch in volume:
            chapters.append({
                'id': ch['itemId'],
                'title': ch.get('title', '')
            })

    return {
        'name': page.get('bookName', '未知书名'),
        'author': page.get('author', '未知作者'),
        'chapters': chapters
    }


def get_chapter_content(chapter_id, cookie, charset):
    """下载并解码单个章节"""
    url = f'https://fanqienovel.com/reader/{chapter_id}'
    resp = requests.get(url, headers=get_headers(cookie), timeout=30)
    resp.raise_for_status()

    # 用 lxml 提取正文段落
    content = '\n'.join(
        etree.HTML(resp.text).xpath(
            '//div[@class="muye-reader-content noselect"]//p/text()'
        )
    )

    if not content or len(content) < 10:
        return None, "内容为空或被拦截"

    # 优先用 mode 0 解码
    decoded = decode_content(content, charset, mode=0)

    # 检查是否还有未解码的字符，如果有则尝试 mode 1
    remaining = sum(1 for c in decoded if 0xE000 <= ord(c) <= 0xF8FF)
    if remaining > 0:
        decoded = decode_content(content, charset, mode=1)

    return decoded, None


def download_novel(novel_id, cookie):
    """下载整本小说"""
    # 加载字符映射表
    charset = load_charset()

    print("正在获取小说信息...")
    info = get_novel_info(novel_id, cookie)
    if not info:
        return

    book_name = info['name']
    chapters = info['chapters']

    print(f"\n书名: {book_name}")
    print(f"作者: {info['author']}")
    print(f"免费章节数: {len(chapters)}")

    if not chapters:
        print("没有可下载的免费章节")
        return

    # 准备输出文件
    safe_name = re.sub(r'[<>:"/\\|?*]', '_', book_name)
    output_path = os.path.join(SCRIPT_DIR, f"{safe_name}.txt")

    # 断点续传：加载已下载的章节
    progress_path = os.path.join(SCRIPT_DIR, f"{safe_name}_progress.json")
    downloaded = {}
    if os.path.exists(progress_path):
        with open(progress_path, 'r', encoding='utf-8') as f:
            downloaded = json.load(f)
        print(f"发现已下载 {len(downloaded)} 章，继续下载剩余章节...")

    failed = []

    print(f"\n开始下载...\n")
    for chapter in tqdm(chapters, desc="下载进度", unit="章"):
        ch_id = chapter['id']
        ch_title = chapter['title']

        # 跳过已下载的
        if ch_title in downloaded:
            continue

        try:
            content, error = get_chapter_content(ch_id, cookie, charset)
            if content:
                downloaded[ch_title] = content
                # 每下载10章保存一次进度
                if len(downloaded) % 10 == 0:
                    with open(progress_path, 'w', encoding='utf-8') as f:
                        json.dump(downloaded, f, ensure_ascii=False)
            else:
                failed.append(f"{ch_title}: {error}")
        except Exception as e:
            failed.append(f"{ch_title}: {e}")

        time.sleep(random.uniform(0.3, 0.8))

    # 保存最终进度
    with open(progress_path, 'w', encoding='utf-8') as f:
        json.dump(downloaded, f, ensure_ascii=False)

    # 按章节顺序组装内容并保存
    parts = [f"《{book_name}》\n作者：{info['author']}\n"]
    for chapter in chapters:
        ch_title = chapter['title']
        if ch_title in downloaded:
            parts.append(f"\n\n{ch_title}\n\n{downloaded[ch_title]}")

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(''.join(parts))

    success_count = sum(1 for ch in chapters if ch['title'] in downloaded)
    print(f"\n下载完成！")
    print(f"成功: {success_count} 章")
    print(f"失败: {len(failed)} 章")
    print(f"保存位置: {output_path}")

    if failed:
        print(f"\n失败章节（前10个）:")
        for fc in failed[:10]:
            print(f"  - {fc}")

    # 下载完成后删除进度文件
    if not failed:
        os.remove(progress_path)


def main():
    print("=" * 50)
    print("  番茄小说下载器")
    print("=" * 50)

    # 支持命令行参数: python download_novel.py <novel_id> [cookie]
    if len(sys.argv) >= 2:
        novel_input = sys.argv[1]
        if len(sys.argv) >= 3:
            cookie = sys.argv[2]
        else:
            cookie = input("\n请粘贴完整Cookie: ").strip()
    else:
        cookie = input("\n请粘贴完整Cookie: ").strip()
        if not cookie:
            print("Cookie 不能为空")
            return
        novel_input = input("请输入小说ID或完整URL: ").strip()

    # 从 URL 中提取 ID
    match = re.search(r'(\d{10,})', novel_input)
    if not match:
        print("无效的小说ID")
        return

    novel_id = match.group(1)
    download_novel(novel_id, cookie)


if __name__ == '__main__':
    main()
