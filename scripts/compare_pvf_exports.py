#!/usr/bin/env python3
"""对比两份 PVF 导出的明文目录，找出新增/删除/改动的文件。

用途：判断两个 PVF 是否同源、定位第三方补丁改了什么。
背景：PVF 是压缩容器，直接比对 PVF 字节会因重打包而全不同；
      正确方法是导出内部明文后逐文件比对（见 docs/research/07）。

用法:
    python scripts/compare_pvf_exports.py <基准目录> <对比目录> [--out 输出目录]

示例:
    python scripts/compare_pvf_exports.py .tmp/pvf-export .tmp/pvf-export-mod --out .tmp

输出:
    <输出目录>/mod-added.txt    仅对比目录有的文件（新增）
    <输出目录>/mod-removed.txt  仅基准目录有的文件（删除）
    <输出目录>/mod-changed.txt  同名但内容不同的文件（改动）
"""

import argparse
import hashlib
import os
import sys


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.digest()


def list_files(root):
    """返回相对路径 -> 绝对路径 的映射。"""
    result = {}
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            result[os.path.relpath(full, root)] = full
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("base", help="基准导出目录（如我们自己的 PVF 导出）")
    ap.add_argument("other", help="对比导出目录（如第三方修改版 PVF 导出）")
    ap.add_argument("--out", default=".", help="清单输出目录（默认当前目录）")
    args = ap.parse_args()

    if not os.path.isdir(args.base) or not os.path.isdir(args.other):
        sys.exit("错误：基准目录和对比目录都必须存在")

    base_files = list_files(args.base)
    other_files = list_files(args.other)
    base_keys = set(base_files)
    other_keys = set(other_files)

    added = sorted(other_keys - base_keys)
    removed = sorted(base_keys - other_keys)
    common = base_keys & other_keys
    changed = []
    for rel in sorted(common):
        if md5(base_files[rel]) != md5(other_files[rel]):
            changed.append(rel)

    os.makedirs(args.out, exist_ok=True)
    for name, items in (
        ("mod-added.txt", added),
        ("mod-removed.txt", removed),
        ("mod-changed.txt", changed),
    ):
        path = os.path.join(args.out, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(items))
        print(f"{name}: {len(items)} 条 -> {path}")

    print(f"\n基准文件数: {len(base_files)}")
    print(f"对比文件数: {len(other_files)}")
    print(f"同名相同: {len(common) - len(changed)}")
    print(f"同名改动: {len(changed)}")
    print(f"新增: {len(added)}, 删除: {len(removed)}")


if __name__ == "__main__":
    main()
