"""pvfOne HTTP API：供 AI agent 通过本地 HTTP 操作 PVF。

启动：python api.py [--port 27100]
端点（全部 JSON）：
  GET  /api/status                    当前状态
  POST /api/open          {path}      打开 PVF
  GET  /api/files?prefix=&limit=      文件列表
  GET  /api/search?keyword=&limit=    搜索文件
  GET  /api/file?path=                读取文件（base64 或文本）
  POST /api/replace       {path,old,new,encoding}  定点字节替换
  POST /api/write         {path,content,encoding}  整文件等长替换
  POST /api/save          {path}      定点保存为新 PVF
  GET  /api/diff?path=                与目标文件做字节差异摘要
  GET  /api/bookmarks                 读取书签文件（与 pvfOne 同目录的 Bookmark.xml）
  POST /api/bookmarks     {xml}       保存书签文件
  POST /api/bookmarks/open            用系统默认编辑器打开书签文件
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from pvf_core import PVFFile
from bookmarks import (BOOKMARK_FILE, open_bookmarks_file, read_bookmarks_text,
                       validate_bookmarks_xml, write_bookmarks_text)

# dirty_paths：本次 PVF 打开期间被编辑、但尚未导出为 PVF 的文件路径（供前端标签页显示 *）
_state = {'pvf': None, 'path': None, 'dirty_paths': set()}

# 最近打开记录（存用户目录，exe 打包后 _MEIPASS 只读）
RECENT_DIR = Path.home() / '.pvfone'
RECENT_FILE = RECENT_DIR / 'recent.json'
RECENT_MAX = 12
_recent_lock = threading.Lock()


def load_recent() -> list[dict]:
    try:
        if RECENT_FILE.exists():
            data = json.loads(RECENT_FILE.read_text(encoding='utf-8'))
            return data if isinstance(data, list) else []
    except Exception:
        pass
    return []


def save_recent(items: list[dict]) -> None:
    try:
        RECENT_DIR.mkdir(parents=True, exist_ok=True)
        RECENT_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
    except Exception:
        pass


def add_recent(path: str) -> list[dict]:
    """记录最近打开，返回更新后的列表。去重，最新在前。"""
    with _recent_lock:
        items = load_recent()
        items = [x for x in items if x.get('path') != path]
        items.insert(0, {'path': path, 'name': Path(path).name, 'time': time.time()})
        items = items[:RECENT_MAX]
        save_recent(items)
        return items


def remove_recent(path: str) -> list[dict]:
    with _recent_lock:
        items = [x for x in load_recent() if x.get('path') != path]
        save_recent(items)
        return items


def _json(obj, status=200):
    return json.dumps(obj, ensure_ascii=False).encode('utf-8'), status


def detect_encoding(raw: bytes) -> str:
    """智能检测中/韩编码，返回实际编码名。"""
    sample = raw[:8192]
    try:
        gbk = sample.decode('gbk')
    except UnicodeDecodeError:
        return 'cp949'
    try:
        kor = sample.decode('cp949')
    except UnicodeDecodeError:
        return 'gbk'
    cjk = lambda s: sum(1 for c in s if '\u4e00' <= c <= '\u9fff')
    hangul = sum(1 for c in kor if '\uac00' <= c <= '\ud7af')
    if hangul > 0 and cjk(gbk) <= hangul:
        return 'cp949'
    return 'gbk' if cjk(gbk) > 0 else 'cp949'


def decode_bytes(raw: bytes, enc: str) -> str:
    """按编码解码；enc='auto' 时智能检测中/韩编码。"""
    if enc != 'auto':
        return raw.decode(enc, 'replace')
    return raw.decode(detect_encoding(raw), 'replace')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print('[api]', self.address_string(), fmt % args)

    def _send(self, obj, status=200):
        body, code = _json(obj, status)
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        # CORS 预检：Web UI 前端（about:blank）跨域调用本地 API
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def _body(self) -> dict:
        n = int(self.headers.get('Content-Length', 0))
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode('utf-8'))
        except Exception:
            return {}

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        path = u.path

        if path == '/api/recent':
            return self._send({'items': load_recent()})

        if path == '/api/bookmarks':
            try:
                xml = read_bookmarks_text()
            except Exception as e:
                return self._send({'error': f'读取书签文件失败: {e}'}, 400)
            result = {'path': str(BOOKMARK_FILE), 'xml': xml}
            try:
                validate_bookmarks_xml(xml)
            except ValueError as e:
                result['xml_error'] = str(e)  # 用户手改坏时提示，但原文照样返回
            return self._send(result)

        if path == '/api/status':
            p = _state['pvf']
            return self._send({
                'opened': p is not None,
                'path': _state['path'],
                'files': len(p.entries) if p else 0,
                'pending': len(p._dirty_entries) if p else 0,
                'dirty_paths': sorted(_state['dirty_paths']),
            })

        p = _state['pvf']
        if not p:
            return self._send({'error': '未打开 PVF，请先 POST /api/open'}, 400)

        if path == '/api/files':
            prefix = q.get('prefix', [''])[0]
            limit = int(q.get('limit', ['0'])[0])
            return self._send({'files': p.list_files(prefix, limit)})

        if path == '/api/search':
            kw = q.get('keyword', [''])[0]
            limit = int(q.get('limit', ['100'])[0])
            return self._send({'files': p.search(kw, limit)})

        if path == '/api/search-content':
            kw = q.get('keyword', [''])[0]
            prefix = q.get('prefix', [''])[0]
            limit = int(q.get('limit', ['100'])[0])
            text_only = q.get('text_only', ['1'])[0] != '0'
            try:
                return self._send({'files': p.search_content(kw, prefix, limit, text_only=text_only)})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        if path == '/api/file':
            target = q.get('path', [''])[0]
            b64 = q.get('base64', ['0'])[0] == '1'
            enc = q.get('encoding', ['auto'])[0]
            max_bytes = int(q.get('max_bytes', ['0'])[0])  # 0 = 不截断
            try:
                raw = p.read_bytes(target)
                truncated = max_bytes > 0 and len(raw) > max_bytes
                shown = raw[:max_bytes] if truncated else raw
                if b64:
                    return self._send({'path': target, 'size': len(raw), 'truncated': truncated,
                                       'base64': base64.b64encode(shown).decode('ascii')})
                result = {'path': target, 'size': len(raw), 'truncated': truncated,
                          'content': decode_bytes(shown, enc),
                          'encoding_used': detect_encoding(shown) if enc == 'auto' else enc}
                # skillname*.lst：附韩文名→中文名映射，前端在原文旁显示中文（不替代韩文）
                name = target.rsplit('/', 1)[-1].lower()
                if name.startswith('skillname') and name.endswith('.lst'):
                    try:
                        import re
                        full_map = p.skill_cn_map()
                        content = result['content']
                        cn_map = {}
                        for line in content.splitlines():
                            m = re.match(r'`(.+?)`', line.strip())
                            if m and m.group(1) in full_map:
                                cn_map[m.group(1)] = full_map[m.group(1)]
                        result['cn_map'] = cn_map
                    except Exception:
                        pass
                # 脚本文件里的 <表号::键> 字符串引用 → 中文显示（pvfUtility 的 → 效果）
                try:
                    result['ref_map'] = p.string_ref_map(result['content'])
                except Exception:
                    pass
                return self._send(result)
            except Exception as e:
                return self._send({'error': str(e)}, 404)

        if path == '/api/diff':
            other = q.get('path', [''])[0]
            try:
                return self._send(p.diff_summary(other))
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        return self._send({'error': '未知端点'}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        path = u.path
        b = self._body()

        if path == '/api/open':
            target = b.get('path', '')
            if not target:
                return self._send({'error': '路径不能为空'}, 400)
            if not os.path.isfile(target):
                return self._send({'error': f'文件不存在: {target}'}, 404)
            try:
                new_pvf = PVFFile(target)
            except Exception as e:
                return self._send({'error': f'打开失败: {e}'}, 400)
            _state['pvf'] = new_pvf
            _state['path'] = target
            _state['dirty_paths'] = set()  # 新 PVF 会话，清除上一会话的编辑标记
            recent = add_recent(target)
            return self._send({'opened': True, 'path': target,
                               'files': len(new_pvf.entries), 'recent': recent})

        if path == '/api/recent/clear':
            with _recent_lock:
                save_recent([])
            return self._send({'ok': True})

        if path == '/api/bookmarks':
            try:
                written = write_bookmarks_text(b.get('xml', ''))
                return self._send({'ok': True, 'path': str(written)})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        if path == '/api/bookmarks/open':
            try:
                opened = open_bookmarks_file()
                return self._send({'ok': True, 'path': str(opened)})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        p = _state['pvf']
        if not p:
            return self._send({'error': '未打开 PVF'}, 400)

        if path == '/api/replace':
            target = b.get('path', '')
            old = b.get('old', '')
            new = b.get('new', '')
            enc = b.get('encoding', 'ascii')
            count = int(b.get('count', 1))
            try:
                n = p.replace_bytes(target, old.encode(enc), new.encode(enc), count)
                _state['dirty_paths'].add(target)
                return self._send({'ok': True, 'replaced': n})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        if path == '/api/write':
            target = b.get('path', '')
            content = b.get('content', '')
            enc = b.get('encoding', 'gbk')
            try:
                p.write_bytes(target, content.encode(enc))
                _state['dirty_paths'].add(target)
                return self._send({'ok': True})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        if path == '/api/save':
            target = b.get('path', '')
            try:
                out = p.save(target)
                # 修改已导出到 PVF，清除标签页的 * 标记（_dirty_entries 保留，
                # 否则再次「另存为」会丢掉这次的修改）
                _state['dirty_paths'].clear()
                return self._send({'ok': True, 'saved': str(out)})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        return self._send({'error': '未知端点'}, 404)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=27100)
    ap.add_argument('--host', default='127.0.0.1')
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f'pvfOne API 监听 http://{args.host}:{args.port}')
    srv.serve_forever()


if __name__ == '__main__':
    main()
