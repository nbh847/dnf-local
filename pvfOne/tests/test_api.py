"""pvfOne HTTP API 测试：全部端点用真实 HTTP 请求验证。"""

from __future__ import annotations

import base64
import json
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import api
from tests.test_pvf_core import SAMPLE_PVF, TARGET


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SAMPLE_PVF.exists():
            raise unittest.SkipTest(f'样本 PVF 不存在: {SAMPLE_PVF}')
        # 备份用户真实「最近打开」记录，测试结束恢复，避免污染使用状态
        cls._recent_backup = api.RECENT_FILE.read_bytes() if api.RECENT_FILE.exists() else None
        cls.srv = ThreadingHTTPServer(('127.0.0.1', 0), api.Handler)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f'http://127.0.0.1:{cls.port}'
        # 每个测试前重置状态
        api._state['pvf'] = None
        api._state['path'] = None

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join(timeout=5)
        if cls._recent_backup is None:
            if api.RECENT_FILE.exists():
                api.RECENT_FILE.unlink()
        else:
            api.RECENT_DIR.mkdir(parents=True, exist_ok=True)
            api.RECENT_FILE.write_bytes(cls._recent_backup)

    def setUp(self):
        api._state['pvf'] = None
        api._state['path'] = None
        api._state['dirty_paths'] = set()

    def get(self, path):
        return json.loads(urllib.request.urlopen(self.base + path, timeout=30).read().decode('utf-8'))

    def post(self, path, obj):
        req = urllib.request.Request(
            self.base + path, method='POST',
            data=json.dumps(obj).encode('utf-8'),
            headers={'Content-Type': 'application/json'})
        return json.loads(urllib.request.urlopen(req, timeout=30).read().decode('utf-8'))

    def test_status_before_open(self):
        r = self.get('/api/status')
        self.assertFalse(r['opened'])
        self.assertEqual(r['files'], 0)

    def test_open(self):
        r = self.post('/api/open', {'path': str(SAMPLE_PVF)})
        self.assertTrue(r['opened'])
        self.assertEqual(r['files'], 224573)
        self.assertEqual(self.get('/api/status')['path'], str(SAMPLE_PVF))

    def test_files_and_search(self):
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        files = self.get('/api/files?prefix=etc/&limit=5')['files']
        self.assertEqual(len(files), 5)
        self.assertTrue(all(f.startswith('etc/') for f in files))
        r = self.get('/api/search?keyword=itemdropinfo_monster_hell')
        self.assertIn(TARGET, r['files'])

    def test_search_content_endpoint(self):
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        r = self.get('/api/search-content?keyword=924300&prefix=etc/')
        self.assertIn(TARGET, r['files'])

    def test_file_read_text_and_base64(self):
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        q = urllib.parse.quote(TARGET)
        r = self.get(f'/api/file?path={q}')
        self.assertEqual(r['size'], 1733)
        self.assertIn('924300', r['content'])
        b = self.get(f'/api/file?path={q}&base64=1')
        self.assertEqual(len(base64.b64decode(b['base64'])), 1733)

    def test_file_not_found(self):
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.get('/api/file?path=not/exist')
        self.assertEqual(cm.exception.code, 404)

    def test_replace_write_save_roundtrip(self):
        import tempfile
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        r = self.post('/api/replace', {
            'path': TARGET, 'old': '924300', 'new': '500000', 'count': 1})
        self.assertTrue(r['ok'])
        self.assertEqual(r['replaced'], 1)
        self.assertEqual(self.get('/api/status')['pending'], 1)
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / 'out.pvf')
            r = self.post('/api/save', {'path': out})
            self.assertTrue(r['ok'])
            # 重新打开验证数值持久化
            self.post('/api/open', {'path': out})
            content = self.get('/api/file?path=' + urllib.parse.quote(TARGET))['content']
            self.assertIn('500000', content)
            self.assertNotIn('924300', content)

    def test_write_endpoint(self):
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        # 显式 cp949 读写一致（该文件注释是韩文，避免 auto 检测与 gbk 写入冲突）
        txt = self.get('/api/file?path=' + urllib.parse.quote(TARGET) + '&encoding=cp949')['content']
        r = self.post('/api/write', {'path': TARGET, 'content': txt, 'encoding': 'cp949'})
        self.assertTrue(r['ok'])

    def test_dirty_paths_lifecycle(self):
        """编辑过的文件出现在 dirty_paths，另存为后清除，重开 PVF 也清除。"""
        import tempfile
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        self.assertEqual(self.get('/api/status')['dirty_paths'], [])
        self.post('/api/replace', {
            'path': TARGET, 'old': '924300', 'new': '500000', 'count': 1})
        self.assertEqual(self.get('/api/status')['dirty_paths'], [TARGET])
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / 'out.pvf')
            self.assertTrue(self.post('/api/save', {'path': out})['ok'])
            self.assertEqual(self.get('/api/status')['dirty_paths'], [])
        # 再次编辑后重开 PVF：标记也应清空
        self.post('/api/write', {'path': TARGET, 'content': 'test', 'encoding': 'cp949'})
        self.assertEqual(self.get('/api/status')['dirty_paths'], [TARGET])
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        self.assertEqual(self.get('/api/status')['dirty_paths'], [])

    def test_diff_endpoint(self):
        self.post('/api/open', {'path': str(SAMPLE_PVF)})
        r = self.get('/api/diff?path=' + urllib.parse.quote(str(SAMPLE_PVF)))
        self.assertTrue(r['same_size'])
        self.assertEqual(r['diff_bytes'], 0)

    def test_ops_before_open_return_error(self):
        # 未打开 PVF 时 GET 返回 400 + JSON error
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.get('/api/search?keyword=x')
        self.assertEqual(cm.exception.code, 400)
        body = json.loads(cm.exception.read().decode('utf-8'))
        self.assertIn('error', body)
        # POST 未打开 PVF 时返回 400 + JSON error
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.post('/api/replace', {'path': TARGET, 'old': 'a', 'new': 'b'})
        self.assertEqual(cm.exception.code, 400)
        body = json.loads(cm.exception.read().decode('utf-8'))
        self.assertIn('error', body)


if __name__ == '__main__':
    unittest.main()
