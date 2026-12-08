"""pvfOne 核心库：PVF 老格式（GUID 头）的解析、解密、定点修改。

算法来源与实证见 docs/research/13-PVF加解密机制.md。
关键能力：定点替换单个文件的数据块，保持 PVF 物理结构不变，不重打包。
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

M = 0xFFFFFFFF
KEY_CONST = 0x81A79011  # 社区文档常量；本机 S2A3 变体实测直接用 crc 作 key


def ror(v: int, n: int) -> int:
    return ((v >> n) | (v << (32 - n))) & M


def rol(v: int, n: int) -> int:
    return ((v << n) | (v >> (32 - n))) & M


def decrypt_block(buf: bytearray, crc: int) -> None:
    """原地解密：每 4 字节 XOR crc 后循环右移 6 位。"""
    for i in range(0, len(buf), 4):
        v = struct.unpack_from('<I', buf, i)[0]
        struct.pack_into('<I', buf, i, ror((v ^ crc) & M, 6))


def encrypt_block(buf: bytearray, crc: int) -> None:
    """原地加密（解密的逆运算）。"""
    for i in range(0, len(buf), 4):
        v = struct.unpack_from('<I', buf, i)[0]
        struct.pack_into('<I', buf, i, (rol(v, 6) ^ crc) & M)


@dataclass
class PVFEntry:
    file_no: int
    path: str
    file_len: int
    file_crc: int
    rel_off: int
    crc_offset: int  # 该条目 fileCrc32 字段在目录树明文里的字节偏移


@dataclass
class PVFHeader:
    uuid_len: int
    uuid: str
    file_version: int
    dir_len: int
    dir_crc: int
    file_count: int
    tree_offset: int


class PVFFile:
    """打开一个 PVF，提供读取与定点修改能力。

    用法：
        pvf = PVFFile('Script.pvf')
        pvf.list_files()
        text = pvf.read_text('etc/xxx.etc')
        pvf.replace_bytes('etc/xxx.etc', b'924300', b'500000')
        pvf.save('out.pvf')
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data = bytearray(self.path.read_bytes())
        self.header = self._parse_header()
        self.tree_plain = bytearray(
            self.data[self.header.tree_offset:self.header.tree_offset + self.header.dir_len]
        )
        decrypt_block(self.tree_plain, self.header.dir_crc)
        self.entries = self._parse_tree()
        self._index = {e.path: e for e in self.entries}
        self._dirty_entries: dict[str, tuple[bytes, int]] = {}  # path -> (new plain, new crc)

    def _parse_header(self) -> PVFHeader:
        d = self.data
        uuid_len = struct.unpack_from('<I', d, 0)[0]
        uuid = bytes(d[4:4 + uuid_len]).decode('ascii')
        o = 4 + uuid_len
        file_version = struct.unpack_from('<I', d, o)[0]; o += 4
        dir_len = struct.unpack_from('<I', d, o)[0]; o += 4
        dir_crc = struct.unpack_from('<I', d, o)[0]; o += 4
        file_count = struct.unpack_from('<i', d, o)[0]; o += 4
        return PVFHeader(uuid_len, uuid, file_version, dir_len, dir_crc, file_count, o)

    def _parse_tree(self):
        entries = []
        buf = self.tree_plain
        o = 0
        while o + 12 <= len(buf):
            file_no = struct.unpack_from('<i', buf, o)[0]; o += 4
            path_len = struct.unpack_from('<i', buf, o)[0]; o += 4
            if path_len < 0 or path_len > 1000 or o + path_len + 12 > len(buf):
                break
            path = bytes(buf[o:o + path_len]).decode('cp949', 'replace'); o += path_len
            file_len = struct.unpack_from('<i', buf, o)[0]; o += 4
            crc_off = o
            file_crc = struct.unpack_from('<I', buf, o)[0]; o += 4
            rel_off = struct.unpack_from('<i', buf, o)[0]; o += 4
            entries.append(PVFEntry(file_no, path, file_len, file_crc, rel_off, crc_off))
        return entries

    @property
    def data_start(self) -> int:
        return self.header.tree_offset + self.header.dir_len

    def entry(self, path: str) -> PVFEntry | None:
        return self._index.get(path)

    def search(self, keyword: str, limit: int = 100) -> list[str]:
        kw = keyword.lower()
        return [p for p in self._index if kw in p.lower()][:limit]

    def list_files(self, prefix: str = '', limit: int = 0) -> list[str]:
        paths = [e.path for e in self.entries if e.path.startswith(prefix)]
        return paths[:limit] if limit else paths

    def read_bytes(self, path: str, use_pending: bool = True) -> bytes:
        if use_pending and path in self._dirty_entries:
            return self._dirty_entries[path][0]
        e = self.entry(path)
        if not e:
            raise KeyError(path)
        pad = (e.file_len + 3) & ~3
        blk = bytearray(self.data[self.data_start + e.rel_off:self.data_start + e.rel_off + pad])
        decrypt_block(blk, e.file_crc)
        return bytes(blk[:e.file_len])

    def read_text(self, path: str, encoding: str = 'auto') -> str:
        """读取文本。encoding='auto' 时智能检测中/韩编码，否则按指定编码解码。

        智能检测：GBK 解码后中文（CJK）字符占多者优先 GBK，否则 cp949。
        这样 .chn.str（GBK 中文）显示中文，而韩文注释的 .etc 显示韩文，不会乱码。
        """
        if encoding != 'auto':
            return self.read_bytes(path).decode(encoding, 'replace')
        raw = self.read_bytes(path)
        sample = raw[:8192]
        try:
            gbk = sample.decode('gbk')
        except UnicodeDecodeError:
            return raw.decode('cp949', 'replace')
        try:
            kor = sample.decode('cp949')
        except UnicodeDecodeError:
            return raw.decode('gbk', 'replace')
        def cjk(s):
            return sum(1 for c in s if '\u4e00' <= c <= '\u9fff')
        hangul = sum(1 for c in kor if '\uac00' <= c <= '\ud7af')  # 韩文音节
        if hangul > 0 and cjk(gbk) <= hangul:
            return raw.decode('cp949', 'replace')
        return raw.decode('gbk' if cjk(gbk) > 0 else 'cp949', 'replace')

    def string_ref_map(self, content: str) -> dict[str, str]:
        """解析内容里的 `<表号::键>` 字符串引用，返回 {原始引用: 中文文本}。

        pvfUtility 把这类引用显示成 `→ 中文`。表号由 string.lst 映射到
        .chn.str（GBK 中文）/ .kor.str（cp949 韩文）等字符串表。
        """
        import re
        refs = set(re.findall(r'<\d+::[^>]+>', content))
        if not refs:
            return {}
        # string.lst 表号 -> 文件（优先 chn 中文表）
        tables: dict[int, str] = {}
        try:
            for line in self.read_text('string.lst', 'cp949').splitlines():
                m = re.match(r'^(\d+)\s+`([^`]+)`', line)
                if m:
                    tables[int(m.group(1))] = m.group(2)
        except Exception:
            return {}
        paths = {e.path.lower(): e.path for e in self.entries}
        cache: dict[int, dict[str, str]] = {}

        def table(tbl: int) -> dict[str, str]:
            if tbl in cache:
                return cache[tbl]
            cache[tbl] = {}
            f = tables.get(tbl, '')
            real = paths.get(f.lower())
            if real:
                try:
                    raw = self.read_bytes(real)
                    enc = 'gbk' if '.chn.str' in f.lower() else 'cp949'
                    for line in raw.decode(enc, 'replace').splitlines():
                        if '>' in line:
                            k, v = line.split('>', 1)
                            cache[tbl][k.strip()] = v.strip()
                except Exception:
                    pass
            return cache[tbl]

        result: dict[str, str] = {}
        for ref in refs:
            m = re.match(r'<(\d+)::([^>]+)>', ref)
            if not m:
                continue
            tbl, key = int(m.group(1)), m.group(2)
            val = table(tbl).get(key)
            if val:
                result[ref] = val
        return result

    def skill_cn_map(self) -> dict[str, str]:
        """建立「韩文技能名 → 中文技能名」映射（skillname*.lst 用）。

        映射链（已实证）：
          skillname*.lst 的韩文名
          → 各职业 *skill.lst 的行尾注释（同韩文名）
          → 该行 .skl 路径的 [name] <表号::字符串键>
          → string.lst 表号对应的 .chn.str（GBK）里查到的中文名

        结果缓存在实例上，首次约 1 秒。
        """
        if hasattr(self, '_skill_cn_map'):
            return self._skill_cn_map
        import re
        # 小写路径索引（PVF 内路径大小写不统一）
        paths = {e.path.lower(): e.path for e in self.entries}
        # string.lst 表号 -> 字符串表文件
        tables = {}
        try:
            sl = self.read_text('string.lst', 'cp949')
            for line in sl.splitlines():
                m = re.match(r'^(\d+)\s+`([^`]+)`', line)
                if m:
                    tables[int(m.group(1))] = m.group(2)
        except Exception:
            pass
        cache: dict[int, dict[str, str]] = {}

        def getstr(tbl: int, key: str) -> str | None:
            if tbl not in cache:
                f = tables.get(tbl, '')
                cache[tbl] = {}
                real = paths.get(f.lower())
                if real:
                    try:
                        raw = self.read_bytes(real)
                        enc = 'gbk' if '.chn.str' in f.lower() else 'cp949'
                        for line in raw.decode(enc, 'replace').splitlines():
                            if '>' in line:
                                k, v = line.split('>', 1)
                                cache[tbl][k.strip()] = v.strip()
                    except Exception:
                        pass
            return cache[tbl].get(key)

        mapping: dict[str, str] = {}
        job_lsts = [e.path for e in self.entries
                    if e.path.startswith('skill/') and e.path.endswith('skill.lst')
                    and not e.path.endswith('list.lst')]
        for jf in job_lsts:
            try:
                txt = self.read_bytes(jf).decode('cp949', 'replace')
            except Exception:
                continue
            for line in txt.splitlines():
                m = re.match(r'^\d+\s+`([^`]+)`\s*(?://\s*(.*))?$', line.strip())
                if not m:
                    continue
                skl, kor = m.group(1), (m.group(2) or '').strip()
                real = paths.get(('skill/' + skl).lower())
                if not real or not kor:
                    continue
                try:
                    st = self.read_bytes(real).decode('cp949', 'replace')
                except Exception:
                    continue
                nm = re.search(r'\[name\]\s*<\s*(\d+)::([^>]+)>', st)
                if nm:
                    cn = getstr(int(nm.group(1)), nm.group(2))
                    if cn:
                        mapping.setdefault(kor, cn)
        self._skill_cn_map = mapping
        return mapping

    # 文本类扩展名：内容搜索默认只搜这些，避免遍历 22 万个二进制块（慢）
    TEXT_EXTS = {'.etc', '.lst', '.txt', '.tbl', '.str', '.nut', '.cfg', '.ini',
                 '.chn', '.kor', '.jpn', '.def', '.xml', '.list', '.log'}

    def search_content(self, keyword: str, prefix: str = '', limit: int = 100,
                       encoding: str = 'cp949', text_only: bool = True) -> list[str]:
        """在文件内容里搜索关键字（pvfUtility 强项）。返回匹配的文件路径。

        text_only=True（默认）只搜文本类文件（约 363 个，<1 秒），
        设 False 才遍历全部 224573 个文件（约 19 秒）。
        """
        kw = keyword.encode('utf-8')
        kw2 = keyword.encode(encoding, 'replace')
        results = []
        candidates = []
        for e in self.entries:
            if prefix and not e.path.startswith(prefix):
                continue
            if text_only:
                dot = e.path.rfind('.')
                if dot < 0 or e.path[dot:].lower() not in self.TEXT_EXTS:
                    continue
            candidates.append(e)
        for e in candidates:
            raw = self.read_bytes(e.path)
            if kw in raw or kw2 in raw:
                results.append(e.path)
                if len(results) >= limit:
                    break
        return results

    def replace_bytes(self, path: str, old: bytes, new: bytes, expected_count: int = 1) -> int:
        """定点字节替换：要求 old 出现次数精确等于 expected_count，且新旧等长。"""
        if len(old) != len(new):
            raise ValueError('新旧字节长度必须一致（保持文件长度不变）')
        plain = bytearray(self.read_bytes(path))
        n = bytes(plain).count(old)
        if n != expected_count:
            raise ValueError(f'期望 {old!r} 出现 {expected_count} 次，实际 {n} 次')
        plain = plain.replace(old, new)
        self._stage(path, bytes(plain))
        return n

    def write_bytes(self, path: str, plain: bytes) -> None:
        """整文件替换，支持长度变化（PVF 本身不要求等长，pvfUtility 也能增删内容）。

        等长：原位置替换；变长：save 时把新数据追加到 PVF 末尾，
        并更新该条目的 fileLen / fileCrc32 / relOff（其他文件偏移不变）。
        """
        e = self.entry(path)
        if not e:
            raise KeyError(path)
        self._stage(path, plain)

    def _stage(self, path: str, plain: bytes) -> None:
        new_crc = zlib.crc32(plain) & M
        self._dirty_entries[path] = (plain, new_crc)
        # 同步更新目录树明文里的 fileLen / fileCrc32（后续 save 时统一加密写回）
        e = self.entry(path)
        struct.pack_into('<I', self.tree_plain, e.crc_offset, new_crc)
        struct.pack_into('<i', self.tree_plain, e.crc_offset - 4, len(plain))

    def save(self, dst: str | Path) -> Path:
        """定点写回：只改改动文件的数据块 + 重新加密目录树，其他文件字节不动。

        等长的文件在原位置替换；变长的文件追加到末尾（4字节对齐），
        并更新其目录树条目的 relOff 指向新位置。头部与文件数不变。
        """
        out = bytearray(self.data)
        # 追加区从原数据区末尾开始
        append_off = len(out) - self.data_start

        for path, (plain, new_crc) in self._dirty_entries.items():
            e = self.entry(path)
            pad = (len(plain) + 3) & ~3
            blk = bytearray(plain) + bytearray(pad - len(plain))
            encrypt_block(blk, new_crc)
            if len(plain) == e.file_len:
                # 等长：原位置替换
                pos = self.data_start + e.rel_off
                out[pos:pos + pad] = blk
            else:
                # 变长：追加到末尾，更新 relOff 指向新块
                pos = self.data_start + append_off
                out.extend(blk)
                struct.pack_into('<i', self.tree_plain, e.crc_offset + 4, append_off)
                append_off += pad

        # 重新加密目录树（key 仍是原 dir_crc，头部不变）
        tree_enc = bytearray(self.tree_plain)
        encrypt_block(tree_enc, self.header.dir_crc)
        out[self.header.tree_offset:self.header.tree_offset + self.header.dir_len] = tree_enc

        dst = Path(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(out)
        return dst

    def diff_summary(self, other: str | Path) -> dict:
        """与另一份 PVF 做字节差异摘要（用于验证定点修改）。"""
        b = Path(other).read_bytes()
        a = bytes(self.data)
        if len(a) != len(b):
            return {'same_size': False, 'size_a': len(a), 'size_b': len(b)}
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        ranges = []
        if diff:
            s = p = diff[0]
            for i in diff[1:]:
                if i > p + 1:
                    ranges.append((s, p)); s = i
                p = i
            ranges.append((s, p))
        return {
            'same_size': True,
            'size': len(a),
            'diff_bytes': len(diff),
            'ranges': [(hex(s), hex(e), e - s + 1) for s, e in ranges],
        }
