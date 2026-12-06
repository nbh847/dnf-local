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
- 运行机制笔记：`docs/research/01-运行机制.md`
- PVF 研究路线：`docs/research/02-PVF修改研究路线.md`

## 约定与注意事项

- 本目录只做本地单机研究，不用于联网、运营或对外分发。
- 修改任何游戏文件前先正常停服，并备份 `S2A3单机版/服务端/数据` 目录。
- 改 PVF 前同时备份客户端与服务端两份 `Script.pvf`；两份内容目前哈希不同，不可互相直接覆盖。
- 参数优先级：能用服务端明文配置实现的，不动 PVF；必须改 PVF 时一次只改一个参数。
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
