# PVF 内容地图（基于本机备份副本实测）

> 研究对象：`S2A3单机版/pvf-backup/Script.pvf`（服务端 PVF 的完整副本，SHA256 `7e644bd10b62bbd91d0a3feb998e28d96c131cb8372b4ffd763f0bf75d961c8e`）。原 PVF 未改动。工具 PvfStudio2 打开该副本后生成的缓存作为一手证据。

## 怎么读到的

用 PvfStudio2 命令行传路径打开备份副本，工具在 `data/cache/` 生成 `displayname-<pid>.db` 和 `nut-<pid>.db`。`meta` 表确认 `source_pvf_path` 指向备份副本、`build_state=ready`。从缓存的 `lst_files`、`equipment_part_sets` 表读到了真实内部结构；工具自带的知识库 SQLite 提供了 37 篇 PVF 内容说明文档。

## 缓存里实证到的目录（60 个 .lst）

按类别归纳：

- 装备：`equipment/equipment.lst`
- 技能：`skill/skilllist.lst`、`skill/swordmanskill.lst`、`skill/fighterskill.lst`、`skill/gunnerskill.lst`、`skill/mageskill.lst`、`skill/priestskill.lst`、`skill/thiefskill.lst`、`skill/atfighterskill.lst`、`skill/atgunnerskill.lst`，以及 `skillname0.lst`--`skillname5.lst`
- 怪物：`monster/monster.lst`、`monstername.lst`
- 物品：`stackable/stackable.lst`、`itemname.lst`、`itemshop/itemshop.lst`
- 城镇/地图/副本：`town/town.lst`、`map/map.lst`、`stagemap/stagemap.lst`、`dungeon/dungeon.lst`、`worldmap/worldmap.lst`、`region/region.lst`
- 角色/宠物：`character/character.lst`、`character/expertjob.lst`、`pet/pet.lst`、`creature/creature.lst`、`avatar` 相关
- NPC/任务：`npc/npc.lst`、`npcname.lst`、`quest/quest.lst`、`quest/epicquest.lst`、`quest/trainingquest.lst`
- 其他：`aicharacter/`、`aura/`、`appendage/`、`passiveobject/`、`etc/`（vendingmachine、towerlist、eventcharacter、superman）、`string.lst`

## 装备套装实证（74 条）

`equipment_part_sets` 表列出 74 条套装入口，路径形如 `equipment/character/partset/upperset.equ`、`rareset.equ`、`2choroset1.equ`--`2choroset18.equ` 等，证明 `equipment/character/partset/` 下有一整套防具套装文件。

## PVF 里的内容体系（工具知识库 37 篇文档）

工具自带知识库把 PVF 内容分成这些领域，每篇都标注「静态结构 + 运行时验证边界」：

**核心数据类**
- `equipment-overview`：装备基础显示、品质、职业限制、属性、套装、特殊效果入口；关键标签 `[grade]`、`[rarity]`、`[minimum level]`、`[usable job]`
- `skill-overview` / `skill-parameters-overview`：技能入口、学习条件、冷却、动作、等级数据；`[cool time]`、`[static data]`、`[level info]`、`[level property]`
- `monster-overview`：怪物属性、AI 入口、动作、攻击、掉落；`[level]`、`[HP MAX]`、`[MP MAX]`、`[category]`
- `stackable-overview`：可堆叠物（消耗品、材料）
- `character-job-overview`：角色、职业、成长类型
- `avatar-creature-overview`：Avatar、Aura、Creature
- `npc-shop-overview`：NPC 商店与 ItemShop
- `quest-reward-overview`：任务、掉落、奖励

**机制/脚本类**
- `act-mechanism-overview`：ACT 动作脚本
- `ani-animation-overview`：ANI 动画与帧级盒结构
- `atk-attackinfo-overview`：攻击信息
- `apc-ai-overview`：APC、AI 与 Key Stream
- `obj-passiveobject-overview` / `passiveobject-attack-chain`：被动对象与攻击链
- `nut-runtime-api-overview`：NUT 运行时脚本与 API
- `dungeon-difficulty-hellparty-overview`、`dungeon-map-world-overview`：副本、难度、地图入口
- `economy-event-overview`：经济、事件、服务器参数
- `client-resources-overview`：客户端资源、UI、音频
- `text-localization-overview`：文本、StringLink、编码

**结构/安全类**
- `lst-registry-overview`：LST 注册表机制（数字 ID 必须按字段上下文选对应 registry，不能跨 registry 套用）
- `pvf-path-overview`：常见路径模式
- `pvf-tags-overview`：标签语义边界
- `safe-*`（5 篇）：当前 PVF 证据要求、StringTable 保护、运行时验证边界、应用前校验
- `structured-change-procedure`、`dependency-closure-procedure`：修改流程与依赖闭合

