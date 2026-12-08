"""pvfOne 核心库测试（unittest）。

针对 docs/research/13-PVF加解密机制.md 的实证结论：
- 加解密可逆（往返一致）
- 头字段与目录树解析正确
- 定点修改只产生最小字节差异、大小不变、数值生效

运行：python -m unittest discover -s pvfOne/tests -v
"""

from __future__ import annotations

import os
import struct
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pvf_core import PVFFile, decrypt_block, encrypt_block, ror, rol, M

# 测试用 PVF：项目内领主粉版（已知结构，188 MB）
SAMPLE_PVF = Path(__file__).resolve().parents[2] / 'S2A3单机版' / 'pvf-backup' / \
    '加领主粉和对应特效，掉率调高' / 'S2A3-Modified' / 'Script.pvf'
TARGET = 'etc/itemdropinfo_monster_hell.etc'


class TestCryptoPrimitives(unittest.TestCase):
    def test_ror_rol_roundtrip(self):
        for v in [0, 1, 0xffffffff, 0x12345678, 0x81A79011]:
            for n in [1, 6, 16, 26, 31]:
                self.assertEqual(rol(ror(v, n), n), v)

    def test_block_roundtrip(self):
        data = bytes(range(256)) * 2  # 512 字节，4 对齐
        buf = bytearray(data)
        decrypt_block(buf, 0xDEADBEEF)
        self.assertNotEqual(bytes(buf), data)
        encrypt_block(buf, 0xDEADBEEF)
        self.assertEqual(bytes(buf), data)

    def test_block_crc_matters(self):
        data = bytearray(b'hello pvf one' * 4)
        a, b = bytearray(data), bytearray(data)
        decrypt_block(a, 0x11111111)
        decrypt_block(b, 0x22222222)
        self.assertNotEqual(bytes(a), bytes(b))


class TestPVFFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SAMPLE_PVF.exists():
            raise unittest.SkipTest(f'样本 PVF 不存在: {SAMPLE_PVF}')
        cls.pvf = PVFFile(SAMPLE_PVF)

    def test_header_parsed(self):
        h = self.pvf.header
        self.assertEqual(h.uuid_len, 36)
        self.assertEqual(h.uuid, '13ff9a94-0204-0410-845a-ceeffe637190')
        self.assertEqual(h.dir_len, 17871752)
        self.assertEqual(h.dir_crc, 0xb46145ad)
        self.assertEqual(h.file_count, 224573)
        self.assertEqual(h.tree_offset, 56)

    def test_tree_parsed(self):
        self.assertEqual(len(self.pvf.entries), 224573)
        self.assertIsNotNone(self.pvf.entry(TARGET))
        e = self.pvf.entry(TARGET)
        self.assertEqual(e.file_len, 1733)
        self.assertEqual(e.file_crc, 0xc91a9bcf)
        self.assertEqual(e.rel_off, 135693600)

    def test_search(self):
        res = self.pvf.search('itemdropinfo_monster_hell')
        self.assertIn(TARGET, res)

    def test_read_text(self):
        txt = self.pvf.read_text(TARGET)
        self.assertIn('[drop prob count]', txt)
        self.assertIn('924300', txt)

    def test_string_ref_map(self):
        # <表::键> 引用解析为中文（pvfUtility 的 → 效果）
        txt = self.pvf.read_text('character/gunner/atgunner.chr', 'gbk')
        m = self.pvf.string_ref_map(txt)
        self.assertEqual(m.get('<0::growtype_name_25>'), '神枪手')
        self.assertEqual(m.get('<0::growtype_name_30>'), '漫游枪手')

    def test_skill_cn_map(self):
        # 韩文技能名 → 中文名映射链（skillname*.lst 用）
        m = self.pvf.skill_cn_map()
        self.assertGreater(len(m), 500)
        self.assertEqual(m.get('가드'), '格挡')
        self.assertEqual(m.get('고어 크로스'), '十字斩')

    def test_search_content(self):
        # 搜唯一数字串，应精确命中目标文件
        res = self.pvf.search_content('924300', prefix='etc/', limit=10)
        self.assertIn(TARGET, res)

    def test_replace_and_save(self):
        p = PVFFile(SAMPLE_PVF)
        p.replace_bytes(TARGET, b'924300', b'500000')
        self.assertIn('500000', p.read_text(TARGET))
        self.assertNotIn('924300', p.read_text(TARGET))
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'out.pvf'
            p.save(out)
            self.assertEqual(out.stat().st_size, SAMPLE_PVF.stat().st_size)
            # 重新打开验证持久化
            q = PVFFile(out)
            self.assertIn('500000', q.read_text(TARGET))
            self.assertNotIn('924300', q.read_text(TARGET))
            # 字节差异应只包含目录树 CRC 字段与目标文件块
            summary = q.diff_summary(SAMPLE_PVF)
            self.assertTrue(summary['same_size'])
            self.assertLess(summary['diff_bytes'], 2000)

    def test_variable_length_write(self):
        # PVF 不要求等长：可增删内容，save 时追加块并更新条目
        p = PVFFile(SAMPLE_PVF)
        orig = p.read_bytes(TARGET)
        longer = b'// added line\r\n' + orig
        p.write_bytes(TARGET, longer)
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'long.pvf'
            p.save(out)
            self.assertGreater(out.stat().st_size, SAMPLE_PVF.stat().st_size)
            q = PVFFile(out)
            self.assertEqual(q.read_bytes(TARGET), longer)
            # 缩短回原样
            q.write_bytes(TARGET, orig)
            short = Path(td) / 'short.pvf'
            q.save(short)
            self.assertEqual(PVFFile(short).read_bytes(TARGET), orig)
            # 其他文件不受影响
            other = 'equipment/equipment.lst'
            self.assertEqual(PVFFile(short).read_bytes(other), PVFFile(SAMPLE_PVF).read_bytes(other))

    def test_replace_count_guard(self):
        p = PVFFile(SAMPLE_PVF)
        with self.assertRaises(ValueError):
            p.replace_bytes(TARGET, b'924300', b'500000', expected_count=2)
        with self.assertRaises(ValueError):
            p.replace_bytes(TARGET, b'9243000', b'500000')  # 长度不等


if __name__ == '__main__':
    unittest.main()
