# PVF 文本本地化机制：韩文原文 → 游戏内中文

调查日期：2026-12-08。起因：pvfOne 打开 `skillname5.lst` 显示韩文技能名（`C4 원격조작`、`G-1 코로나`），但游戏内显示中文。需解释差异来源。

## 结论

PVF 内部存的是**多语言字符串表 + 原文**，游戏运行时按语言读取对应表显示中文。pvfOne 直接显示 PVF 原文，所以看到韩文。

## 证据链（基于 S2A3-Modified/Script.pvf 实证）

### 1. `string.lst`：字符串文件注册表

位于 PVF 根目录，769 字节，cp949 编码。内容登记 21 个多语言字符串文件的编号：

```text
0    `Character/Character.chn.str`
1    `Common/Common.chn.str`
2    `Dungeon/Dungeon.chn.str`
3    `equipment/equipment.chn.str`
...
12   `Skill/Skill.chn.str`
```

注释明确：「고유번호 `파일이름`」（唯一编号 → 文件名）。游戏按编号把 `.chn.str` 作为中文字符串池。

### 2. `.chn.str` / `.kor.str` / `.jpn.str`：三套语言表

PVF 内共 55 个 `.str` 文件，每个模块有 3 种语言：

- `skill/skill.kor.str`（599814 字节，**cp949 编码**）：韩文原文
  - `name_14910>백스텝`（后跳）
  - `explain_14915>약간 뒤로 뛰어서 적의 공격을 피한다`
- `skill/skill.chn.str`（547803 字节，**GBK / gbk18030 编码**）：中文翻译 ← **游戏显示中文的来源**
  - `name_14910>后跳`
  - `explain_14915>    使自身向后方小跳并避开敌人的攻击`
- `skill/skill.jpn.str`（71798 字节）：日文表

两者条目一一对应（各 534 条 `name_*/explain_*` 键），实测：

| 键 | 韩文 (kor) | 中文 (chn) |
| --- | --- | --- |
| `name_14910` | 백스텝 | 后跳 |
| `name_14950` | 캔슬 백스텝 | 强制 - 后跳 |
| `name_14960` | 캔슬 원인치 펀치 | 强制 - 寸拳 |
| `explain_14915` | 약간 뒤로 뛰어서... | 使自身向后方小跳并避开敌人的攻击 |

### 3. pvfOne 为何显示韩文

pvfOne 的 `read_text()` 默认 cp949 解码，直接显示 PVF 文件原文：

- `skillname5.lst` 每行是 `` `韩文技能名` 数字ID ``，如 `` `C4 원격조작` 77 ``
- 这些是韩文原文 + 本地 ID，游戏侧通过 ID/名称引用 `.chn.str` 显示中文
- pvfOne 不做本地化查表，所以显示韩文

## 技能名翻译的完整映射链尚未打通

尝试把 `skillname*.lst` 的韩文名映射到 `skill.chn.str` 中文名：

- 少部分能直接命中：如 `Ex-S 바이퍼` → `name_16445` → `Ex-S毒蛇炮`
- 大部分命中不了：`C4 원격조작`、`G-1 코로나`、`FM-92 mk2 랜서` 等在 chn.str 里找不到同名条目

原因：`skillname*.lst` 用的是另一套编号体系（小数字 ID 如 77、29、79），不是 `.chn.str` 的 5 位 `name_XXXXX` 键。完整映射还需理解 LST 注册表与技能脚本的引用关系（属于 03 号笔记提到的「数字 ID 必须在匹配字段上下文的 registry 里解析」约束）。

**当前决定**：不在 pvfOne 里强行做技能名汉化——映射链不完整会导致一半中文一半韩文，反而更乱。保留 PVF 原文显示，本笔记记录机制供后续研究。

## pvfOne 读取编码建议

不同 `.str` 文件编码不同，读取时按后缀选择：

- `.kor.str` → cp949
- `.chn.str` → **gbk**（关键：不是 cp949、也不是 UTF-8）
- `.jpn.str` → Shift-JIS（未实测）
