# pvfOne

本项目自研的 PVF 查看/定点修改工具，替代已废弃的 pvfStudio2。

## 为什么需要它

pvfStudio2 的「另存为」会整包重打包 PVF，生成服务端无法启动的文件（即使是空保存也失败）。pvfOne 采用**定点修改**：只替换目标文件的数据块、重新加密目录树，保持 PVF 物理结构不变。详见 `docs/research/13-PVF加解密机制.md`。

## 可执行文件

`pvfOne/dist/pvfOne.exe`（用项目虚拟环境 `.venv` + PyInstaller 打包）。

```bash
pvfOne.exe                       # 启动 GUI（空窗口，可点「打开 PVF」）
pvfOne.exe <文件.pvf>            # 启动 GUI 并打开该 PVF
pvfOne.exe --api --port 27100    # 启动 HTTP API 服务（供 AI agent）
pvfOne.exe --help                # 帮助
```

## 三种用法

### 1. GUI（人工查看）

双击 `pvfOne.exe`，或带 PVF 路径启动。

- **左侧层级文件树**：按目录分层（26 个真顶层目录），懒加载（展开才建子节点，22 万文件不卡），两列显示（路径 / 说明），中文目录名（如 `equipment · 装备`、`etc · 杂项配置`），蓝色目录文字 + 文件夹/文件图标，hover tooltip。
- **中文路径说明**：目录带中文（一级/二级词典），文件带类型说明（`itemdropinfo_monster_hell.etc · 深渊怪物掉落概率表`、`xxx.equ · 装备`），根文件独立显示。
- **搜索**：按路径查找（「查找」）或按文件内容查找（「搜内容」，pvfUtility 强项），结果平铺显示；「清除」恢复目录树。
- **类型筛选**：`.equ/.skl/.etc/.mob/.lst/.ani/.tbl/.twn/.nut` 快速筛选。
- **右键菜单**：复制路径、导出文件、导出整个目录（pvfStudio2 的「提取」功能）。
- **内容区**：文本视图 / HEX 十六进制视图切换，顶部显示文件大小、编号、CRC。
- **文件菜单**：打开 PVF、另存为、导出选中文件。
- **底部状态栏**：文件名、文件数、顶层目录数。

样式参考 pvfStudio2 / pvfUtility 的文件树体验。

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
    --name pvfOne --distpath dist --workpath build --specpath . main.py

# 用 --windowed 打包，双击打开 GUI 不会有控制台黑框。
# CLI 子命令从命令行调用时输出仍正常；HTTP API 模式不受影响。
```

## 模块

- `pvf_core.py`：PVF 加解密、目录树解析、读取、定点修改、保存
- `gui.py`：tkinter GUI
- `api.py`：本地 HTTP API
- `cli.py`：命令行
- `main.py`：统一入口
- `tests/`：52 项测试（core / gui / api / cli / main）

## 约束

- 只用于本地单机研究，不用于在线账号或对外分发。
- 回写必须走定点修改，保持 PVF 物理结构不变；改前备份。
- PVF 文件很大（约 180 MB），加载和保存需要几秒。
