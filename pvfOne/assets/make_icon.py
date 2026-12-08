"""生成 pvfOne 图标（PNG + ICO）。

设计：DNF 风格变体——深蓝圆形底 + 金色双层装饰边 + 中心金色「PVF」字样
+ 金色准星定位点（呼应"定点修改"）。参考客户端 DNF.ico 的蓝金配色与奇幻感，
但做成 pvfOne 自己的标识。用 4x 超采样绘制后缩小，得到平滑边缘。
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


GOLD = (232, 186, 90, 255)
GOLD_LIGHT = (255, 220, 140, 255)
GOLD_DARK = (150, 110, 40, 255)
NAVY = (16, 26, 58, 255)
NAVY_LIGHT = (32, 52, 96, 255)


def main():
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    c = SIZE // 2
    # 外圈金边（圆形）
    d.ellipse((8*S, 8*S, SIZE-8*S, SIZE-8*S), fill=GOLD_DARK)
    # 深蓝主圆
    d.ellipse((16*S, 16*S, SIZE-16*S, SIZE-16*S), fill=NAVY)
    # 内圈细金边
    d.ellipse((30*S, 30*S, SIZE-30*S, SIZE-30*S), outline=GOLD, width=3*S)
    # 内层亮蓝环（渐变感）
    d.ellipse((40*S, 40*S, SIZE-40*S, SIZE-40*S), fill=NAVY_LIGHT)

    # 顶部/底部装饰：对称的金色小菱形（DNF 那种华丽感）
    for dy in (26*S, SIZE-34*S):
        d.polygon([(c, dy), (c+8*S, dy+8*S), (c, dy+16*S), (c-8*S, dy+8*S)], fill=GOLD_LIGHT)

    # 中心「PVF」金色字样（衬线粗体，有奇幻感）
    from PIL import ImageFont
    font_path = r'C:\Windows\Fonts\georgiab.ttf'
    font = ImageFont.truetype(font_path, 78 * S)
    text = 'PVF'
    box = d.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    tx, ty = c - tw // 2, int(c - th // 2 - 8*S)
    # 描边（深色）再填金
    d.text((tx, ty), text, font=font, fill=GOLD_DARK,
           stroke_width=5*S, stroke_fill=GOLD_DARK)
    d.text((tx, ty), text, font=font, fill=GOLD_LIGHT)

    # 准星定位标记（金色十字 + 中心圆环）覆盖在文字下方，呼应"定点修改"
    qy = int(c + 58*S)
    d.ellipse((c-22*S, qy-22*S, c+22*S, qy+22*S), outline=GOLD, width=4*S)
    d.ellipse((c-6*S, qy-6*S, c+6*S, qy+6*S), fill=GOLD_LIGHT)
    for dx in (-34*S, 34*S):
        d.line((c+dx, qy, c+dx//2, qy), fill=GOLD, width=3*S)
    d.line((c, qy-34*S, c, qy-22*S), fill=GOLD, width=3*S)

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
