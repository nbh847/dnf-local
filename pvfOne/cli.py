"""pvfOne CLI：命令行操作 PVF，供 AI agent / 脚本使用。"""

from __future__ import annotations

import argparse
import sys

from pvf_core import PVFFile


def cmd_info(args):
    p = PVFFile(args.pvf)
    h = p.header
    print(f'UUID: {h.uuid}')
    print(f'fileVersion: {h.file_version}')
    print(f'文件数: {len(p.entries)}')
    print(f'dirLen: {h.dir_len}  dirCrc: {hex(h.dir_crc)}')
    print(f'数据区起始: {hex(p.data_start)}')


def cmd_list(args):
    p = PVFFile(args.pvf)
    for path in p.list_files(args.prefix, args.limit):
        print(path)


def cmd_search(args):
    p = PVFFile(args.pvf)
    for path in p.search(args.keyword, args.limit):
        print(path)


def cmd_search_content(args):
    p = PVFFile(args.pvf)
    for path in p.search_content(args.keyword, args.prefix, args.limit):
        print(path)


def cmd_read(args):
    p = PVFFile(args.pvf)
    raw = p.read_bytes(args.path)
    if args.base64:
        import base64
        print(base64.b64encode(raw).decode('ascii'))
    else:
        # 优先用 buffer 直出原始字节；无 buffer（如测试里的 StringIO）时按 cp949 解码输出
        buf = getattr(sys.stdout, 'buffer', None)
        if buf is not None:
            buf.write(raw)
        else:
            sys.stdout.write(raw.decode('cp949', 'replace'))


def cmd_replace(args):
    p = PVFFile(args.pvf)
    n = p.replace_bytes(args.path, args.old.encode(args.encoding),
                        args.new.encode(args.encoding), args.count)
    out = p.save(args.out)
    print(f'替换 {n} 处，保存: {out}')


def cmd_patch_probability(args):
    """便捷命令：直接生成 HellParty 概率提升版（50/26/16/8）。"""
    p = PVFFile(args.pvf)
    target = 'etc/itemdropinfo_monster_hell.etc'
    pairs = [(b'924300', b'500000'), (b'988000', b'760000'), (b'992000', b'920000'),
             (b'923100', b'500000'), (b'998000', b'760000'),
             (b'926200', b'500000'), (b'999000', b'760000')]
    for old, new in pairs:
        p.replace_bytes(target, old, new)
    out = p.save(args.out)
    print(f'概率提升版已生成: {out}')


def cmd_diff(args):
    p = PVFFile(args.pvf)
    import json
    print(json.dumps(p.diff_summary(args.other), ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser(prog='pvfOne', description='PVF 查看/定点修改工具')
    sub = ap.add_subparsers(dest='cmd', required=True)

    x = sub.add_parser('info', help='PVF 信息'); x.add_argument('pvf'); x.set_defaults(f=cmd_info)
    x = sub.add_parser('list', help='列出文件'); x.add_argument('pvf'); x.add_argument('--prefix', default=''); x.add_argument('--limit', type=int, default=0); x.set_defaults(f=cmd_list)
    x = sub.add_parser('search', help='搜索文件'); x.add_argument('pvf'); x.add_argument('keyword'); x.add_argument('--limit', type=int, default=100); x.set_defaults(f=cmd_search)
    x = sub.add_parser('search-content', help='按内容搜索'); x.add_argument('pvf'); x.add_argument('keyword'); x.add_argument('--prefix', default=''); x.add_argument('--limit', type=int, default=100); x.set_defaults(f=cmd_search_content)
    x = sub.add_parser('read', help='读取文件'); x.add_argument('pvf'); x.add_argument('path'); x.add_argument('--base64', action='store_true'); x.set_defaults(f=cmd_read)
    x = sub.add_parser('replace', help='定点字节替换并保存'); x.add_argument('pvf'); x.add_argument('path'); x.add_argument('old'); x.add_argument('new'); x.add_argument('--out', required=True); x.add_argument('--count', type=int, default=1); x.add_argument('--encoding', default='ascii'); x.set_defaults(f=cmd_replace)
    x = sub.add_parser('patch-probability', help='生成 HellParty 概率提升版'); x.add_argument('pvf'); x.add_argument('--out', required=True); x.set_defaults(f=cmd_patch_probability)
    x = sub.add_parser('diff', help='字节差异摘要'); x.add_argument('pvf'); x.add_argument('other'); x.set_defaults(f=cmd_diff)

    args = ap.parse_args()
    args.f(args)


if __name__ == '__main__':
    main()
