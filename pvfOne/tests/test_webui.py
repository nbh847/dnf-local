"""pvfOne Web UI 测试：静态检查 + HTTP API CORS 验证。

Web UI 的 pywebview 窗口无法在无交互环境完整点验（GUI 测试已覆盖后端逻辑），
这里验证前端资源完整性与 API 层对 Web 前端的支持。
"""

from __future__ import annotations

import json
import re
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

WEB_DIR = Path(__file__).resolve().parent.parent / 'web'
INDEX = WEB_DIR / 'index.html'


class TestWebUIAssets(unittest.TestCase):
    def test_index_exists(self):
        self.assertTrue(INDEX.exists())

    def test_port_placeholder(self):
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('__PORT__', text)

    def test_has_menubar(self):
        text = INDEX.read_text(encoding='utf-8')
        for m in ['文件', '编辑', '视图', '编码', '工具', '书签', '帮助']:
            self.assertIn(f'>{m}<', text)

    def test_loading_transition(self):
        # 打开 PVF 的丝滑加载过渡：遮罩元素 + 阶段控制函数 + 淡入
        text = INDEX.read_text(encoding='utf-8')
        for token in ['id="loading-overlay"', 'loading-spinner', 'loading-stage',
                      'loading-skeleton', 'function showLoading', 'function setLoadingStage',
                      'function hideLoading', 'function finishOpen', 'function nextFrame',
                      "classList.add('fade-in')"]:
            self.assertIn(token, text)
        # 打开流程必须先显示遮罩再请求 /api/open
        show = text.index('showLoading(name')
        do_open = text.index("api('/open', 'POST', {path})")
        self.assertLess(show, do_open)

    def test_encoding_selector(self):
        # 工具栏编码下拉（pvfUtility 同款）：默认 CN(GBK)，支持 KR/TW/JP/UTF8/Unicode
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('id="encoding"', text)
        self.assertIn('value="auto" selected', text)  # 默认智能识别（中文文件显示中文）
        for enc in ['cp949', 'gbk', 'big5', 'shift_jis', 'utf-8', 'utf-16le']:
            self.assertIn(f'value="{enc}"', text)
        self.assertIn("getElementById('encoding').onchange", text)
        self.assertIn("encoding=' + encodeURIComponent(enc)", text)
        # 视图菜单里也有手动切换入口，点击后立即刷新当前文件
        self.assertIn('function setEncoding', text)
        for enc in ['auto', 'gbk', 'cp949', 'big5', 'shift_jis', 'utf-8', 'utf-16le']:
            self.assertIn(f"setEncoding('{enc}')", text)
        self.assertIn('if (currentPath) await openFile(currentPath)', text)
        # 编码是独立顶级菜单（在视图与工具之间，不在视图菜单里）
        view_start = text.index('<div class="menu-label">视图</div>')
        enc_start = text.index('<div class="menu-label">编码</div>')
        tools_start = text.index('<div class="menu-label">工具</div>')
        self.assertLess(view_start, enc_start)
        self.assertLess(enc_start, tools_start)
        self.assertNotIn("setEncoding('", text[view_start:enc_start])
        # 当前选中编码要标明：工具栏下拉加「编码」标签，菜单项 ✓ 高亮 + 顶部提示
        self.assertIn('class="encoding-label"', text)
        self.assertIn('id="encoding-current"', text)
        self.assertIn('function markCurrentEncoding', text)
        self.assertIn('enc-current', text)
        self.assertIn("markCurrentEncoding();  // 初始化标记默认编码", text)

    def test_text_editor(self):
        # 文本编辑（pvfUtility 内部编辑器）：编辑/保存/取消按钮 + textarea + write API
        text = INDEX.read_text(encoding='utf-8')
        for token in ['id="tab-edit"', 'id="tab-save"', 'id="tab-cancel"',
                      'id="code-editor"',
                      'function enterEdit', 'function exitEdit', 'function saveEdit',
                      "api('/write', 'POST'", 'window.__lastContent']:
            self.assertIn(token, text)
        # 编辑层与文本页用同一个 highlightPVF，样式完全一致
        for token in ['id="edit-highlight"', 'id="edit-code-area"',
                      'highlightPVF(ta.value, window.__editCnMap, window.__editRefMap)',
                      '-webkit-text-fill-color: transparent', 'caret-color: #fff']:
            self.assertIn(token, text)
        # 行号只有一套：独立列显示，高亮层自带 .ln 隐藏；textarea 底部留白保证末行完整可见
        self.assertIn('#edit-highlight .ln { display: none; }', text)
        self.assertIn('padding: 0 0 160px 10px', text)
        # 编辑按钮在文本/HEX 标签栏里（近）；保存有二次确认、取消没有
        tabs_start = text.index('class="viewer-tabs"')
        self.assertLess(text.index('id="tab-edit"'), text.index('id="edit-hint"'))
        self.assertGreater(text.index('id="tab-edit"'), tabs_start)
        self.assertIn('confirm(', text)
        save_idx = text.index('async function saveEdit()')
        cancel_idx = text.index('function exitEdit()')
        self.assertIn('confirm(', text[save_idx:save_idx+300])
        self.assertNotIn('confirm(', text[cancel_idx:cancel_idx+180])

    def test_highlight_scrollable(self):
        # 文本/HEX 模式高亮层必须可滚动（textarea 隐藏时全靠它接收滚轮）
        text = INDEX.read_text(encoding='utf-8')
        self.assertNotIn('pointer-events: none; z-index: 1;', text)
        # 外层 viewer 不滚动（避免外侧滚动条），滚动条只在文本区
        self.assertIn('flex: 1; overflow: hidden; padding: 0; background: var(--bg);', text)
        idx = text.index('#edit-highlight::-webkit-scrollbar')
        self.assertIn('width: 10px', text[idx:idx+60])
        self.assertIn('width: 10px', text[idx:idx+80])
        # 滑块用亮色，深色背景下清晰可见
        self.assertIn('#edit-highlight::-webkit-scrollbar-thumb { background: #6a6a8f;', text)
        # 大文件完整显示：前端不再传 64KB 截断参数
        self.assertNotIn('max_bytes=65536', text)
        # 内容层绝对定位铺满 viewer，避免底部行被 overflow:hidden 裁掉
        self.assertIn('#edit-wrap { position: absolute; inset: 0; }', text)
        # 末尾留白 + 行号列同步留白，保证最后一行完整可见
        self.assertIn('padding: 0 0 160px 10px', text)
        self.assertIn('padding: 0 8px 160px 0;', text)

    def test_crlf_no_blank_line(self):
        # CRLF 的 PVF 脚本渲染不能出现空行/内容错位：highlightPVF 必须先去掉 \r
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn("content.replace(/\\r/g, '')", text)
        self.assertIn("r.content.replace(/\\r/g, '').split('\\n').length", text)
        self.assertIn("ta.value.replace(/\\r/g, '').split('\\n').length", text)

    def test_syntax_highlight(self):
        # PVF 脚本语法高亮：行号 + 标签/字符串/数字/注释/引用着色（仿 pvfUtility）
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('function highlightPVF', text)
        for cls in ['s-tag', 's-str', 's-num', 's-comment', 's-ref', 'ln']:
            self.assertIn(cls, text)
        self.assertIn("v.className = hexMode ? 'hex' : 'syntax'", text)
        # pvfUtility 样式：引用 <表::键> 解析为 →中文
        self.assertIn('function highlightPVF(content, cnMap, refMap, translateKo = false)', text)
        self.assertIn("getElementById('edit-highlight').innerHTML = highlightPVF(r.content, r.cn_map, r.ref_map, true)", text)
        # 文本页与编辑页共用同一容器（code-view 已删除）
        self.assertNotIn('id="code-view"', text)
        self.assertIn('→', text)

    def test_cn_inline_render(self):
        # skillname 中文旁显示：韩文原文保留 + cn-inline 样式中文，不替代
        # （统一由 highlightPVF 渲染，保留原文 + 旁注）
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('r.cn_map', text)
        self.assertIn('cn-inline', text)
        self.assertIn('cnMap', text)
        self.assertIn('highlightPVF(r.content, r.cn_map, r.ref_map, true)', text)

    def test_welcome_layout(self):
        # 欢迎页：产品名弱化到顶部一行，「最近打开」为主角
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('welcome-brand', text)
        self.assertIn('wb-title', text)
        self.assertIn('wb-sub', text)
        brand = text.index('class="welcome-brand"')
        section = text.index('class="welcome-section"')
        self.assertLess(brand, section)  # 产品名在最近打开之前（顶部一行）
        self.assertNotIn('welcome-logo', text)  # 旧的大图标样式已移除

    def test_resizable_sidebar(self):
        # 侧边栏可拖动调宽：初始 460px，分隔条 + 拖动逻辑 + 双击复位
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('id="sidebar"', text)
        self.assertIn('id="resizer"', text)
        self.assertIn('class="resizer"', text)
        self.assertIn('DEFAULT_WIDTH = 460', text)
        self.assertIn('width: 460px; min-width: 220px', text)
        self.assertIn("addEventListener('mousedown'", text)
        self.assertIn("addEventListener('mousemove'", text)
        self.assertIn("addEventListener('dblclick'", text)

    def test_descriptions_are_specific(self):
        # 说明列要给具体职责，不是笼统的「目录/文本/注册表」
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('掉落概率/难度等玩法参数', text)
        self.assertIn('名称/注册列表 · 字符串到 ID 的映射', text)
        self.assertIn('说明文档/提示', text)
        self.assertNotIn("'lst':'注册表'", text)
        self.assertNotIn("'txt':'文本'", text)
        # 未知项留空，不再用「资源目录/数据文件」占位
        self.assertNotIn("cn||'资源目录'", text)
        self.assertNotIn("cn||'数据文件'", text)

    def test_no_duplicate_open_button(self):
        # 工具栏不应再放「打开 PVF / 另存为 / 导出文件」，避免与文件菜单重复
        text = INDEX.read_text(encoding='utf-8')
        self.assertNotIn('id="btn-open"', text)
        self.assertNotIn('id="btn-save"', text)
        self.assertNotIn('id="btn-export"', text)
        # 但菜单里必须有「打开 PVF...」
        self.assertIn('打开 PVF...', text)

    def test_tree_lazy_load_in_onclick(self):
        # 懒加载必须合并进目录行的 onclick（不能用事件委托，会被 stopPropagation 阻断）
        text = INDEX.read_text(encoding='utf-8')
        self.assertNotIn("document.getElementById('tree').addEventListener('click'", text)
        self.assertIn('if (open && !loaded)', text)

    def test_flat_mode_for_search(self):
        # 搜索/筛选结果应平铺显示，不套目录
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('window.__flatMode = true', text)
        self.assertIn('function renderFlat', text)

    def test_stats_uses_full_list(self):
        # 统计信息必须从 API 取全量，不能用筛选后的列表
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn("api('/files?limit=0').then(r => {\n    const all = r.files;", text)

    def test_all_element_refs_valid(self):
        # JS 里 getElementById 引用的元素必须都存在
        import re
        text = INDEX.read_text(encoding='utf-8')
        ids = set(re.findall(r'id="([^"]+)"', text))
        refs = set(re.findall(r'getElementById\([\'"]([^\'"]+)[\'"]\)', text))
        self.assertEqual(refs - ids, set(), f'不存在的元素引用: {refs - ids}')

    def test_menu_functions_defined(self):
        text = INDEX.read_text(encoding='utf-8')
        for fn in ['openPvf', 'saveAs', 'exportFile', 'exportDir', 'closeApp',
                   'copyPath', 'setView', 'collapseAll', 'showStats', 'filterType',
                   'showAbout', 'doSearch', 'clearSearch', 'renderTree']:
            self.assertIn(f'function {fn}', text, f'缺少函数 {fn}')

    def test_menu_hover_switch(self):
        # 点开一个菜单后，鼠标划过其它菜单标签应自动展开，不用逐个点击
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('label.onmouseenter', text)
        self.assertIn("menuEls.some(m => m.classList.contains('open'))", text)
        self.assertIn('openMenu(menu)', text)

    def test_file_tabs_with_dirty_star(self):
        text = INDEX.read_text(encoding='utf-8')
        self.assertIn('id="file-tabs"', text)
        for fn in ['renderFileTabs', 'addOpenTab', 'closeTab', 'showWelcome', 'refreshDirty']:
            self.assertIn(f'function {fn}', text, f'缺少函数 {fn}')
        self.assertIn('dirtyPaths.has(p)', text)
        self.assertIn("star.textContent = '*'", text)
        # 编辑保存后同步标记，另存为成功后清除标记
        self.assertIn("await refreshDirty();   // 该文件标上 *", text)
        self.assertIn('if (r.ok) await refreshDirty();', text)

    def test_bookmarks_ui(self):
        # 书签：菜单 + 文件树右键「加入书签」+ 新书签对话框 + 管理器（拖拽/改名/打开 XML）
        text = INDEX.read_text(encoding='utf-8')
        for token in ['id="bookmarks-list"', 'function openBookmarkManager',
                      'function renderBookmarkMenu', 'function gotoBookmark',
                      'id="ctx-menu"', "addEventListener('contextmenu'",
                      'function addBookmarkFromCtx', 'function confirmNewBookmark',
                      'id="new-bm-dialog"', 'id="bm-manager"',
                      'function renderManagerTree', 'function bmDrop',
                      'function bmMove', 'function bmDelete', 'function bmOpenFile',
                      'function parseBookmarks', 'function bookmarksXml',
                      'bmCollapsed', 'bm-caret', 'bmCollapsed.delete(dstIdx)',
                      "e.key === 'F12'", "api('/bookmarks'", "api('/bookmarks/open'"]:
            self.assertIn(token, text, f'缺少书签元素 {token}')
        # 书签文件可直接编辑：管理器里有「打开 Bookmark.xml」入口
        self.assertIn('打开 Bookmark.xml', text)
        self.assertIn('(根目录)', text)
        # 右键加入书签的对话框字段与截图一致
        for token in ['id="bm-file"', 'id="bm-name"', 'id="bm-folder"']:
            self.assertIn(token, text)

    def test_js_no_syntax_obvious_error(self):
        text = INDEX.read_text(encoding='utf-8')
        scripts = re.findall(r'<script>(.*?)</script>', text, re.S)
        self.assertEqual(len(scripts), 1)
        js = scripts[0]
        self.assertEqual(js.count('{'), js.count('}'), '花括号不平衡')
        self.assertEqual(js.count('('), js.count(')'), '圆括号不平衡')


