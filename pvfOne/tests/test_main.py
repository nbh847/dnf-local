"""pvfOne 统一入口分发测试。"""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main as entry
from tests.test_pvf_core import SAMPLE_PVF, TARGET


class TestMain(unittest.TestCase):
    def test_help(self):
        old = sys.argv
        sys.argv = ['pvfOne', '--help']
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                entry.main()
        finally:
            sys.argv = old
        out = buf.getvalue()
        self.assertIn('pvfOne.exe', out)
        self.assertIn('--api', out)

    def test_cli_dispatch(self):
        if not SAMPLE_PVF.exists():
            raise unittest.SkipTest('样本 PVF 不存在')
        old = sys.argv
        sys.argv = ['pvfOne', 'search', str(SAMPLE_PVF), 'itemdropinfo_monster_hell']
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                entry.main()
        finally:
            sys.argv = old
        self.assertIn(TARGET, buf.getvalue())


if __name__ == '__main__':
    unittest.main()
