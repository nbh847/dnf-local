"""pvfOne 书签文件：与程序同目录的 Bookmark.xml（exe 在 dist/ 时就是 dist/Bookmark.xml）。

纯 XML 文本，用户可直接用记事本编辑，也可在 Web 界面的「书签管理器」里编辑。
结构：<Bookmarks> 下可嵌套 <Folder name="...">（分栏/目录）和
<Bookmark name="..." path="...">（path 为 PVF 内路径，如 etc/xxx.etc）。
"""

from __future__ import annotations

import sys
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

# 打包后跟随 exe 所在目录；源码运行时跟随 pvfOne/ 目录
BOOKMARK_DIR = (Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False)
                else Path(__file__).resolve().parent)
BOOKMARK_FILE = BOOKMARK_DIR / 'Bookmark.xml'
BOOKMARK_LOCK = threading.Lock()

DEFAULT_XML = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- pvfOne 书签：可直接编辑本文件，或在软件「书签管理器」里编辑。
     Folder = 分栏/目录（可嵌套），Bookmark = 书签，path = PVF 内文件路径。 -->
<Bookmarks>
</Bookmarks>
'''


def ensure_bookmark_file() -> Path:
    """文件不存在时创建一份带说明的空书签文件。"""
    BOOKMARK_DIR.mkdir(parents=True, exist_ok=True)
    if not BOOKMARK_FILE.exists():
        BOOKMARK_FILE.write_text(DEFAULT_XML, encoding='utf-8')
    return BOOKMARK_FILE


def read_bookmarks_text() -> str:
    ensure_bookmark_file()
    return BOOKMARK_FILE.read_text(encoding='utf-8')


def validate_bookmarks_xml(text: str) -> None:
    """写入前校验：XML 语法正确且结构符合 pvfOne 书签格式。"""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise ValueError(f'XML 语法错误: {e}') from e
    if root.tag != 'Bookmarks':
        raise ValueError(f'根节点应为 Bookmarks，实际为 {root.tag}')

    def check(node: ET.Element) -> None:
        for child in node:
            if child.tag == 'Folder':
                if not (child.get('name') or '').strip():
                    raise ValueError('Folder 缺少 name 属性')
                check(child)
            elif child.tag == 'Bookmark':
                if not (child.get('name') or '').strip():
                    raise ValueError('Bookmark 缺少 name 属性')
                if not (child.get('path') or '').strip():
                    raise ValueError(f"书签「{child.get('name')}」缺少 path 属性")
            else:
                raise ValueError(f'未知标签: {child.tag}')

    check(root)


def write_bookmarks_text(text: str) -> Path:
    validate_bookmarks_xml(text)
    with BOOKMARK_LOCK:
        ensure_bookmark_file()
        BOOKMARK_FILE.write_text(text, encoding='utf-8')
    return BOOKMARK_FILE


def open_bookmarks_file() -> Path:
    """用系统默认编辑器打开书签文件（Windows）。"""
    path = ensure_bookmark_file()
    import os
    os.startfile(str(path))  # noqa: S606 - 打开本地书签文件供用户编辑
    return path
