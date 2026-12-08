# pvfOne

本项目自研的 PVF 查看/定点修改工具，替代已废弃的 pvfStudio2。

## 为什么需要它

pvfStudio2 的「另存为」会整包重打包 PVF，生成服务端无法启动的文件（即使是空保存也失败）。pvfOne 采用**定点修改**：只替换目标文件的数据块、重新加密目录树，保持 PVF 物理结构不变。详见 `docs/research/13-PVF加解密机制.md`。

## 可执行文件

`pvfOne/dist/pvfOne.exe`（用项目虚拟环境 `.venv` + PyInstaller 打包）。

```bash
pvfOne.exe                       # 启动 Web GUI（深色现代界面）
pvfOne.exe <文件.pvf>            # 启动 Web GUI 并打开该 PVF
pvfOne.exe --gui-tk [文件.pvf]   # 旧版 tkinter GUI（备选）
pvfOne.exe --api --port 27100    # 启动 HTTP API 服务（供 AI agent）
pvfOne.exe --help                # 帮助
```

## 三种用法

### 1. Web GUI（人工查看，默认）

双击 `pvfOne.exe`，或带 PVF 路径启动。界面用 pywebview（Edge WebView2）+ HTML/CSS/JS，深色现代风格，后端复用本地 HTTP API。

- **顶部菜单栏**：文件（打开/**最近打开**/清除最近记录/另存为/导出文件/导出目录/退出）、编辑（查找/内容搜索/清除/复制路径）、视图（文本/HEX/折叠）、工具（统计信息/类型筛选）、帮助。支持 Ctrl+O/F/S、Esc 快捷键。
- **最近打开**：打开过的 PVF 自动记录到 `~/.pvfone/recent.json`（最多 12 条，去重；文件对话框双击/命令行带路径/最近打开，任何方式打开都会记录）。程序刚打开、未选文件时的**欢迎页直接列出「最近打开」卡片**，点一下即打开；「文件 → 最近打开」菜单里也有，空时提示"暂无记录"。路径不存在会提示「文件不存在」。可一键清除记录。
- **工具栏**：搜索框 / 查找 / 搜内容 / 清除 / 类型筛选 / **编码切换**（打开、另存为、导出只在文件菜单，不重复）。
- **编码切换**（pvfUtility 同款）：两处入口——**独立顶级菜单「编码」**（视图与工具之间，含全部 7 项）+ 工具栏下拉框快捷方式。选项 `自动识别 / CN中文(GBK) / KR韩文 / TW繁体 / JP日文 / UTF-8 / Unicode`。**默认「自动识别」**：智能检测中文/韩文——中文字符串表（`.chn.str` 等 GBK 文件）显示中文，韩文原文的 `.etc`/`.kor.str` 保持韩文不乱。菜单顶部显示「当前编码：XXX」、当前项带 ✓ 高亮。内容乱码时手动切换即可；切换后两处同步、当前文件立即重新解码显示。
- **文件标签栏**：从左侧树打开文件即在内容区顶部生成标签，点标签切换、点 × 关闭。本次 PVF 打开期间编辑过、但尚未「另存为」生成新 PVF 的文件，标签名右侧显示橙色 `*`（仿 pvfUtility），导出成功后自动清除；切换 PVF 时标签与标记一起重置。
- **文本编辑**（pvfUtility 内部编辑器）：「文本/HEX/编辑」标签栏的「编辑」按钮直接进入编辑（原地切换）。**文本页与编辑页共用同一个渲染容器**（高亮层 + 独立行号列），像素级一致；编辑态只是在高亮层上盖一个透明 textarea（文字透明、光标白色可见，输入时高亮实时更新）。改完点「保存编辑」（二次确认）写入内存会话，再用「文件 → 另存为」生成新 PVF；「取消」直接放弃不确认。
- **长度自由变化**：PVF 本身不要求等长（pvfUtility 也能增删内容）。pvfOne 的定点写回支持任意长度：等长在原位置替换；变长则把新数据追加到 PVF 末尾并更新该条目的 `fileLen/fileCrc32/relOff`，**其他文件字节完全不动**（实测加长/缩短后重新打开内容正确、其他文件不变）。编辑时实时显示字符数增减；textarea 的 CRLF 规范化在统计/保存时按原文换行风格恢复。
- **打开过渡**：点「打开 PVF」瞬间即显示加载遮罩（旋转环 + 文件名 + 阶段文字「解析 PVF 容器 → 加载文件索引 → 渲染文件树」+ 骨架树），加载完成后平滑淡出、文件树各项依次淡入，全程有反馈不空白；遮罩至少显示 0.5 秒避免闪烁。
- **左侧层级文件树**：26 个真顶层目录，懒加载（展开才建子节点，22 万文件不卡），两列（路径 / 具体职责说明），文件夹/文件图标。**侧边栏宽度可拖动分隔条调整**（初始 460px，范围 220px～窗口 60%，双击分隔条恢复默认）。说明列解释具体职责，如 `etc` → `掉落概率/难度等玩法参数`、`.lst` → `名称映射表/字符串到ID`。
- **搜索**：路径查找 / 内容查找（pvfUtility 强项）/ 类型筛选 / 目录过滤。
- **右键菜单**：复制路径、导出文件、导出整个目录（pvfStudio2 的「提取」）、**加入书签...**（弹「新书签」对话框：文件/目录、名称、文件夹，确定即写入书签文件）。
- **书签**（pvfUtility 同款）：菜单「书签 → 书签管理器...」或 F12。**书签文件跟程序放在同一个目录：`pvfOne/dist/Bookmark.xml`（源码运行时是 `pvfOne/Bookmark.xml`）**，纯 XML，可直接用记事本编辑，也可在管理器里编辑；每次打开管理器都会从磁盘重读，手改后立即生效。管理器支持新建分栏/目录/书签、改名、删除、上移/下移、**拖拽排序与改从属**（拖到分栏/目录内即移入，拖到某项之前即排序）、双击书签跳到文件；「打开 Bookmark.xml」用系统默认编辑器打开。书签菜单按分栏列出，点书签即在当前 PVF 文件树中定位并打开文件；当前 PVF 没有该文件会提示。
- **内容区**：文本 / HEX 十六进制视图，显示路径、大小、编号、CRC。文本视图是**浅色编辑器样式**（仿 pvfUtility）：白底 + 行号列、`[标签]` 红、`` `字符串` `` 绿、数字蓝、`//` 注释灰；`<表::键>` 字符串引用解析为 `→ 中文`（如 `→神枪手`，pvfUtility 同款效果）。`skillname*.lst` 韩文技能名旁以绿色标注查表得到的中文名（保留韩文原文不替代）。「工具 → 统计信息」显示扩展名分布。大文件完整显示（不截断），完整内容也可用「导出文件」另存查看。
- **底部状态栏**：文件名、文件数。

