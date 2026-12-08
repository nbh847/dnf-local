# dnf-local 项目规范

## 项目定位与核心功能

本地长期研究 DNF 70 版本 S2A3 单机版：先弄清它如何运行，再逐步掌握核心玩法参数的安全修改方法，尤其是 `Script.pvf` 封包。

- 启动链路：服务端控制台 → 客户端登录器 → 游戏进程 → 正常停服保存
- 参数分层：服务端明文 `ini` / `etc` 配置（低风险）与 PVF 封包内脚本（高风险）
- PVF 研究：容器格式、工具链、提取/编辑/回写、客户端与服务端双端一致性、回滚验证

## 核心目录结构

```text
dnf-local/
├── S2A3单机版/
│   ├── 客户端/                 # DNF.exe、Script.pvf、登录器、ImagePacks、配置
│   │   ├── start/             # QQLogin.exe 与 S2A3.NativeLogin.dll 登录入口
│   │   └── diagnostics/       # 客户端退出/异常记录
│   ├── ReleasePvfStudio2/     # 已废弃：另存为会破坏 PVF，禁止再用（保留作历史资料）
│   ├── 经济自循环合集/        # 第三方 PVF 加强包（与本项目 PVF 不同源，仅供研究）
│   └── 服务端/
│       ├── host.json          # 服务端总配置：端口、核心/GM/数据库/PVF 路径
│       ├── 启动.cmd / 停止.cmd # 控制台启动与停服入口
│       ├── 核心/              # s2a3_server.exe 游戏核心
│       ├── 组件/              # .NET 9 运行时、S2A3.Server、GM Web、登录组件
│       ├── 数据/              # s2a3.sqlite 存档与明文玩法配置
│       ├── 资源/Script.pvf    # 服务端侧 PVF
│       ├── 运行记录/          # 运行状态与停服请求标记
│       └── 社交记忆/          # 陪玩/社交行为数据
├── docs/research/             # 运行机制与 PVF 研究笔记
├── README.md                  # 项目说明与使用手册
└── ROADMAP.md                 # 研究进度与验证快照
```

## 文档入口

- 项目说明与使用手册：`README.md`
- 当前进度与验证快照：`ROADMAP.md`
- 研究笔记：`docs/research/`（01 运行机制、02 PVF 修改路线、03 PVF 内容地图、04 PVF 编辑回写验证、05 NPK 资源补丁机制、06/07 第三方加强内容评估与改动清单、08 掉落物品名称显示排查、09 轻量本地架构原理、10 经济自循环合集概率提升改法、11 Squirrel/NUT API 清单、12 pvfStudio2 Web API、13 PVF 加解密机制、14 PVF 文本本地化机制、15 pvfUtility 功能对标）
- **pvfUtility 参考项目**：`github.com/Klainair/pvfUtility`（功能对标依据，仓库只有截图/文档无源码）。开发 pvfOne 前先看 `docs/research/15-pvfUtility功能对标.md` 的功能清单。注意：只作功能参考，不要启动本地 pvfUtility.exe。
- 可复用脚本：`scripts/`（`compare_pvf_exports.py`、`npk_inspect.py`、`export_nut_api.py` 从工具库导出 Squirrel API 清单）

## 约定与注意事项

- **沉淀要求**：值得沉淀到本项目的内容，不管是代码（脚本、工具）还是文档（笔记、清单），都必须放在本项目目录里，不要只留在临时文件、会话记录或外部路径。不确定某样东西是否值得沉淀时，主动问用户。
- **交付前必须自验收**：任何改动（尤其是 pvfOne 的 UI/样式/功能）交付给用户前，必须自己先真实运行并验收通过，不能只靠静态断言或 JS 注入的 DOM 检查就交付。
  - **界面 UI 问题，禁止用工具注入渲染（JS 注入 / evaluate_js / 模拟 DOM）来判断结果，必须用真实截图对比**（启动 exe、真实鼠标点击操作、BitBlt 抓屏幕截图，看用户实际看到的画面）。注入渲染看到的是"假象"，跟用户真实看到的可能完全不同——多次因此误判。
  - 截图要抓**屏幕实际合成结果**（GetDC(0)+BitBlt），不要用 PrintWindow/JS 渲染代替；必要时先激活窗口避免被其他窗口遮挡。
  - 功能类改动要端到端跑通。没按上述方式验证过就交付、导致用户反复发现问题的做法必须杜绝。
- 本目录只做本地单机研究，不用于联网、运营或对外分发。
- 修改任何游戏文件前先正常停服，并备份 `S2A3单机版/服务端/数据` 目录。
- 改 PVF 前同时备份客户端与服务端两份 `Script.pvf`；两份内容目前哈希不同，不可互相直接覆盖。
- 参数优先级：能用服务端明文配置实现的，不动 PVF；必须改 PVF 时一次只改一个参数。
- **PVF 工具统一用本项目自研的 `pvfOne/`**（GUI + HTTP API + CLI，exe 可执行）。这是唯一正式的 PVF 查看/编辑工具。
- **禁用 pvfStudio2（ReleasePvfStudio2）**：它的「另存为」会整包重打包 PVF，生成服务端无法启动的文件（报 `Original town entry definitions are invalid` + `S2A3_HOST_FAILED`），即使是空保存也失败。仅保留目录作为历史资料，不要再用它导出或回写 PVF。原因见 `docs/research/13-PVF加解密机制.md`。
- **禁用 pvfUtility**：已明确停用，不要启动 `pvfUtility.exe`。
- **PVF 回写必须用定点修改**：pvfOne 只替换目标文件的数据块、不重打包，保持 PVF 物理结构不变。绝不用整包另存为。加解密算法见 `docs/research/13-PVF加解密机制.md`。
- `Script.pvf`、SQLite 存档、`ImagePacks*` 为大体积二进制，不作为文本审阅对象。

## 项目红线

- 不用于国服或任何在线账号，不绕过反作弊，不销售、收费运营或公开传播修改后的版本。
- 不直接覆写用户既有游戏文件；每次改动都要有备份与可回滚路径。
- 未在服务端正常停止前，不备份或替换数据库与 PVF。

## 常用命令与验证

启动与停止（在 `S2A3单机版/服务端` 目录）：

```bash
# Windows 资源管理器双击即可；命令行等价入口：
组件/S2A3.Server.exe --config host.json
组件/S2A3.Server.exe --host --stop --config host.json
```

无头模式（便于记录输出）：

```bash
启动.cmd --headless
```

本地核对：

```bash
md5sum 客户端/Script.pvf 服务端/资源/Script.pvf
```
