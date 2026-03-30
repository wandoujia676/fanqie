#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地书源服务器 - 为"阅读"APP提供番茄小说内容
"""
import sys
import json
import re
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import requests
from lxml import etree

# 确保输出编码正确
sys.stdout.reconfigure(encoding='utf-8')

# 配置
COOKIE = "x-web-secsdk-uid=19389563-170c-49b6-9c14-199b07014bae; Hm_lvt_2667d29c8e792e6fa9182c20a3013175=1774517479; HMACCOUNT=6E2833AB62242700; s_v_web_id=verify_mn79w1ud_RzAFNAMq_SSHd_41Fz_Bih5_y3uOEpjrdLPP; csrf_session_id=fad60f83fe4100c40fe61e767a3e06f2; novel_web_id=7621494526217684480; gfkadpd=2503,36144; serial_uuid=7621494526217684480; serial_webid=7621494526217684480; passport_csrf_token=fb004e4021135b97954040ecf6544235; passport_csrf_token_default=fb004e4021135b97954040ecf6544235; passport_mfa_token=CjXLtKTiTGdUCJca2egMParKr4BMux4lCrOqvBbazXPFEfFi4Y8jb4rw1XchTXyxIBn%2BU8rz2RpKCjwAAAAAAAAAAAAAUDrZdZ3bdfaQLaB3ulz4wq9hQ76h3b62k9tzKv2KXxB%2FykSQAKHOWGgPnWK5uDcD5z4QgJCNDhj2sdFsIAIiAQPvpBcB; d_ticket=9130231b5b2cf553f245919f849cfb0a2bb51; odin_tt=ff853af42fee614b520299cd2be241ccf25c0330056e76d2bc459865b85856064b78d75627c2283d8e6be2b8ffc9b869; n_mh=SenB2k_xBOi9LrFKkneONucrfpshs-VkjR_vLG3DU3M; passport_auth_status=9b6b025681d325e4dbc7313e3571d182%2C; passport_auth_status_ss=9b6b025681d325e4dbc7313e3571d182%2C; sid_guard=733753a1a67f3fe46133a2c35cb17905%7C1774518111%7C5184000%7CMon%2C+25-May-2026+09%3A41%3A51+GMT; uid_tt=2d10d43457fa87708a1fc0a493062a98; uid_tt_ss=2d10d43457fa87708a1fc0a493062a98; sid_tt=733753a1a67f3fe46133a2c35cb17905; sessionid=733753a1a67f3fe46133a2c35cb17905; sessionid_ss=733753a1a67f3fe46133a2c35cb17905; session_tlb_tag=sttt%7C8%7CczdToaZ_P-RhM6LDXLF5Bf________-k6LGhtMy4asHOws5G94AGSZacaHAvhBU4UxVBf-aa7Z0%3D; is_staff_user=false; use_biz_token=true; sid_ucp_v1=1.0.0-KDMwZDViZDRkMTYxMTgzNjA0ZmM0NWViZDlhN2QxMjE2OTlmOTc1OTUKHQiCp73J2AIQ3_6TzgYYxxMgDDDAtfPTBTgCQPEHGgJsZiIgNzMzNzUzYTFhNjdmM2ZlNDYxMzNhMmMzNWNiMTc5MDU; ssid_ucp_v1=1.0.0-KDMwZDViZDRkMTYxMTgzNjA0ZmM0NWViZDlhN2QxMjE2OTlmOTc1OTUKHQiCp73J2AIQ3_6TzgYYxxMgDDDAtfPTBTgCQPEHGgJsZiIgNzMzNzUzYTFhNjdmM2ZlNDYxMzNhMmMzNWNiMTc5MDU; Hm_lpvt_2667d29c8e792e6fa9182c20a3013175=1774537387; ttwid=1%7CN6uByCQKauUwff0iQV_7-l7vC7aRIck24QMdtwIixu8%7C1774537390%7C2e519728730cbe30512301e0830c11f7e0991eb35308f2a3f1ad3019c929794a"  # 在这里填入你的完整Cookie
PORT = 8080

def load_charset():
    """加载字符映射表"""
    with open('charset.json', 'r', encoding='utf-8') as f:
        return json.load(f)

def decode_content(text, charset, mode=0):
    """解码混淆文字"""
    CODE = [[58344, 58715], [58345, 58716]]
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

def get_book_info(book_id):
    """获取小说信息"""
    url = f'https://fanqienovel.com/page/{book_id}'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Cookie': COOKIE
    }
    resp = requests.get(url, headers=headers, timeout=30)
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
                'title': ch.get('title', ''),
                'index': len(chapters)
            })

    return {
        'name': page.get('bookName', ''),
        'author': page.get('author', ''),
        'intro': page.get('abstract', ''),
        'cover': page.get('thumbUri', ''),
        'chapters': chapters
    }

def get_chapter_content(chapter_id, charset):
    """获取章节内容"""
    url = f'https://fanqienovel.com/reader/{chapter_id}'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Cookie': COOKIE
    }
    resp = requests.get(url, headers=headers, timeout=30)
    content = '\n'.join(etree.HTML(resp.text).xpath('//div[@class="muye-reader-content noselect"]//p/text()'))

    if not content or len(content) < 10:
        return None

    decoded = decode_content(content, charset, mode=0)
    return decoded

class BookSourceHandler(BaseHTTPRequestHandler):
    charset = None

    def do_GET(self):
        """处理GET请求"""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        try:
            # 书籍信息接口
            if parsed.path == '/book':
                book_id = params.get('id', [''])[0]
                info = get_book_info(book_id)
                if info:
                    self.send_json(info)
                else:
                    self.send_error(404, 'Book not found')

            # 章节内容接口
            elif parsed.path == '/chapter':
                chapter_id = params.get('id', [''])[0]
                content = get_chapter_content(chapter_id, self.charset)
                if content:
                    self.send_json({'content': content})
                else:
                    self.send_error(404, 'Chapter not found')

            # 搜索接口（返回固定书籍）
            elif parsed.path == '/search':
                book_id = '6835392756689406980'
                info = get_book_info(book_id)
                if info:
                    self.send_json({'books': [info]})
                else:
                    self.send_json({'books': []})

            else:
                self.send_error(404)

        except Exception as e:
            self.send_error(500, str(e))

    def send_json(self, data):
        """发送JSON响应"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def log_message(self, format, *args):
        """自定义日志"""
        print(f"[{self.address_string()}] {format % args}")

