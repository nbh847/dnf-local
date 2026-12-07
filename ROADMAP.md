# dnf-local ROADMAP

> 本项目研究进度快照源；同一事项只留一个当前状态，历史「下一步」不构成授权。

## 当前阶段

PVF 加解密已破解并沉淀，自研 pvfOne 工具完成（GUI + HTTP API + CLI + 42 项测试 + exe），已具备安全定点修改 PVF 的能力。第三方领主粉版同源已证实；概率提升改法已定位，但旧工具整包重打包会破坏 PVF，正改用 pvfOne 定点重做。

## 进行中

- 用 pvfOne 定点生成的概率提升版 PVF 待散帅实机启动验证（定点版 `.tmp/patched/Script-pvfOne-概率提升.pvf`）。

## 待办

- 跑通一次完整启停：启动服务 → 登录进游戏 → 退出游戏 → 停服保存，记录控制台输出与存档变化。
- 实机验证 pvfOne 定点生成的概率提升版 PVF 能否正常启动，确认定点修改不触发物理校验。
- 用 `服务端/数据/monster_difficulty.ini` 的 `HpPercent` 做一次低风险参数变更验证，确认服务端明文配置是否真正生效。
- 建立原始 PVF、数据库与每次改动的备份/补丁台账。

## 阻塞与待确认

- 概率提升定点版的服务端启动验证未完成（旧重打包版已确认失败）。
- GM Web 后台的实际入口（host.json 中 `GmPort=0`）待启动后确认。

## 最近完成

- 2026-12-07 11:30：自研 pvfOne 工具完成并验证。`pvfOne/` 含核心库/GUI/HTTP API/CLI/42 项测试，PyInstaller 打包出 `dist/pvfOne.exe`（11 MB）。端到端验证：GUI 正常显示 224573 个文件、CLI 全部子命令可用、HTTP API 全流程通过、patch-probability 生成 PVF 大小与原文件一致且仅 1742 字节差异。详见 `pvfOne/README.md`。
- 2026-12-07 11:20：破解 PVF 老格式（GUID 头）加解密算法：每 4 字节 XOR CRC32 参数后循环右移 6 位。实测解出 224573 个目录条目与目标文件明文，并验证加解密可逆、定点修改只产生最小差异。结论写入 `docs/research/13-PVF加解密机制.md`。
- 2026-12-06 19:19：建立 `AGENTS.md`、`README.md`、`ROADMAP.md`、`.gitignore` 与 `docs/research/` 骨架；完成第一轮目录与配置勘察；同步 WorkSpace 级项目登记。

## 最近验证

