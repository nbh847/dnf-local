"""生成 pvfOne 图标（PNG + ICO）。

设计：深蓝圆角方形背景 + 文档图形（带折角）+ 蓝色定位点（呼应"定点修改"）。
用 4x 超采样绘制后缩小，得到平滑边缘。
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).resolve().parent
S = 4  # 超采样倍率
SIZE = 256 * S

def rounded_rect(d, box, radius, fill):
    d.rounded_rectangle(box, radius=radius, fill=fill)

def main():
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 背景：深蓝圆角方形
    m = 8 * S
    rounded_rect(d, (m, m, SIZE - m, SIZE - m), radius=48 * S, fill=(30, 30, 46, 255))

    # 内边框（淡蓝）
    m2 = 20 * S
    d.rounded_rectangle((m2, m2, SIZE - m2, SIZE - m2), radius=36 * S,
                        outline=(108, 156, 255, 90), width=2 * S)

    # 文档主体（白色带折角）
    x0, y0, x1, y1 = 60 * S, 44 * S, 196 * S, 212 * S
    fold = 34 * S
    # 文档轮廓：左上、右上、折角、右下、左下
    d.polygon([
        (x0, y0), (x1 - fold, y0), (x1, y0 + fold), (x1, y1), (x0, y1)
    ], fill=(228, 228, 240, 255))
    # 折角（深灰蓝）
    d.polygon([
        (x1 - fold, y0), (x1 - fold, y0 + fold), (x1, y0 + fold)
    ], fill=(140, 140, 170, 255))

    # 文档内的文本行（深灰）
    for i, yy in enumerate([96, 122, 148]):
        d.rounded_rectangle((x0 + 18*S, yy*S, x1 - 24*S - i*10*S, (yy + 7)*S),
                            radius=3*S, fill=(120, 120, 150, 255))

    # 蓝色定位标记（圆环 + 中心点）覆盖在文档右下
    cx, cy, r = 168*S, 170*S, 30*S
    d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(108, 156, 255, 255),
              outline=(255, 255, 255, 255), width=5*S)
    d.ellipse((cx-8*S, cy-8*S, cx+8*S, cy+8*S), fill=(255, 255, 255, 255))

    # 缩小到 256 并锐化
    img = img.resize((256, 256), Image.LANCZOS)
    png_path = OUT_DIR / 'pvfOne.png'
    img.save(png_path)
    ico_path = OUT_DIR / 'pvfOne.ico'
    img.save(ico_path, format='ICO', sizes=[(256,256), (128,128), (64,64), (48,48), (32,32), (16,16)])
    print('生成:', png_path, ico_path)

if __name__ == '__main__':
    main()
