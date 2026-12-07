#!/usr/bin/env python3
"""在原始领主粉版 PVF 上定点修改 HellParty 掉落概率，不重打包。

只改 etc/itemdropinfo_monster_hell.etc 的 [basis of rarity dicision] 段：
A/B/C 三行的阈值改成 0/500000/760000/920000/1000000（对应 50/26/16/8%）。
末位哨兵保持原值。其余一切字节不动。

用法：
    python scripts/pvf_patch_probability.py --src <原PVF> --dst <输出PVF>
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pvf_patch as P

TARGET = 'etc/itemdropinfo_monster_hell.etc'
# 等宽替换（6 位数字 -> 6 位数字），保持文件长度 1733 不变
REPLACEMENTS = [
    (b'924300', b'500000'),  # A 行 高级阈值
    (b'988000', b'760000'),  # A 行 稀有阈值
    (b'992000', b'920000'),  # A 行 神器阈值
    (b'923100', b'500000'),  # B 行
    (b'998000', b'760000'),  # B 行
    (b'926200', b'500000'),  # C 行
    (b'999000', b'760000'),  # C 行
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--dst', required=True)
    args = ap.parse_args()

    data = Path(args.src).read_bytes()
    hdr = P.parse_header(data)
    to, dl, dc = hdr['tree_offset'], hdr['dir_len'], hdr['dir_crc']
    print(f"头: {hdr['uuid']} files={hdr['file_count']}")

    # 解密目录树
    tree = bytearray(data[to:to + dl])
    P.decrypt_block(tree, dc)
    entries = P.parse_tree(tree)
    print(f"目录树 {len(entries)} 条")

    e = next((x for x in entries if x['path'] == TARGET), None)
    if not e:
        raise SystemExit(f"未找到 {TARGET}")
    print(f"目标: len={e['file_len']} crc={hex(e['file_crc'])} off={e['rel_off']}")

    # 解密目标文件块
    pos = to + dl + e['rel_off']
    pad = (e['file_len'] + 3) & ~3
    blk = bytearray(data[pos:pos + pad])
    P.decrypt_block(blk, e['file_crc'])

    # 改明文（等宽替换，长度不变）
    old_plain = bytes(blk[:e['file_len']])
    new_plain = old_plain
    for old, new in REPLACEMENTS:
        n = new_plain.count(old)
        if n != 1:
            raise SystemExit(f"替换 {old!r} 期望 1 次，实际 {n} 次")
        new_plain = new_plain.replace(old, new)
    if len(new_plain) != len(old_plain):
        raise SystemExit("长度变化，中止")
    print("改动验证:", [x for x in new_plain.decode('cp949', 'replace').splitlines() if x.strip().startswith(('0\t', '//`'))][:6])

    # 加密新块（用新内容的 CRC32 作 key）
    import zlib
    new_crc = zlib.crc32(new_plain) & P.M
    new_block = bytearray(new_plain) + bytearray(pad - len(new_plain))
    P.encrypt_block(new_block, new_crc)
    print(f"新文件 CRC32={hex(new_crc)}")

    # 更新目录树里该条目的 fileCrc32（明文态）
    # crc_offset 指向 fileCrc32 字段（parse_tree 已修正 o 推进）
    import struct
    struct.pack_into('<I', tree, e['crc_offset'], new_crc)

    # 用原 dirCrc 重新加密目录树（头部字段不变）
    P.encrypt_block(tree, dc)

    # 组装输出
    out = bytearray(data)
    out[to:to + dl] = tree
    out[pos:pos + pad] = new_block
    Path(args.dst).write_bytes(out)
    print(f"写出 {args.dst}: {len(out)} 字节（原 {len(data)}，差 {len(out)-len(data)}）")


if __name__ == '__main__':
    main()
