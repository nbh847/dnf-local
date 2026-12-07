# PVF 修改研究路线

> 本文件区分两类信息：「本机已验证」只来自本机文件与命令；「社区资料，待实测」来自公开工具文档与玩家教程，未在本项目上验证前不得当作结论。

## 本机已验证的事实

- 两份 `Script.pvf` 均约 195 MB，头部 `24 00 00 00` + GUID `13ff9a94-0204-0410-845a-ceeffe637190`，中间 181 MB 逐字节相同，差异在索引区和尾部，服务端版短 3760 字节。
- 项目是 70 版本 S2A3。PvfStudio2 实测能解包本机 PVF，并列出内部 60 个 `.lst` 文件路径（详见 `01-运行机制.md`）。

## PVF 内部结构（社区资料 + 本机部分实证）

- 封包按带目录的文件树组织，文本文件与脚本文件混合。文本文件如 `.lst`（注册表）、`.str`（名称/描述）；脚本文件首行是 `#PVF_File`。
- 脚本二进制层：文件头 `0xB0D0`，之后每 5 字节一项，首字节类型、后 4 字节数据。类型 2 为有符号整数，4 为浮点数（必须带小数点），5 为标签，7 为反引号字符串，9/10 与字符串池配合。
- 明文写法：UTF-8、CRLF、Tab 缩进与 Tab 分隔、字符串用反引号、注释用 `//`。最稳的做法是照抄同类原文件，只改数字，不要手写结构。
- 字符串池偏移承担引用关系，改一个文件可能影响整个封包的引用；主流工具采用整体重打包，而不是原地改字节。
- 装备/技能显示名称常在 `.chn.str` / `.kor.str` 中，改 `.equ` 里的名字通常不生效。

## 工具

- **PvfStudio2（本机已有，实测可用）**：路径见 `01-运行机制.md`。带 GUI、知识库、agent 面板和本地 HTTP 服务。导入默认值：`compileScript=true`、`compileBinaryAni=true`、`convertToTraditionalChinese=true`；导出默认值含 `decompileScripts=true`、`decompileBinaryAni=true`、`convertToSimplifiedChinese=true`。可用来导出明文、编辑后回写。
- **pvfUtility**：社区老牌工具，支持 70ANI 明文互转。[1][2]
- **开源代码参考**：`Cec1c/PurpleMagic`、`Cec1c/ServerS5A3`，DNF90 生态，PVF 索引/解析实现可参考；其 Go 解析库只支持新版 `nkpi` 格式，不适用于本机老格式。[4][5]

## 参数落点速查（社区共识 + 本机实证部分）

- 装备：`equipment/**/*.equ`，注册表 `equipment/equipment.lst`（本机实证存在）。
- 技能：`skill/<职业>/<转职阶数>/*.skl`，注册表 `skill/*.lst`（本机实证 8 个职业技能表 + `skilllist.lst`）；显示还要改 `clientonly/skilltree/*.co`。
- 怪物：`monster/**/*.etc` 的 `[ability category]` 段；批量改血量可动 `monster/monsterapcdifficultybonus.tbl`，每 5 个一组对应 5 档难度，血量是第 5 组，回避率组不要乱改。[8]
- 消耗品与材料：`stackable/**/*.stk`（本机实证 `stackable/stackable.lst` 存在）。

## 推荐研究顺序

1. **先备份**：正常停服后备份 `服务端/数据` 目录，以及两份 `Script.pvf`，记录 SHA256。
2. **先低风险**：改 `服务端/数据/monster_difficulty.ini` 的 `HpPercent`，重启服务端验证。
3. **导出明文**：用 PvfStudio2 导出一个 `.equ`，确认字段结构；再试 `.skl` 和 `.etc`。
4. **最小 PVF 改动**：只改一件装备的一个数值，回写封包，先替换客户端验证，再同步服务端。
5. **扩展到怪物与技能**：先 `.tbl` 全局倍率，再 `.etc` 单体属性，最后 `.skl`。
6. **建立补丁台账**：每次只改一个参数，记录原值、新值、路径、时间、验证结果与回滚方式。

## 风险与回滚

- 改 PVF 前必须停服；改完先确认能登录、频道不灰，再继续。
- `.equ` 保存后若体积从 KB 级掉到几百字节，说明语法写坏，直接用备份覆盖。
- 两端 PVF 都要同步改；当前两份结构不同，不要直接互换覆盖。
- 70ANI 与脚本明文转换交给工具处理，不手工改二进制。
- 所有操作限定本地单机；不用于在线账号、私服运营或未经授权传播。

### 参考来源

- [1] https://github.com/jingjing54007/pvfUtility
- [2] https://github.com/jingjing54007/pvfUtility/blob/master/readme.txt
- [3] https://github.com/heihuo000/DNF-PVF-file-Reference
- [4] https://github.com/Cec1c/PurpleMagic
- [5] https://github.com/Cec1c/ServerS5A3
- [6] https://dnf.arad.ink/thread-9698-1-1.html
- [7] https://www.pc6.com/softview/SoftView_725786.html
- [8] https://blog.aicq.icu/archives/adjusting-monster-attributes-in-taiwan-DNF-pvf
