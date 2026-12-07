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
"""

from __future__ import annotations

import argparse
import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from pvf_core import PVFFile

_state = {'pvf': None, 'path': None}


def _json(obj, status=200):
    return json.dumps(obj, ensure_ascii=False).encode('utf-8'), status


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

        if path == '/api/status':
            p = _state['pvf']
            return self._send({
                'opened': p is not None,
                'path': _state['path'],
                'files': len(p.entries) if p else 0,
                'pending': len(p._dirty_entries) if p else 0,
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
            enc = q.get('encoding', ['cp949'])[0]
            try:
                raw = p.read_bytes(target)
                if b64:
                    return self._send({'path': target, 'size': len(raw),
                                       'base64': base64.b64encode(raw).decode('ascii')})
                return self._send({'path': target, 'size': len(raw),
                                   'content': raw.decode(enc, 'replace')})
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
            try:
                _state['pvf'] = PVFFile(target)
                _state['path'] = target
                return self._send({'opened': True, 'path': target,
                                   'files': len(_state['pvf'].entries)})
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
                return self._send({'ok': True, 'replaced': n})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        if path == '/api/write':
            target = b.get('path', '')
            content = b.get('content', '')
            enc = b.get('encoding', 'cp949')
            try:
                p.write_bytes(target, content.encode(enc))
                return self._send({'ok': True})
            except Exception as e:
                return self._send({'error': str(e)}, 400)

        if path == '/api/save':
            target = b.get('path', '')
            try:
                out = p.save(target)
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