## 关键认知（来自知识库的硬约束）

1. 数字 ID 没有跨 registry 的全局含义，必须在匹配字段上下文的 registry 里解析。
2. 单个标签/文件名/路径存在，不等于运行时一定执行；零搜索结果也不等于机制不存在。
3. 双数值字段（冷却、消耗 MP 等）要保留完整值对，不能压成单值。
4. `[level info]` 的列义只在具体技能具体版本有意义，不能跨技能套用。
5. StringTable / StringLink 的物理索引不得手工分配，必须由校验过的后端事务处理。
6. 知识库描述的是 Legacy PVF 通用结构，不代表当前打开的文件一定有同样内容——回答具体问题必须读当前文件证据。

## 装备文件正文实证（2026-12-06 导出成功）

通过 Win32 模拟操作 PvfStudio2 的「提取文件」对话框，已把 `equipment/` 整棵子树导出到 `.tmp/pvf-export/`，共 **121454 个文件**，脚本以明文 `.equ` 形式落地。这验证了工具能真正解出 PVF 内部脚本正文。

样本 1：`equipment/character/common/amulet/brch_crystal.equ`（普通护符）

```text
[name] <3::name_20040>
[name2] <3::name2_20040>
[grade] 33
[attach type] `[free]`
[item group name] `amulet`
[rarity] 1
[weight] 400
[usable job]
`[all]`
[/usable job]
[minimum level] 33
[icon] `Item/IconAcc.img` 30
[field image] `Item/FieldImage.img` 6
[equipment type] `[amulet]` 18
[price] 26400
[value] 21120
[cool time] 10000
[magical attack] +13
[magical defense] +31
[equipment magical defense] +2640 +2640
[move wav] `NECKLACE_TOUCH`
```

样本 2：`equipment/character/partset/2choroset1.equ`（套装效果），含多段 `[piece set ability]` 3/6/9，每段 `[skill data up]` 用 `` `[swordman]` 38 `[dungeon type]` `[level]` 0 `+` 5000 `` 这样的形式给指定职业技能加等级/冷却/静态参数。

**关键观察**：名称是 `<3::name_20040>` 这样的字符串池引用，不是明文汉字；数值字段如 `[magical attack] +13` 可直接定位修改。这印证了知识库里「StringTable 索引不得手工分配」「数值要按具体字段父块修改」的约束。

## 技能与怪物样本实证（2026-12-06）

又导出 `sample/` 目录（32 个官方示例文件）到 `.tmp/pvf-export-skill/`，包含 `skillsample.skl`、`monstersample.mob`、`equipmentsample.equ` 等。技能样本的关键字段：

- `[cool time] 1000 2000`：双数值（第 1 级、最终级），单位毫秒——印证知识库「双数值字段不能压成单值」。
- `[consume MP] 10.0 300.0`、`[casting time] 1000 500`、`[level info]` 首行 `2` 是列数而非第 1 级数据，后面才是 `1 20`、`2 30` 等级行。
- `[pre required skill]`、`[purchase cost]`、`[static data]`、`[level property]` 分别对应前置技能、学习消耗、静态参数表、说明映射。
- 名称仍是字符串池引用（如 `<3::name_20040>`），技能样本里直接写反引号汉字是示例文件形态，实际技能以 registry 解析为准。

怪物样本 `[HP MAX] 1000 3000`、`[level] 10 30` 同样是「低级 / 高级」双数值；`[ability category]` 段含 `[ATTACK_SPEED]`、`[HP MAX]` 等属性条目。

注意：工具默认编码是 KR（韩文），导出的注释里韩文仍显示为乱码方块，但字段结构和数值完整可读。

## 还没做到的

- 本轮只导出了 `equipment/` 子树和 `sample/` 示例目录。真实的技能目录（`skill/`）、怪物目录（`monster/`）若要看实际数值，需要重新在提取对话框里选择对应顶层节点（上次双击 skill 只加进了它的 `sample` 子节点）。
- 导出目录 `.tmp/pvf-export/` 属研究临时产物，不入 Git。
- 尚未实际修改并回写 PVF；修改流程要按 `02-PVF修改研究路线.md` 的备份与台账纪律执行。

## 相关文件

- `S2A3单机版/pvf-backup/Script.pvf`（研究副本，未改动）
- PvfStudio2 工具目录：`E:\MyGame\DNF\S2A3假人单机版-70\ACT12\其他大佬分享的\资源文件\【PVF工具】最适配A12-PvfStudio2 正式版\ReleasePvfStudio2`
- 工具知识库：`...\ReleasePvfStudio2\data\knowledge\pvf-knowledge-*.sqlite3`
