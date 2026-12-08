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

def _rewrite_ico_as_bmp(ico_path: Path, img: Image.Image):
    """把 PNG 格式的 ICO 重写为传统 BMP/DIB 格式（Windows/PyInstaller 需要）。
    ICO 内每帧：BITMAPINFOHEADER(40B) + BGRA 像素 + AND 掩码(1bpp, 32B 对齐)。
    """
    import io, struct
    sizes = [256, 128, 64, 48, 32, 16]
    frames = []
    for sz in sizes:
        im = img.resize((sz, sz), Image.LANCZOS).convert('RGBA')
        # BGRA 行顺序自下而上
        px = im.load()
        bgra = bytearray()
        for y in range(sz - 1, -1, -1):
            for x in range(sz):
                r, g, b, a = px[x, y]
                bgra += bytes((b, g, r, a))
        # AND 掩码：全 0（不透明），每行 4 字节对齐
        mask_row = ((sz + 31) // 32) * 4
        mask = bytearray(mask_row * sz)
        # BITMAPINFOHEADER: 宽, 高*2(含掩码), 平面1, bpp32, 压缩0, 图像大小, ...
        dib = struct.pack('<IiiHHIIiiII',
                          40, sz, sz * 2, 1, 32, 0,
                          len(bgra) + len(mask), 0, 0, 0, 0)
        frames.append(bytes(dib) + bytes(bgra) + bytes(mask))

    # 写 ICO 头 + 目录
    out = bytearray(struct.pack('<HHH', 0, 1, len(frames)))
    offset = 6 + 16 * len(frames)
    for sz, frame in zip(sizes, frames):
        out += struct.pack('<BBBBHHII',
                           sz if sz < 256 else 0, sz if sz < 256 else 0,
                           0, 0, 1, 32, len(frame), offset)
        offset += len(frame)
    for frame in frames:
        out += frame
    ico_path.write_bytes(out)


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
    # Pillow 默认把 ICO 存成 PNG 压缩，PyInstaller 在 Windows 上不认，
    # 必须转成传统 BMP(DIB) 格式 ICO
    img.convert('RGBA').save(ico_path, format='ICO',
                             sizes=[(256,256), (128,128), (64,64), (48,48), (32,32), (16,16)])
    # 强制重写为 BMP 格式：Pillow 13 的 ICO 用 PNG，需手动转换
    _rewrite_ico_as_bmp(ico_path, img)
    print('生成:', png_path, ico_path)

if __name__ == '__main__':
    main()