def main():
    global COOKIE

    print("=" * 60)
    print("  番茄小说本地书源服务器")
    print("=" * 60)

    # 检查Cookie
    if not COOKIE:
        print("\n请先配置Cookie！")
        print("打开 book_source_server.py 文件")
        print("在第13行 COOKIE = \"\" 中填入你的完整Cookie")
        print("\nCookie获取方法：")
        print("1. 浏览器打开 fanqienovel.com 并登录")
        print("2. F12打开开发者工具 → Application → Cookies")
        print("3. 复制所有Cookie值")
        input("\n按回车退出...")
        return

    # 加载字符映射表
    print("\n正在加载字符映射表...")
    BookSourceHandler.charset = load_charset()
    print("✓ 字符映射表加载完成")

    # 启动服务器
    server = HTTPServer(('0.0.0.0', PORT), BookSourceHandler)
    print(f"\n✓ 服务器已启动: http://localhost:{PORT}")
    print(f"\n接口说明：")
    print(f"  书籍信息: http://localhost:{PORT}/book?id=6835392756689406980")
    print(f"  章节内容: http://localhost:{PORT}/chapter?id=<章节ID>")
    print(f"  搜索: http://localhost:{PORT}/search?q=<关键词>")
    print(f"\n按 Ctrl+C 停止服务器")
    print("=" * 60)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n服务器已停止")

if __name__ == '__main__':
    main()
