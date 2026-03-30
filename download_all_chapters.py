#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
import json
import re
import time
import random
import requests
from lxml import etree
from tqdm import tqdm

COOKIE = "x-web-secsdk-uid=19389563-170c-49b6-9c14-199b07014bae; Hm_lvt_2667d29c8e792e6fa9182c20a3013175=1774517479; HMACCOUNT=6E2833AB62242700; s_v_web_id=verify_mn79w1ud_RzAFNAMq_SSHd_41Fz_Bih5_y3uOEpjrdLPP; csrf_session_id=fad60f83fe4100c40fe61e767a3e06f2; novel_web_id=7621494526217684480; gfkadpd=2503,36144; serial_uuid=7621494526217684480; serial_webid=7621494526217684480; passport_csrf_token=fb004e4021135b97954040ecf6544235; passport_csrf_token_default=fb004e4021135b97954040ecf6544235; passport_mfa_token=CjXLtKTiTGdUCJca2egMParKr4BMux4lCrOqvBbazXPFEfFi4Y8jb4rw1XchTXyxIBn%2BU8rz2RpKCjwAAAAAAAAAAAAAUDrZdZ3bdfaQLaB3ulz4wq9hQ76h3b62k9tzKv2KXxB%2FykSQAKHOWGgPnWK5uDcD5z4QgJCNDhj2sdFsIAIiAQPvpBcB; d_ticket=9130231b5b2cf553f245919f849cfb0a2bb51; odin_tt=ff853af42fee614b520299cd2be241ccf25c0330056e76d2bc459865b85856064b78d75627c2283d8e6be2b8ffc9b869; n_mh=SenB2k_xBOi9LrFKkneONucrfpshs-VkjR_vLG3DU3M; passport_auth_status=9b6b025681d325e4dbc7313e3571d182%2C; passport_auth_status_ss=9b6b025681d325e4dbc7313e3571d182%2C; sid_guard=733753a1a67f3fe46133a2c35cb17905%7C1774518111%7C5184000%7CMon%2C+25-May-2026+09%3A41%3A51+GMT; uid_tt=2d10d43457fa87708a1fc0a493062a98; uid_tt_ss=2d10d43457fa87708a1fc0a493062a98; sid_tt=733753a1a67f3fe46133a2c35cb17905; sessionid=733753a1a67f3fe46133a2c35cb17905; sessionid_ss=733753a1a67f3fe46133a2c35cb17905; session_tlb_tag=sttt%7C8%7CczdToaZ_P-RhM6LDXLF5Bf________-k6LGhtMy4asHOws5G94AGSZacaHAvhBU4UxVBf-aa7Z0%3D; is_staff_user=false; use_biz_token=true; sid_ucp_v1=1.0.0-KDMwZDViZDRkMTYxMTgzNjA0ZmM0NWViZDlhN2QxMjE2OTlmOTc1OTUKHQiCp73J2AIQ3_6TzgYYxxMgDDDAtfPTBTgCQPEHGgJsZiIgNzMzNzUzYTFhNjdmM2ZlNDYxMzNhMmMzNWNiMTc5MDU; ssid_ucp_v1=1.0.0-KDMwZDViZDRkMTYxMTgzNjA0ZmM0NWViZDlhN2QxMjE2OTlmOTc1OTUKHQiCp73J2AIQ3_6TzgYYxxMgDDDAtfPTBTgCQPEHGgJsZiIgNzMzNzUzYTFhNjdmM2ZlNDYxMzNhMmMzNWNiMTc5MDU; Hm_lpvt_2667d29c8e792e6fa9182c20a3013175=1774537387; ttwid=1%7CN6uByCQKauUwff0iQV_7-l7vC7aRIck24QMdtwIixu8%7C1774537390%7C2e519728730cbe30512301e0830c11f7e0991eb35308f2a3f1ad3019c929794a"

CODE = [[58344, 58715], [58345, 58716]]

with open('charset.json', 'r', encoding='utf-8') as f:
    CHARSET = json.load(f)

def decode_content(text, mode=0):
    result = []
    for char in text:
        uni = ord(char)
        if CODE[mode][0] <= uni <= CODE[mode][1]:
            bias = uni - CODE[mode][0]
            if 0 <= bias < len(CHARSET[mode]) and CHARSET[mode][bias] != '?':
                result.append(CHARSET[mode][bias])
            else:
                result.append(char)
        else:
            result.append(char)
    return ''.join(result)

def get_book_info(book_id):
    url = f'https://fanqienovel.com/page/{book_id}'
    headers = {'User-Agent': 'Mozilla/5.0', 'Cookie': COOKIE}
    resp = requests.get(url, headers=headers, timeout=30)
    match = re.search(r'window\.__INITIAL_STATE__\s*=\s*(\{.+?\});', resp.text, re.DOTALL)
    data = json.loads(match.group(1))
    page = data['page']
    chapters = []
    for volume in page['chapterListWithVolume']:
        for ch in volume:
            chapters.append({'id': ch['itemId'], 'title': ch['title']})
    return {'name': page['bookName'], 'author': page['author'], 'chapters': chapters}

def get_chapter_content(chapter_id):
    url = f'https://fanqienovel.com/reader/{chapter_id}'
    headers = {'User-Agent': 'Mozilla/5.0', 'Cookie': COOKIE}
    resp = requests.get(url, headers=headers, timeout=30)
    content = '\n'.join(etree.HTML(resp.text).xpath('//div[@class="muye-reader-content noselect"]//p/text()'))
    return decode_content(content, mode=0) if content else None

print("=" * 60)
print("  番茄小说批量下载")
print("=" * 60)

book_id = '6835392756689406980'
print("\n正在获取小说信息...")
info = get_book_info(book_id)
print(f"书名: {info['name']}")
print(f"作者: {info['author']}")
print(f"章节数: {len(info['chapters'])}")

downloaded = {}
failed = []

print(f"\n开始下载...\n")
for chapter in tqdm(info['chapters'], desc="下载进度", unit="章"):
    try:
        content = get_chapter_content(chapter['id'])
        if content and len(content) > 300:
            downloaded[chapter['title']] = content
        else:
            failed.append(chapter['title'])
    except Exception as e:
        failed.append(f"{chapter['title']}: {e}")
    time.sleep(random.uniform(0.3, 0.8))

output = f"《{info['name']}》\n作者：{info['author']}\n\n"
for chapter in info['chapters']:
    if chapter['title'] in downloaded:
        output += f"\n\n{chapter['title']}\n\n{downloaded[chapter['title']]}\n\n" + "=" * 50

with open(f"{info['name']}_完整版.txt", 'w', encoding='utf-8') as f:
    f.write(output)

print(f"\n下载完成！")
print(f"成功: {len(downloaded)} 章")
print(f"失败: {len(failed)} 章")
print(f"保存位置: {info['name']}_完整版.txt")
