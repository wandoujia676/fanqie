import qrcode
import json

with open('legado_book_source.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

json_str = json.dumps(data, ensure_ascii=False, separators=(',', ':'))

qr = qrcode.QRCode(version=None, box_size=10, border=4)
qr.add_data(json_str)
qr.make(fit=True)

img = qr.make_image(fill_color="black", back_color="white")
img.save("book_source_qr.png")
print("二维码已生成: book_source_qr.png")
