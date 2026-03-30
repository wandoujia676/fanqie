#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄小说下载器 (SVIP)
从 fanqienovel.com 下载完整小说，需要 SVIP 账号的 Cookie。

用法:
  python download.py <book_id_or_url> [--cookie-file FILE] [--output-dir DIR] [--charset-file FILE]
"""

import re
import sys
import json
import time
import random
import os
import argparse
import requests
from lxml import etree
from tqdm import tqdm

# 解码范围（番茄小说字体混淆的两种模式）
CODE = [[58344, 58715], [58345, 58716]]


def load_charset(charset_path):
    """加载字符映射表，本地没有则从 GitHub 下载"""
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
    """获取小说信息和全部章节列表（SVIP 不过滤付费章节）"""
    url = f'https://fanqienovel.com/page/{novel_id}'
    resp = requests.get(url, headers=get_headers(cookie), timeout=30)
    resp.raise_for_status()

    match = re.search(r'window\.__INITIAL_STATE__\s*=\s*(\{.+?\});', resp.text, re.DOTALL)
    if not match:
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

    content = '\n'.join(
        etree.HTML(resp.text).xpath(
            '//div[@class="muye-reader-content noselect"]//p/text()'
        )
    )

    if not content or len(content) < 10:
        return None, "内容为空或被拦截"

    decoded = decode_content(content, charset, mode=0)
    remaining = sum(1 for c in decoded if 0xE000 <= ord(c) <= 0xF8FF)
    if remaining > 0:
        decoded = decode_content(content, charset, mode=1)

    return decoded, None


def download_novel(novel_id, cookie, output_dir, charset_path):
    """下载整本小说，返回结果摘要 dict"""
    charset = load_charset(charset_path)

    print("正在获取小说信息...")
    info = get_novel_info(novel_id, cookie)
    if not info:
        return {"success": False, "error": "无法解析页面数据，请检查Cookie是否有效或书籍ID是否正确"}

    book_name = info['name']
    chapters = info['chapters']

    print(f"书名: {book_name}")
    print(f"作者: {info['author']}")
    print(f"总章节数: {len(chapters)}")

    if not chapters:
        return {"success": False, "error": "没有找到任何章节"}

    safe_name = re.sub(r'[<>:"/\\|?*]', '_', book_name)
    output_path = os.path.join(output_dir, f"{safe_name}.txt")
    progress_path = os.path.join(output_dir, f"{safe_name}_progress.json")

    # 断点续传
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

        if ch_title in downloaded:
            continue

        try:
            content, error = get_chapter_content(ch_id, cookie, charset)
            if content:
                downloaded[ch_title] = content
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

    # 按章节顺序组装并保存
    parts = [f"《{book_name}》\n作者：{info['author']}\n"]
    for chapter in chapters:
        ch_title = chapter['title']
        if ch_title in downloaded:
            parts.append(f"\n\n{ch_title}\n\n{downloaded[ch_title]}")

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(''.join(parts))

    success_count = sum(1 for ch in chapters if ch['title'] in downloaded)

    # 下载完成后删除进度文件
    if not failed and os.path.exists(progress_path):
        os.remove(progress_path)

    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)

    return {
        "success": True,
        "book_name": book_name,
        "author": info['author'],
        "total_chapters": len(chapters),
        "downloaded_chapters": success_count,
        "failed_chapters": len(failed),
        "output_path": output_path,
        "file_size_mb": round(file_size_mb, 2),
        "failed_list": failed[:10] if failed else []
    }


def extract_book_id(input_str):
    """从 URL 或纯数字中提取书籍 ID"""
    match = re.search(r'(\d{10,})', input_str)
    return match.group(1) if match else None


def main():
    parser = argparse.ArgumentParser(description='番茄小说下载器 (SVIP)')
    parser.add_argument('book', help='书籍ID或完整URL')
    parser.add_argument('--cookie-file', default='cookie.txt', help='Cookie文件路径 (默认: 当前目录/cookie.txt)')
    parser.add_argument('--output-dir', default='.', help='输出目录 (默认: 当前目录)')
    parser.add_argument('--charset-file', default=None, help='charset.json路径 (默认: 脚本同目录或输出目录)')
    args = parser.parse_args()

    # 提取书籍 ID
    book_id = extract_book_id(args.book)
    if not book_id:
        print(json.dumps({"success": False, "error": f"无法从 '{args.book}' 中提取书籍ID"}, ensure_ascii=False))
        sys.exit(1)

    # 读取 Cookie
    cookie_path = args.cookie_file
    if not os.path.isabs(cookie_path):
        cookie_path = os.path.join(os.getcwd(), cookie_path)

    if not os.path.exists(cookie_path):
        print(json.dumps({"success": False, "error": f"Cookie文件不存在: {cookie_path}"}, ensure_ascii=False))
        sys.exit(1)

    with open(cookie_path, 'r', encoding='utf-8') as f:
        cookie = f.read().strip()

    if not cookie:
        print(json.dumps({"success": False, "error": "Cookie文件为空"}, ensure_ascii=False))
        sys.exit(1)

    # 输出目录
    output_dir = args.output_dir
    if not os.path.isabs(output_dir):
        output_dir = os.path.join(os.getcwd(), output_dir)
    os.makedirs(output_dir, exist_ok=True)

    # charset.json 路径
    if args.charset_file:
        charset_path = args.charset_file
    else:
        # 优先在输出目录找，其次在脚本目录找
        script_dir = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(output_dir, 'charset.json'),
            os.path.join(script_dir, 'charset.json'),
        ]
        charset_path = next((p for p in candidates if os.path.exists(p)), candidates[0])

    # 确保输出编码正确
    sys.stdout.reconfigure(encoding='utf-8')

    # 执行下载
    result = download_novel(book_id, cookie, output_dir, charset_path)

    # 打印 JSON 摘要（最后一行，方便 Claude 解析）
    print(f"\n##RESULT## {json.dumps(result, ensure_ascii=False)}")

    sys.exit(0 if result.get('success') else 1)


if __name__ == '__main__':
    main()
