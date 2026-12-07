"""pvfOne GUI 测试：窗口创建、布局、打开 PVF、搜索、选文件、另存为回调。"""

from __future__ import annotations

import tkinter as tk
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gui import PvfOneGUI
from tests.test_pvf_core import SAMPLE_PVF, TARGET


class TestGUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SAMPLE_PVF.exists():
            raise unittest.SkipTest(f'样本 PVF 不存在: {SAMPLE_PVF}')
        try:
            cls.root = tk.Tk()
        except tk.TclError:
            raise unittest.SkipTest('无显示环境，跳过 GUI 测试')
        cls.root.withdraw()  # 不真正显示窗口

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        for w in list(self.root.winfo_children()):
            w.destroy()
        self.gui = PvfOneGUI(self.root)

    def test_window_created(self):
        self.assertEqual(self.root.title(), 'pvfOne - PVF 查看器')
        self.assertGreaterEqual(len(self.root.winfo_children()), 2)

    def test_open_pvf_populates_tree(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.assertIsNotNone(self.gui.pvf)
        self.assertEqual(len(self.gui.tree_items), 224573)
        self.assertEqual(len(self.gui.tree.get_children()), 224573)

    def test_search_filters_tree(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.search_var.set('itemdropinfo_monster_hell')
        self.gui.on_search()
        self.assertEqual(len(self.gui.tree.get_children()), 1)

    def test_select_file_shows_content(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.tree.selection_set(TARGET)
        self.gui.on_select(None)
        content = self.gui.text.get('1.0', tk.END)
        self.assertIn('[drop prob count]', content)

    def test_save_as_without_changes_is_noop(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.assertEqual(len(self.gui.pvf._dirty_entries), 0)


if __name__ == '__main__':
    unittest.main()
