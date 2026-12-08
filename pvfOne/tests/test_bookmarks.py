"""书签文件测试：Bookmark.xml 创建、校验、读写（备份并恢复用户真实文件）。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bookmarks


class TestBookmarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = bookmarks.BOOKMARK_FILE
        cls._backup = p.read_bytes() if p.exists() else None

    @classmethod
    def tearDownClass(cls):
        p = bookmarks.BOOKMARK_FILE
        if cls._backup is None:
            if p.exists():
                p.unlink()
        else:
            p.write_bytes(cls._backup)

    def setUp(self):
        bookmarks.BOOKMARK_FILE.unlink(missing_ok=True)

    def test_file_beside_program(self):
        # 用户要求：书签文件跟 pvfOne 程序放同一个目录（源码运行时是 pvfOne/）
        self.assertEqual(bookmarks.BOOKMARK_FILE.name, 'Bookmark.xml')
        self.assertEqual(bookmarks.BOOKMARK_FILE.parent, bookmarks.BOOKMARK_DIR)
        self.assertEqual(bookmarks.BOOKMARK_DIR.name, 'pvfOne')

    def test_default_file_created(self):
        text = bookmarks.read_bookmarks_text()
        self.assertIn('<Bookmarks>', text)
        bookmarks.validate_bookmarks_xml(text)
        self.assertTrue(bookmarks.BOOKMARK_FILE.exists())

    def test_write_read_roundtrip(self):
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<Bookmarks>\n'
               '  <Folder name="掉落文件">\n'
               '    <Bookmark name="深渊掉落" path="etc/itemdropinfo_monster_hell.etc" />\n'
               '  </Folder>\n'
               '</Bookmarks>\n')
        bookmarks.write_bookmarks_text(xml)
        self.assertEqual(bookmarks.read_bookmarks_text(), xml)
        self.assertEqual(bookmarks.BOOKMARK_FILE.read_text(encoding='utf-8'), xml)

    def test_reject_broken_xml(self):
        for bad in ['<Bookmarks>', '<Other />',
                    '<Bookmarks><Bookmark name="无路径" /></Bookmarks>',
                    '<Bookmarks><Bookmark path="etc/a.etc" /></Bookmarks>',
                    '<Bookmarks><Unknown name="x" /></Bookmarks>']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bookmarks.write_bookmarks_text(bad)


if __name__ == '__main__':
    unittest.main()
