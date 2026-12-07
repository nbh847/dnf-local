"""pvfOne CLI 测试：全部子命令真实运行验证。"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cli
from tests.test_pvf_core import SAMPLE_PVF, TARGET


class TestCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SAMPLE_PVF.exists():
            raise unittest.SkipTest(f'样本 PVF 不存在: {SAMPLE_PVF}')
        cls.pvf = str(SAMPLE_PVF)

    def invoke(self, *args):
        """在进程内调用 CLI 子命令，捕获 stdout。"""
        argv = ['pvfOne', *args]
        old = sys.argv
        sys.argv = argv
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                cli.main()
        finally:
            sys.argv = old
        return buf.getvalue()

    def test_info(self):
        out = self.invoke('info', self.pvf)
        self.assertIn('13ff9a94-0204-0410-845a-ceeffe637190', out)
        self.assertIn('224573', out)
        self.assertIn('0x110b3c0', out)

    def test_list(self):
        out = self.invoke('list', self.pvf, '--prefix', 'etc/', '--limit', '5')
        lines = [l for l in out.splitlines() if l.strip()]
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(l.startswith('etc/') for l in lines))

    def test_search(self):
        out = self.invoke('search', self.pvf, 'itemdropinfo_monster_hell')
        self.assertIn(TARGET, out)

    def test_search_content(self):
        out = self.invoke('search-content', self.pvf, '924300', '--prefix', 'etc/')
        self.assertIn(TARGET, out)

    def test_read(self):
        out = self.invoke('read', self.pvf, TARGET)
        self.assertIn('[drop prob count]', out)
        self.assertIn('924300', out)

    def test_read_base64(self):
        import base64
        out = self.invoke('read', self.pvf, TARGET, '--base64').strip()
        raw = base64.b64decode(out)
        self.assertEqual(len(raw), 1733)

    def test_replace(self):
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / 'out.pvf')
            msg = self.invoke('replace', self.pvf, TARGET, '924300', '500000', '--out', out)
            self.assertIn('替换', msg)
            self.assertTrue(Path(out).exists())
            self.assertEqual(Path(out).stat().st_size, SAMPLE_PVF.stat().st_size)

    def test_patch_probability(self):
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / 'out.pvf')
            msg = self.invoke('patch-probability', self.pvf, '--out', out)
            self.assertIn('概率提升版已生成', msg)
            # 用核心库读回验证
            from pvf_core import PVFFile
            txt = PVFFile(out).read_text(TARGET)
            self.assertIn('500000', txt)
            self.assertNotIn('924300', txt)

    def test_diff(self):
        out = self.invoke('diff', self.pvf, self.pvf)
        d = json.loads(out)
        self.assertTrue(d['same_size'])
        self.assertEqual(d['diff_bytes'], 0)

    def test_subprocess_entry(self):
        """验证独立进程入口（打包后等价形态）。"""
        r = subprocess.run(
            [sys.executable, '-B', str(Path(__file__).resolve().parents[1] / 'cli.py'),
             'search', self.pvf, 'itemdropinfo_monster_hell'],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0)
        self.assertIn(TARGET, r.stdout)


if __name__ == '__main__':
    unittest.main()
