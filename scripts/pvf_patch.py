#!/usr/bin/env python3
"""PVF 定点修改：只替换目标文件的数据块，不重打包。

原理见 docs/research/13-PVF加解密机制.md。
加密是每 4 字节 XOR crc 参数 + 循环右移 6 位；目录树用 dirTreeCrc32 作 key，
每个文件块用该条目的 fileCrc32 作 key。改文件块内容后，同步更新目录树里的
fileCrc32 字段，再用原来的 dirTreeCrc32 重新加密目录树即可，头部无需改动。

用法：
    python scripts/pvf_patch.py --src <原PVF> --dst <输出PVF> \
        --target etc/itemdropinfo_monster_hell.etc --new-content <明文文件>
"""

import argparse
import struct
import zlib
from pathlib import Path

M = 0xFFFFFFFF


def ror(v, n):
    return ((v >> n) | (v << (32 - n))) & M


def rol(v, n):
    return ((v << n) | (v >> (32 - n))) & M


def decrypt_block(buf: bytearray, crc: int):
    for i in range(0, len(buf), 4):
        v = struct.unpack_from('<I', buf, i)[0]
        struct.pack_into('<I', buf, i, ror((v ^ crc) & M, 6))


def encrypt_block(buf: bytearray, crc: int):
    for i in range(0, len(buf), 4):
        v = struct.unpack_from('<I', buf, i)[0]
        struct.pack_into('<I', buf, i, (rol(v, 6) ^ crc) & M)


def parse_header(data):
    uuidlen = struct.unpack_from('<I', data, 0)[0]
    uuid = data[4:4 + uuidlen].decode('ascii')
    o = 4 + uuidlen
    file_version = struct.unpack_from('<I', data, o)[0]; o += 4
    dir_len = struct.unpack_from('<I', data, o)[0]; o += 4
    dir_crc = struct.unpack_from('<I', data, o)[0]; o += 4
    file_count = struct.unpack_from('<i', data, o)[0]; o += 4
    return dict(uuidlen=uuidlen, uuid=uuid, file_version=file_version,
                dir_len=dir_len, dir_crc=dir_crc, file_count=file_count, tree_offset=o)


def parse_tree(plain: bytearray):
    """返回 (entries, 每个条目在明文树里的字节区间)。"""
    entries = []
    o = 0
    while o + 12 <= len(plain):
        start = o
        file_no = struct.unpack_from('<i', plain, o)[0]; o += 4
        path_len = struct.unpack_from('<i', plain, o)[0]; o += 4
        if path_len < 0 or path_len > 1000 or o + path_len + 12 > len(plain):
            break
        path = bytes(plain[o:o + path_len]).decode('cp949', 'replace'); o += path_len
        file_len = struct.unpack_from('<i', plain, o)[0]; o += 4
        crc_off = o
        file_crc = struct.unpack_from('<I', plain, o)[0]; o += 4
        rel_off = struct.unpack_from('<i', plain, o)[0]; o += 4
        entries.append(dict(file_no=file_no, path=path, file_len=file_len,
                            file_crc=file_crc, rel_off=rel_off,
                            tree_start=start, crc_offset=crc_off, end=o))
    return entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--dst', required=True)
    ap.add_argument('--target', required=True)
    ap.add_argument('--new-content', required=True)
    args = ap.parse_args()

    src = Path(args.src).read_bytes()
    hdr = parse_header(src)
    to, dl, dc = hdr['tree_offset'], hdr['dir_len'], hdr['dir_crc']
    print(f"头: uuid={hdr['uuid']} dirLen={dl} dirCrc={hex(dc)} files={hdr['file_count']}")

    tree = bytearray(src[to:to + dl])
    decrypt_block(tree, dc)
    entries = parse_tree(tree)
    print(f"目录树解析 {len(entries)} 条目")

    target = next((e for e in entries if e['path'] == args.target), None)
    if not target:
        raise SystemExit(f"未找到目标: {args.target}")
    print(f"目标: len={target['file_len']} crc={hex(target['file_crc'])} off={target['rel_off']}")

    # 解密原文件块，确认明文
    data_start = to + dl
    pos = data_start + target['rel_off']
    pad_len = (target['file_len'] + 3) & ~3
    old_block = bytearray(src[pos:pos + pad_len])
    decrypt_block(old_block, target['file_crc'])
    old_plain = bytes(old_block[:target['file_len']])
    print("原明文前 60 字节:", repr(old_plain[:60]))

    # 新内容
    new_plain = Path(args.new_content).read_bytes()
    if len(new_plain) != target['file_len']:
        raise SystemExit(f"新内容长度 {len(new_plain)} != 原长度 {target['file_len']}")
    new_crc = zlib.crc32(new_plain) & M
    print(f"新 CRC={hex(new_crc)}")

    # 加密新块
    new_block = bytearray(new_plain) + bytearray(pad_len - len(new_plain))
    encrypt_block(new_block, new_crc)

    # 更新目录树里该条目的 fileCrc32（明文状态）
    struct.pack_into('<I', tree, target['crc_offset'], new_crc)

    # 用原 dirCrc 重新加密目录树
    encrypt_block(tree, dc)

    # 组装输出
    out = bytearray(src)
    out[to:to + dl] = tree
    out[pos:pos + pad_len] = new_block
    Path(args.dst).write_bytes(out)
    print(f"写出 {args.dst} 大小 {len(out)}（原 {len(src)}）")


if __name__ == '__main__':
    main()
