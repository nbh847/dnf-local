#!/usr/bin/env python3
"""解析 DNF NPK 资源包：列出内部 IMG 文件、校验 SHA-256 校验码。

NPK 格式（见 docs/research/05-NPK资源补丁机制.md）:
    [魔数 16 字节 "NeoplePack_Bill\\0"]
    [IMG 数量 4 字节]
    [IMG 索引表 N × 264 字节] = 4 字节偏移 + 4 字节大小 + 256 字节加密文件名
    [校验码 32 字节 SHA-256]  范围 [0, ((20 + N*264)//17)*17)
    [IMG 数据区]

文件名加密: 明文 XOR 256 字节密钥（puchikon@neople dungeon and fighter + DNF 填充 + 末字节 0）

用法:
    python scripts/npk_inspect.py <file.npk> [更多.npk ...]

"""

import argparse
import hashlib
import os
import struct

MAGIC = b"NeoplePack_Bill\x00"
INDEX_SIZE = 264
BASE_KEY = b"puchikon@neople dungeon and fighter"
KEY = (BASE_KEY + b"DNF" * 100)[:256]
KEY = KEY[:255] + b"\x00"


def decode_name(enc):
    raw = bytes(enc[i] ^ KEY[i] for i in range(256))
    end = 0
    for i, b in enumerate(raw):
        if b < 32 or b > 126:
            break
        end = i + 1
    return raw[:end].decode("ascii", "replace")


def inspect(path):
    data = open(path, "rb").read()
    if data[:16] != MAGIC:
        print(f"{path}: 不是 NPK（魔数不符）")
        return
    count = struct.unpack_from("<I", data, 16)[0]
    print(f"\n=== {os.path.basename(path)} ===")
    print(f"大小: {len(data)} 字节, IMG 数: {count}")

    for i in range(count):
        pos = 20 + i * INDEX_SIZE
        if pos + INDEX_SIZE > len(data):
            print(f"  索引 {i} 越界，停止")
            break
        offset, size = struct.unpack_from("<II", data, pos)
        name = decode_name(data[pos + 8:pos + 8 + 256])
        print(f"  [{i}] {name}  offset={offset} size={size}")

    limit = ((20 + count * INDEX_SIZE) // 17) * 17
    calc = hashlib.sha256(data[:limit]).hexdigest()
    stored_pos = 20 + count * INDEX_SIZE
    stored = data[stored_pos:stored_pos + 32].hex()
    print(f"校验: {'匹配' if calc == stored else '不匹配'} (calc={calc[:16]}, stored={stored[:16]})")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="+", help="一个或多个 NPK 文件")
    args = ap.parse_args()
    for path in args.files:
        if os.path.isfile(path):
            inspect(path)
        else:
            print(f"文件不存在: {path}")


if __name__ == "__main__":
    main()
