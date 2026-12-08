"""pvfOne GUI 测试：层级树、懒加载、中文名、搜索、HEX、导出、内容查看。"""

from __future__ import annotations

import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gui import PvfOneGUI, FOLDER_ICON, FILE_ICON
from dir_names import dir_display, file_display, ext_color, DIR_NAMES
from tests.test_pvf_core import SAMPLE_PVF, TARGET


class TestDirNames(unittest.TestCase):
    def test_known_dir_depth0(self):
        # 说明要具体解释职责，不是笼统标签
        self.assertEqual(dir_display('equipment', 0), 'equipment · 装备 · 武器防装属性与装扮')
        self.assertEqual(dir_display('etc', 0), 'etc · 杂项配置 · 掉落概率/难度等玩法参数')
        self.assertEqual(dir_display('character', 0), 'character · 角色 · 职业基础参数与技能树')

    def test_known_subdir(self):
        self.assertEqual(dir_display('weapon', 1), 'weapon · 武器 · 按武器类型分类')
        self.assertEqual(dir_display('animation', 1), 'animation · 动画 · 序列帧动画数据')

    def test_unknown_dir(self):
        self.assertEqual(dir_display('xyzunknown', 0), 'xyzunknown')

    def test_file_display_exact(self):
        self.assertEqual(file_display('etc/itemdropinfo_monster_hell.etc'),
                         'itemdropinfo_monster_hell.etc · 深渊怪物掉落概率表')
        self.assertEqual(file_display('equipment/equipment.lst'),
                         'equipment.lst · 装备注册表 · 装备名到 ID 的映射')

    def test_file_display_ext(self):
        self.assertEqual(file_display('some/random.equ'), 'random.equ · 装备定义 · 属性/等级/外观')
        self.assertEqual(file_display('some/random.skl'), 'random.skl · 技能脚本 · 技能效果与等级参数')
        self.assertEqual(file_display('some/unknown.zzz'), 'unknown.zzz')

    def test_ext_color(self):
        self.assertEqual(ext_color('a.equ'), '#1a6fb0')
        self.assertEqual(ext_color('a.unknown'), '#333333')


class TestGUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SAMPLE_PVF.exists():
            raise unittest.SkipTest(f'样本 PVF 不存在: {SAMPLE_PVF}')
        try:
            cls.root = tk.Tk()
        except tk.TclError:
            raise unittest.SkipTest('无显示环境，跳过 GUI 测试')
        cls.root.withdraw()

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

    def test_hierarchical_tree_roots(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.assertIsNotNone(self.gui.pvf)
        roots = self.gui.tree.get_children()
        # 顶层节点数量有限（目录 + 根文件，不是 22 万）
        self.assertLess(len(roots), 100)
        dirs = [r for r in roots if str(r).startswith('dir:')]
        self.assertGreater(len(dirs), 10)
        # 中文显示名
        texts = [self.gui.tree.item(r, 'text') for r in roots]
        self.assertTrue(any('装备' in t for t in texts))
        self.assertTrue(any('杂项' in t for t in texts))

    def test_root_files_not_shown_as_dirs(self):
        """根 .lst 文件不应被误显示成目录。"""
        self.gui.open_pvf(str(SAMPLE_PVF))
        roots = self.gui.tree.get_children()
        # 'itemname.lst' 是独立文件，不应有 dir: 前缀
        self.assertNotIn('dir:itemname.lst', roots)
        self.assertIn('itemname.lst', roots)
        desc = self.gui.tree.item('itemname.lst', 'values')[0]
        self.assertNotIn('目录', desc)

    def test_lazy_load_children(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        iid = 'dir:etc'
        self.assertIn(iid, self.gui.tree.get_children())
        # 展开后才有子节点
        self.assertEqual(len(self.gui.tree.get_children(iid)), 0)
        self.gui.tree.focus(iid)
        self.gui.on_tree_open(None)
        kids = self.gui.tree.get_children(iid)
        self.assertGreater(len(kids), 0)
        # 包含子目录和文件
        kid_texts = [self.gui.tree.item(k, 'text') for k in kids]
        self.assertTrue(any(FOLDER_ICON in t for t in kid_texts))
        self.assertTrue(any(FILE_ICON in t for t in kid_texts))

    def test_search_flat_results(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.search_var.set('itemdropinfo_monster_hell')
        self.gui.on_search()
        kids = self.gui.tree.get_children()
        self.assertEqual(len(kids), 1)
        self.assertEqual(kids[0], TARGET)

    def test_clear_search_restores_tree(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.search_var.set('itemdropinfo_monster_hell')
        self.gui.on_search()
        self.gui.on_clear_search()
        roots = self.gui.tree.get_children()
        self.assertGreater(len([r for r in roots if str(r).startswith('dir:')]), 10)

    def _select_target(self):
        """搜索让目标文件进入树，再选中。"""
        self.gui.search_var.set('itemdropinfo_monster_hell')
        self.gui.on_search()
        self.gui.tree.selection_set(TARGET)

    def test_select_file_shows_content(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self._select_target()
        self.gui.on_select(None)
        content = self.gui.text.get('1.0', tk.END)
        self.assertIn('[drop prob count]', content)
        self.assertIn('字节', self.gui.info_bar.cget('text'))

    def test_hex_view(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self._select_target()
        self.gui._set_view(True)
        content = self.gui.text.get('1.0', tk.END)
        self.assertIn('00000000', content)  # HEX 偏移
        self.assertIn('44', content)  # 'D' 的十六进制
        self.gui._set_view(False)

    def test_export_file(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self._select_target()
        with patch('gui.filedialog.asksaveasfilename', return_value=None):
            self.gui.on_export_file()  # 取消不报错

    def test_search_content_button(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.search_var.set('924300')
        self.gui.on_search_content()
        kids = self.gui.tree.get_children()
        self.assertIn(TARGET, kids)

    def test_export_dir_cancel(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.tree.selection_set('dir:etc')
        with patch('gui.filedialog.askdirectory', return_value=None):
            self.gui.on_export_dir()  # 取消不报错

    def test_type_filter(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.gui.type_var.set('.etc')
        self.gui.on_type_filter()
        kids = self.gui.tree.get_children()
        self.assertGreater(len(kids), 0)
        self.assertTrue(all(k.endswith('.etc') for k in kids))

    def test_copy_path(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self._select_target()
        self.gui.on_copy_path()
        self.assertEqual(self.gui.root.clipboard_get(), TARGET)

    def test_save_as_without_changes_is_noop(self):
        self.gui.open_pvf(str(SAMPLE_PVF))
        self.assertEqual(len(self.gui.pvf._dirty_entries), 0)


if __name__ == '__main__':
    unittest.main()