- 2026-12-06 21:30：第三方加强内容改动定位完成。用 PvfStudio2 导出双方 PVF 的 equipment/ 子树（我们 121454 文件、修改版 123606 文件），MD5 比对证实 121452 个同名文件完全相同、仅 2 个注册表/名称表改动、新增 2152 个领主粉装备/特效文件、0 删除。更正此前「字节块比对」得出的「不同源」误判：PVF 重打包后字节全变，应以内部文件比对为准。改动清单写入 `docs/research/07-第三方改动清单.md`。掉率/任务材料改动尚未定位（不在 equipment/ 内）。工具已停止，未改动我们项目 PVF。
- 2026-12-06 21:05：查清另外两个 ImagePacks 目录用途。客户端有 `ImagePacks/`（1 个 NPK）、`ImagePacks2/`（1053 个）、`ImagePacks4/`（79 个），三者都在 `localpackage.lst` 清单中明确标注，都是正式资源目录。三个目录 NPK 格式相同（都是 `NeoplePack_Bill`，同一 XOR 密钥可解密，SHA-256 校验均匹配），社区「ImagePacks4 加密版」说法在本客户端不成立。结论补入 `docs/research/05-NPK资源补丁机制.md`。
- 2026-12-06 20:55：查清客户端如何「指定」NPK。`localpackage.lst` 是 1183 个官方资源的带哈希更新/校验清单，其中**没有** `Z(去红X补丁).NPK`；`DNF.exe` 含 `ImagePacks2\` 路径和 `WM_RELOAD_ADVERTISE_NPK` 重载消息。结论：客户端直接扫描 `ImagePacks2/` 目录加载所有 NPK，不需要清单或配置指定，文件名与放置位置就是「指定」方式。补入 `docs/research/05-NPK资源补丁机制.md`。
- 2026-12-06 20:40：NPK 机制研究完成。本机实证：当前客户端与 E 盘 S2A3 客户端结构几乎一致，唯一差异是后者 `ImagePacks2/` 多一个 `Z透明结算.NPK`（2.7 MB）；用 Python 解析 NPK 格式成功解出两个 Z 补丁的内部 IMG 路径（去红X 改 `sprite/interface/base.img`，透明结算改 `sprite/interface/newresult/` 下 12 个结算贴图），两者 SHA-256 校验均匹配。结论：加入 NPK 只需复制文件到 `ImagePacks2/`，不需改 PVF 或其他文件。知识沉淀于 `docs/research/05-NPK资源补丁机制.md`。
- 2026-12-06 20:22：PVF 编辑回写闭环验证成功。在测试副本上给 `sample/attackinfosample.atk` 末尾加注释 `// codebuddy-edit-test-20251206`，走通「导入到内存会话 → 另存为磁盘 PVF」两步链路，生成 `pvf-backup/Script-edited.pvf`（SHA256 `279db3bc...`）。重新打开该文件确认注释仍在，证明编辑可持久化。原 PVF、用户备份、测试副本三份哈希均未变。结论与限制写入 `docs/research/04-PVF编辑回写验证.md`。注意 `.atk` 是未知文件类型强制文本打开（编译 0、原始文件 1），真实 `.equ`/`.skl` 的编译行为仍需单独验证。
- 2026-12-06 20:15：导出 `sample/` 目录 32 个官方示例文件到 `.tmp/pvf-export-skill/`，读取 `skillsample.skl`、`monstersample.mob` 确认技能与怪物字段结构：双数值冷却/消耗、`[level info]` 列数行、字符串池名称引用等，实证补入 `docs/research/03-PVF内容地图.md`。原 PVF 与备份 SHA256 一致未改动，工具已停止。
- 2026-12-06 20:10：装备文件导出成功。通过 Win32 模拟操作 PvfStudio2「提取文件」对话框，从备份副本导出 `equipment/` 整棵子树到 `.tmp/pvf-export/`，共 121454 个明文 `.equ` 文件。读取了 `brch_crystal.equ`、`2choroset1.equ` 等样本，确认 `[grade]`、`[magical attack]`、`[price]`、`[skill data up]` 等字段与 `<3::name_20040>` 字符串池引用形态，实证补入 `docs/research/03-PVF内容地图.md`。原 PVF 与备份 SHA256 一致未改动，工具已停止。
- 2026-12-06 19:55：用 PvfStudio2 打开备份副本 `pvf-backup/Script.pvf` 深挖内容。缓存 `displayname-<pid>.db` 证实 60 个 `.lst`、`equipment_part_sets` 表证实 74 条套装路径；工具知识库 SQLite 读出 37 篇 PVF 内容文档（装备/技能/怪物/APC/ACT/ANI/NUT 等），归纳为 `docs/research/03-PVF内容地图.md`。原 PVF 与备份 SHA256 一致、未被改动，工具进程已停止。尚未导出具体 `.equ`/`.skl` 正文数值。
- 2026-12-06 19:45：PVF 内容可读性验证成功。用本机 PvfStudio2 打开服务端 PVF，工具在 `data/cache/displayname-<pid>.db` 的 `meta` 表记录 `source_pvf_path` 为本机 PVF、`build_state=ready`，`lst_files` 表列出从 PVF 内真实解析出的 60 个 `.lst` 路径（含 `equipment/equipment.lst`、8 个职业技能表、`monster/monster.lst`、`stackable/stackable.lst` 等）。证明能读到 PVF 内部目录结构。验证后已停止工具进程，未修改游戏文件；同时发现并重建了此前丢失的 `docs/research/` 笔记。
- 2026-12-06 19:30：PVF 分工取证完成。按 1 MB 分块比对确认两份 `Script.pvf` 中间约 181 MB 逐字节相同，差异在头部索引区与尾部约 3.3 MB，服务端版本短 3760 字节；客户端 `s2a3_doll70.dll` 映射自身 195097252 字节 PVF；服务端 `host.json` 的 `Pvf` 指向 `资源/Script.pvf`，宿主与核心均带 `PvfSha256` 校验；启动脚本与宿主传参均无 PVF 上传/拷贝动作。结论已写入 `docs/research/01-运行机制.md`。未启动游戏、未修改游戏文件。
- 2026-12-06 19:19：本地实测目录含客户端与服务端两套 `Script.pvf`，文件头均为 `24 00 00 00` + GUID `13ff9a94-0204-0410-845a-ceef66637190`，MD5 分别为 `c2d83ed0...` 与 `9e9c72f8...`，确认不是同一份文件；服务端为 .NET 9 组件，配置端口仅绑定本机。未启动游戏、未修改任何游戏文件。