class TestWebUIApiCORS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 备份用户的真实「最近打开」记录，测试结束恢复，避免污染使用状态
        cls._recent_backup = api.RECENT_FILE.read_bytes() if api.RECENT_FILE.exists() else None
        cls._bm_backup = api.BOOKMARK_FILE.read_bytes() if api.BOOKMARK_FILE.exists() else None
        cls.srv = ThreadingHTTPServer(('127.0.0.1', 0), api.Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f'http://127.0.0.1:{cls.port}'
        api._state['pvf'] = None

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()
        # 恢复真实记录
        if cls._recent_backup is None:
            if api.RECENT_FILE.exists():
                api.RECENT_FILE.unlink()
        else:
            api.RECENT_DIR.mkdir(parents=True, exist_ok=True)
            api.RECENT_FILE.write_bytes(cls._recent_backup)
        # 恢复真实书签文件
        if cls._bm_backup is None:
            if api.BOOKMARK_FILE.exists():
                api.BOOKMARK_FILE.unlink()
        else:
            api.BOOKMARK_FILE.write_bytes(cls._bm_backup)

    def test_bookmarks_api(self):
        def get(p):
            return json.loads(urllib.request.urlopen(self.base + p, timeout=5).read().decode())
        def post(p, o):
            req = urllib.request.Request(self.base + p, method='POST',
                data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
            try:
                return json.loads(urllib.request.urlopen(req, timeout=5).read().decode())
            except urllib.error.HTTPError as e:
                return json.loads(e.read().decode())

        first = get('/api/bookmarks')  # 未打开 PVF 也能读
        self.assertTrue(first['path'].endswith('Bookmark.xml'))
        self.assertIn('<Bookmarks>', first['xml'])
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<Bookmarks>\n'
               '  <Folder name="掉落文件">\n'
               '    <Bookmark name="深渊掉落" path="etc/itemdropinfo_monster_hell.etc" />\n'
               '  </Folder>\n</Bookmarks>\n')
        self.assertTrue(post('/api/bookmarks', {'xml': xml})['ok'])
        self.assertEqual(get('/api/bookmarks')['xml'], xml)
        # 坏 XML 拒绝写入
        bad = post('/api/bookmarks', {'xml': '<Bookmarks><Bookmark name="缺路径" /></Bookmarks>'})
        self.assertIn('error', bad)
        self.assertEqual(get('/api/bookmarks')['xml'], xml)

    def test_cors_header_on_get(self):
        r = urllib.request.urlopen(self.base + '/api/status', timeout=5)
        self.assertEqual(r.headers.get('Access-Control-Allow-Origin'), '*')

    def test_cors_preflight(self):
        req = urllib.request.Request(self.base + '/api/open', method='OPTIONS')
        r = urllib.request.urlopen(req, timeout=5)
        self.assertEqual(r.status, 204)
        self.assertEqual(r.headers.get('Access-Control-Allow-Methods'), 'GET, POST, OPTIONS')

    def test_open_nonexistent_path(self):
        def post(p, o):
            req = urllib.request.Request(self.base + p, method='POST',
                data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
            try:
                return json.loads(urllib.request.urlopen(req, timeout=5).read().decode())
            except urllib.error.HTTPError as e:
                return json.loads(e.read().decode())
        r = post('/api/open', {'path': 'D:/不存在的路径/xxx.pvf'})
        self.assertIn('error', r)
        self.assertIn('不存在', r['error'])

    def test_recent_record(self):
        def post(p, o):
            req = urllib.request.Request(self.base + p, method='POST',
                data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
            return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        def get(p):
            return json.loads(urllib.request.urlopen(self.base + p, timeout=10).read().decode())
        post('/api/open', {'path': str(SAMPLE_PVF)})
        items = get('/api/recent')['items']
        self.assertTrue(any(it['path'] == str(SAMPLE_PVF) for it in items))
        # 清除
        post('/api/recent/clear', {})
        self.assertEqual(get('/api/recent')['items'], [])

    def test_smart_encoding(self):
        # 智能编码：GBK 中文显示中文，cp949 韩文不被 GBK 误读成乱码
        chn = '后跳'.encode('gbk')
        self.assertIn('后跳', api.decode_bytes(chn, 'auto'))
        kor = '백스텝'.encode('cp949')
        self.assertIn('백스텝', api.decode_bytes(kor, 'auto'))
        # 显式指定编码仍生效
        self.assertIn('后跳', api.decode_bytes(chn, 'gbk'))
        self.assertIn('백스텝', api.decode_bytes(kor, 'cp949'))
        # detect_encoding 返回实际编码，供编辑器保存时回写
        self.assertEqual(api.detect_encoding(chn), 'gbk')
        self.assertEqual(api.detect_encoding(kor), 'cp949')

    def test_skillname_cn_map(self):
        # skillname0.lst 读取时附韩文→中文映射，前端用来在旁显示中文
        def post(p, o):
            req = urllib.request.Request(self.base + p, method='POST',
                data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
            return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        post('/api/open', {'path': str(SAMPLE_PVF)})
        r = json.loads(urllib.request.urlopen(
            self.base + '/api/file?path=skillname0.lst', timeout=30).read().decode())
        m = r.get('cn_map', {})
        self.assertIn('가드', m)
        self.assertEqual(m['가드'], '格挡')
        self.assertIn('`가드`', r['content'])  # 韩文原文仍在

    def test_file_max_bytes(self):
        def post(p, o):
            req = urllib.request.Request(self.base + p, method='POST',
                data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
            return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        post('/api/open', {'path': str(SAMPLE_PVF)})
        r = json.loads(urllib.request.urlopen(
            self.base + '/api/file?path=equipment/equipment.lst&max_bytes=1000', timeout=30).read().decode())
        self.assertEqual(r['size'], 2626822)
        self.assertTrue(r['truncated'])
        self.assertLessEqual(len(r['content']), 1200)

    def test_frontend_flow(self):
        # Web 前端完整流程：open -> files -> file
        def post(p, o):
            req = urllib.request.Request(self.base + p, method='POST',
                data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
            return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        def get(p):
            return json.loads(urllib.request.urlopen(self.base + p, timeout=30).read().decode())

        r = post('/api/open', {'path': str(SAMPLE_PVF)})
        self.assertTrue(r['opened'])
        files = get('/api/files?limit=5')['files']
        self.assertEqual(len(files), 5)
        content = get('/api/file?path=' + urllib.parse.quote(TARGET))
        self.assertIn('[drop prob count]', content['content'])


if __name__ == '__main__':
    unittest.main()