旧版 tkinter GUI 保留为 `--gui-tk` 备选。Web UI 测试见 `tests/test_webui.py`。

### 2. HTTP API（AI agent）

启动 `pvfOne.exe --api --port 27100`，然后：

| 端点 | 方法 | 说明 |
| --- | --- | --- |
| `/api/status` | GET | 当前状态 |
| `/api/open` | POST `{path}` | 打开 PVF |
| `/api/files?prefix=&limit=` | GET | 文件列表 |
| `/api/search?keyword=&limit=` | GET | 按路径搜索文件 |
| `/api/search-content?keyword=&prefix=&limit=` | GET | 按文件内容搜索（pvfUtility 强项） |
| `/api/file?path=&base64=1&encoding=` | GET | 读文件（文本或 base64） |
| `/api/replace` | POST `{path,old,new,count}` | 定点字节替换 |
| `/api/write` | POST `{path,content,encoding}` | 整文件等长替换 |
| `/api/save` | POST `{path}` | 定点保存为新 PVF |
| `/api/diff?path=` | GET | 与目标文件做字节差异摘要 |

示例：

```python
import urllib.request, json
base = 'http://127.0.0.1:27100'
def post(p, o):
    req = urllib.request.Request(base+p, method='POST',
        data=json.dumps(o).encode(), headers={'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(req).read().decode())

post('/api/open', {'path': r'D:\...\Script.pvf'})
post('/api/replace', {'path':'etc/itemdropinfo_monster_hell.etc',
                      'old':'924300','new':'500000'})
post('/api/save', {'path': r'D:\...\Script-概率提升.pvf'})
```

### 3. CLI（脚本/批处理）

```bash
pvfOne.exe info <pvf>                          # PVF 信息
pvfOne.exe list <pvf> --prefix etc/ --limit 5  # 列文件
pvfOne.exe search <pvf> <keyword>              # 搜索
pvfOne.exe read <pvf> <path> [--base64]        # 读文件
pvfOne.exe replace <pvf> <path> <old> <new> --out <out.pvf>
pvfOne.exe patch-probability <pvf> --out <out.pvf>  # 生成 HellParty 概率提升版
pvfOne.exe diff <pvf> <other.pvf>              # 字节差异摘要
```

## 开发

Python 虚拟环境在项目根 `.venv/`，所有 Python 操作用它：

```bash
.venv/Scripts/python.exe -m unittest discover -s pvfOne/tests -v   # 跑测试（52 项）
```

打包：

```bash
cd pvfOne
../.venv/Scripts/python.exe -m PyInstaller --noconfirm --onefile --windowed \
    --name pvfOne --icon assets/pvfOne.ico --distpath dist --workpath build --specpath . \
    --add-data "web;web" --add-data "assets/pvfOne.png;assets" \
    --hidden-import webview --hidden-import pythonnet main.py

# --windowed 双击无黑框；--icon 设置程序图标；--add-data 把前端资源打进 exe；
# cli 子命令从命令行调用时输出仍正常，HTTP API 模式不受影响。
```

## 模块

- `pvf_core.py`：PVF 加解密、目录树解析、读取、定点修改、保存
- `webui.py`：Web GUI 启动器（pywebview + 本地 HTTP API + 原生文件对话框桥接）
- `web/index.html`：Web 前端（HTML/CSS/JS，深色现代界面）
- `gui.py`：旧版 tkinter GUI（`--gui-tk` 备选）
- `api.py`：本地 HTTP API（含 CORS，供 Web 前端与 AI agent）
- `cli.py`：命令行
- `main.py`：统一入口
- `assets/make_icon.py`：图标生成脚本（Pillow 绘制 PNG + ICO，4x 超采样抗锯齿；ICO 手动转 BMP/DIB 格式，PyInstaller 才认）
- `assets/pvfOne.png` / `assets/pvfOne.ico`：程序图标（深蓝圆角底 + 文档 + 蓝色定位点，呼应"定点修改"）；exe 打包用 `--icon assets/pvfOne.ico`。图标统一放 `assets/`，不散在根目录。
- `tests/`：82 项测试（core / gui / api / cli / main / webui）

## 约束

- 只用于本地单机研究，不用于在线账号或对外分发。
- 回写必须走定点修改，保持 PVF 物理结构不变；改前备份。
- PVF 文件很大（约 180 MB），加载和保存需要几秒。
