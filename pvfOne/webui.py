"""pvfOne Web UI：pywebview 内嵌窗口 + 本地 HTTP API。

前端 web/index.html 通过 HTTP API 读 PVF，pywebview 提供原生文件对话框桥接。
"""

from __future__ import annotations

import base64
import socket
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import webview

from api import Handler

# 打包后资源在 sys._MEIPASS，源码运行时在模块同目录
BASE_DIR = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
WEB_DIR = BASE_DIR / 'web'


def free_port() -> int:
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


class ApiBridge:
    """暴露给前端 JS 的原生方法（文件对话框）。"""

    def _window(self):
        return webview.windows[0]

    def open_file(self):
        result = self._window().create_file_dialog(
            webview.OPEN_DIALOG,
            file_types=('PVF 文件 (*.pvf)', '所有文件 (*.*)'))
        return result[0] if result else None

    def save_file(self, default=''):
        result = self._window().create_file_dialog(
            webview.SAVE_DIALOG, default_filename=default,
            file_types=('PVF 文件 (*.pvf)',))
        return result if result else None

    def open_dir(self):
        result = self._window().create_file_dialog(webview.FOLDER_DIALOG)
        return result[0] if result else None

    def write_file(self, path, b64):
        Path(path).write_bytes(base64.b64decode(b64))
        return True

    def close(self):
        self._window().destroy()


def main(pvf_path: str | None = None):
    port = free_port()
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    html = (WEB_DIR / 'index.html').read_text(encoding='utf-8')
    html = html.replace('__PORT__', str(port))

    # 如带 PVF 路径参数，在启动窗口前先通过 API 打开（前端初始化时自动加载树）
    if pvf_path:
        import json
        import urllib.request
        req = urllib.request.Request(
            f'http://127.0.0.1:{port}/api/open', method='POST',
            data=json.dumps({'path': pvf_path}).encode('utf-8'),
            headers={'Content-Type': 'application/json'})
        try:
            urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:
            print(f'预打开 PVF 失败: {e}')

    bridge = ApiBridge()
    window = webview.create_window(
        'pvfOne - PVF 查看器', html=html,
        width=1440, height=900, min_size=(900, 600),
        background_color='#1e1e2e', js_api=bridge)
    webview.start()


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
