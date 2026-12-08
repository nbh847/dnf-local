# dnf-local

DNF 70 版本 S2A3 单机版的本地研究项目。目标是搞清这套端怎么跑起来，并逐步掌握核心玩法参数的修改方法，重点是从 `Script.pvf` 里安全改技能、装备、怪物等数据。

## 已确认的运行方式

1. 把整个 `S2A3单机版` 文件夹复制到本机可写位置（当前目录本身已可用）。
2. 双击 `服务端/启动.cmd`，控制台点「启动服务」，等状态变成「服务运行中」。
3. 双击 `客户端/开始游戏.cmd`，首次使用点「注册账号」，登录后创建角色。
4. 玩完先退出游戏，再点「停止服务」，等存档保存完成。

客户端默认连接 `127.0.0.1`。账号和角色进度在 `服务端/数据/s2a3.sqlite`。备份前先正常停服，再备份 `服务端/数据` 目录。

## 核心目录

- `S2A3单机版/客户端`：DNF.exe、Script.pvf、登录器 `start/QQLogin.exe`、图像与音频资源。
- `S2A3单机版/服务端`：host.json、启动/停止脚本、.NET 9 组件、SQLite 存档、明文玩法配置。
- `pvfOne/`：本项目自研的 PVF 工具（GUI + HTTP API + CLI），唯一正式的 PVF 查看/编辑工具。
- `S2A3单机版/ReleasePvfStudio2`：已废弃的历史工具，其「另存为」会破坏 PVF，禁止再用。
- `S2A3单机版/经济自循环合集`：第三方 PVF 加强包，与本项目 PVF 不同源，仅供研究，不要整包替换。
- `docs/research`：运行机制与 PVF 研究笔记。

## 玩法参数在哪里改

按风险从低到高分三层：

1. **服务端明文配置（先试这一层）**：`服务端/数据/monster_difficulty.ini` 的 `HpPercent`、`features.ini`、`score_settings.ini`、`sp_table.etc` 等，改完重启服务即可验证。
2. **PVF 封包内脚本**：`Script.pvf` 里的 `.equ`（装备）、`.skl`（技能）、`.etc`（怪物）、`.tbl`（全局难度表）等，需要专用工具解包/编辑/回写，且客户端与服务端两份要同步。
3. **服务端程序与数据库**：涉及协议、存档结构，暂不纳入初期研究。

## 配置说明

- `服务端/host.json`：端口、核心与 GM 程序路径、数据库路径、PVF 路径，当前 `NetworkEnabled=false`，只监听 `127.0.0.1`。
- `客户端/服务器连接.cfg`：登录连接配置，当前已指向本机。

## 相关文档

- [项目进度与验证](ROADMAP.md)
- [运行机制笔记](docs/research/01-运行机制.md)
- [PVF 修改研究路线](docs/research/02-PVF修改研究路线.md)
- [PVF 内容地图](docs/research/03-PVF内容地图.md)
- [PVF 编辑回写验证](docs/research/04-PVF编辑回写验证.md)
- [NPK 资源补丁机制](docs/research/05-NPK资源补丁机制.md)
- [第三方加强内容评估](docs/research/06-第三方加强内容评估.md)
- [第三方改动清单](docs/research/07-第三方改动清单.md)
- [掉落物品名称显示排查](docs/research/08-掉落物品名称显示排查.md)
- [轻量本地架构原理](docs/research/09-轻量本地架构原理.md)
- [经济自循环合集概率提升改法](docs/research/10-经济自循环合集概率提升改法.md)
- [Squirrel/NUT API 清单](docs/research/11-Squirrel-API清单.md)（1166 条脚本函数，含签名与中文说明）
- [pvfStudio2 Web API](docs/research/12-pvfStudio2-Web-API.md)（本地 HTTP 读取/定位 PVF 的接口清单与限制）
- [PVF 加解密机制](docs/research/13-PVF加解密机制.md)（定点修改的算法基础，pvfOne 核心）
- [PVF 文本本地化机制](docs/research/14-PVF文本本地化机制.md)（韩文原文 → 游戏内中文，.chn.str 是 GBK 编码）

## 可复用脚本

- `scripts/compare_pvf_exports.py`：对比两份 PVF 导出目录，找出新增/删除/改动的文件（判断 PVF 是否同源的唯一可靠方法）。
- `scripts/npk_inspect.py`：解析 NPK 包，列出内部 IMG 并校验 SHA-256。
- `scripts/export_nut_api.py`：从 pvfStudio2 的注释库导出 Squirrel/NUT API 清单到 `docs/research/`。

## 许可

本项目中的文档与研究代码采用 [MIT 许可证](LICENSE)，版权归 nbh847 所有。

## 边界说明

游戏素材归各自权利人所有，不在 MIT 授权范围内。本项目仅用于个人本地体验与研究，不销售、不收费运营、不未经授权公开传播。修改前请备份，风险自负。
