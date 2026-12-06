# NPK 资源补丁机制与 Z 补丁研究（2026-12-06 实测）

## 核心问题：Z(去红X补丁).NPK 在服务端和客户端怎么运行（2026-12-06 补查）

**结论：这个 NPK 只在客户端运行，服务端完全不参与，也不需要上传或放置到服务端。**

本机实测证据：

1. **服务端没有任何 NPK 文件**：当前项目服务端 `S2A3单机版/服务端/` 下 `* .npk` 数量为 0；E 盘另一套 S2A3 服务端同样为 0。
2. **服务端程序没有 NPK 解析能力**：在核心 `s2a3_server.exe`、`s2a3_host.dll`、`s2a3_gm_web.dll`、`S2A3.ServerConsole.dll` 中搜索 `npk`/`NeoplePack`，命中为 0。（唯一带 `img` 字样的命中是 ImGui 图形界面库，与图片资源无关。）
3. **服务端只认 Script.pvf**：核心与 host 中反复出现 `Script.pvf`，并有 `validated against this Script.pvf when market starts` 这样的玩法校验字样；没有任何指向 `ImagePacks2` 的引用。
4. **客户端才认 NPK**：`DNF.exe` 里有 `ImagePacks2\` 路径和 `[CIGAManager][MessageProc]WM_RELOAD_ADVERTISE_NPK path:%s` 这类 NPK 重载消息；客户端 hook `s2a3_doll70.dll` 里有 `script.pvf` 和具体 img 路径，但没有任何服务端通信逻辑。

所以 `Z(去红X补丁).NPK` 的运行链路是：**只由客户端 DNF.exe 在启动时扫描 `ImagePacks2/` 加载，纯本地贴图替换，不影响服务端规则、不联网、不需要改 PVF。** 服务端连这个文件都不看。

## 追加 Z透明结算.NPK 的结论

**加入 `Z透明结算.NPK` 不需要改 PVF，也不需要改其他任何文件，更不需要动服务端。** 只要把文件复制到 `客户端/ImagePacks2/` 目录即可生效。本机已有一套完整客户端（E 盘 S2A3 单机版）就是这么装的：它的 `ImagePacks2` 比当前项目客户端只多这一个 NPK。

## 本机实证

### 两套客户端对比

| 项目 | 当前项目客户端 | E 盘 S2A3 单机版客户端 |
| --- | --- | --- |
| ImagePacks2 文件数 | 1054 | 1055 |
| 唯一差异 | 无 | 多 `Z透明结算.NPK` |
| 其他顶层结构 | 完全相同 | 完全相同 |

### Z 补丁文件

| 文件 | 位置 | 大小 | MD5 |
| --- | --- | --- | --- |
| `Z(去红X补丁).NPK` | 当前项目 `ImagePacks2/` | 120005 | `1670a78305bf239aea386e10dde4dcca` |
| `Z(去红X补丁).NPK` | E 盘客户端 `ImagePacks2/` | 120005 | `1670a78305bf239aea386e10dde4dcca`（一致） |
| `Z透明结算.NPK` | E 盘客户端 `ImagePacks2/` | 2762765 | `f45e35db4ac12f19287ce0ebc473ca55` |
| `Z透明结算.NPK` | 共享资源目录 | 2762765 | `f45e35db4ac12f19287ce0ebc473ca55`（一致） |

共享资源目录路径：`E:\MyGame\DNF\S2A3假人单机版-70\ACT12\其他大佬分享的\资源文件\`

### NPK 内部结构（本机解析实证）

用 Python 按 NPK 格式解析，两者的 SHA-256 校验**都匹配**，是合法包：

**Z(去红X补丁).NPK**：1 个 IMG
- `sprite/interface/base.img`（界面基础贴图，去红 X 就是改这个）

**Z透明结算.NPK**：12 个 IMG，全部在 `sprite/interface/newresult/`（新版结算界面）：
- `chn_even...`、`pcroompr...`
- `result.img`、`result2.img` 及多个 `result2_...` 变体
- `reward.img`

文件名解析在 `.img` 点号处截断，是解密脚本尾部处理问题，不影响「补丁作用于结算界面」的判断。

## NPK 是什么

NPK（`NeoplePack`）是 DNF 客户端的多媒体资源包格式，存放图片（IMG）或音频（OGG）。本项目的 NPK 都在 `客户端/ImagePacks2/`，是**贴图包**。

文件结构（社区逆向，本机解析验证通过）：

```
[魔数 16 字节 "NeoplePack_Bill\0"]
[IMG 数量 4 字节 uint32]
[IMG 索引表 N × 264 字节]   // 每项: 4 字节偏移 + 4 字节大小 + 256 字节加密文件名
[校验码 32 字节 SHA-256]
[IMG 数据区]
```

- **文件名加密**：256 字节密钥是 `puchikon@neople dungeon and fighter` + `DNF` 重复填充 + 末字节 0x00；明文文件名按位 XOR 密钥得到密文，解密是同样再 XOR 一次。本机用这个算法成功解出两个补丁的 IMG 路径。
- **校验码**：对 `[0, limit)` 做 SHA-256，`limit = ((20 + N×264) // 17) × 17`。校验不匹配时客户端把整个 NPK 视为无效、完全不加载。本机两个补丁的校验都匹配。

## 客户端怎么「指定」这个 NPK？（2026-12-06 补查）

**不需要任何配置指定，客户端是直接扫描 `ImagePacks2/` 目录加载所有 NPK。**

证据：

1. `客户端/localpackage.lst` 是一个带 `LST` 标记、含文件名 + 哈希 + 大小的**更新/校验清单**，里面列了 1183 个 NPK（官方自带资源），但**没有 `Z(去红X补丁).NPK`**。这个补丁不在任何清单里，却能在游戏里生效——说明它的加载不依赖清单。
2. `DNF.exe` 里有 `ImagePacks2\` 路径字符串和 `[CIGAManager][MessageProc]WM_RELOAD_ADVERTISE_NPK path:%s` 这类 NPK 重载消息，证明客户端是按目录扫描 + 路径加载。
3. 所以「指定」的方式就是**文件名和放置位置**：放在 `客户端/ImagePacks2/`，扩展名是 `.NPK`，客户端启动时就会自动加载。`Z` 前缀不是语法要求，只影响加载顺序（见下文）。

## 另外两个 ImagePacks 目录有没有用？（2026-12-06 补查）

客户端顶层有三个资源目录，**都是正式资源目录，不是没用**：

| 目录 | NPK 数 | localpackage.lst 中的记录 | 说明 |
| --- | --- | --- | --- |
| `ImagePacks/` | 1 | 有，1 个文件 | `sprite_interface.NPK`（55 MB），和 ImagePacks2 里同名文件内容不同（MD5 不同） |
| `ImagePacks2/` | 1053 | 有，1053 个文件 | 主资源目录，Z 补丁和绝大多数 NPK 在这里 |
| `ImagePacks4/` | 79 | 有，79 个文件 | 角色装备/时装类 NPK（枪手、鬼剑士等），体积较小（MB 级） |

证据：

1. `localpackage.lst` 里明确标注了三个目录（`ImagePacks`、`ImagePacks2`，还有 `ImagePacks3`、`ImagePacks4`、`lua_scripts`），各自带文件条目，说明它们都是客户端正式资源路径。
2. 三个目录的 NPK 文件头都是 `NeoplePack_Bill`，格式相同；用同一套 XOR 密钥都能解出 IMG 路径，SHA-256 校验都匹配。社区说的「ImagePacks4 是加密版」在这套 70 版本客户端上**不成立**，三个目录用同样格式。
3. `ImagePacks/` 和 `ImagePacks2/` 里都有 `sprite_interface.NPK` 但 MD5 不同，是两份不同的界面资源（可能分属不同版本/用途）。

**对 patch 的实操意义**：做贴图替换时，主要操作 `ImagePacks2/`。`ImagePacks/` 和 `ImagePacks4/` 也有资源，如果遇到某个贴图改了没生效，需要检查是否被这两个目录里的同名 IMG 覆盖。但日常加补丁（包括 Z 补丁）只需放 `ImagePacks2/`。

## 生效方式（为什么放进去就行）

1. 客户端启动时扫描 `ImagePacks2/` 下所有 `.NPK`，建立「资源路径 → 所在包」映射。
2. **同名 IMG，后加载的覆盖先加载的**。加载顺序按文件名字符编码排序，与放入时间无关。
3. `Z` 前缀没有特殊语法含义，只是利用字典序：`Z` 在字母里靠后，让补丁排到扫描序列末尾，从而在资源冲突时覆盖官方原包和其他补丁。这是「Z 补丁」名称的由来。
4. 覆盖以 IMG 为单位：透明结算只改 `sprite/interface/newresult/` 下的结算贴图，不影响其他资源。去红 X 改 `sprite/interface/base.img`。
5. 新放入的 NPK 要**完全退出客户端再重进**才会读取；运行中资源目录会被锁定。

## 怎么加入 Z透明结算.NPK

1. 确认游戏已完全退出。
2. 复制 `E:\...\其他大佬分享的\资源文件\Z透明结算.NPK` 到 `S2A3单机版/客户端/ImagePacks2/`。
3. 重新登录游戏，查看结算界面是否变透明。
4. 不需要改 `Script.pvf`、不需要改 `localpackage.lst`、不需要改任何配置——本机另一套客户端就是唯一差异为这一个文件，证明单文件复制即可。

## 注意事项与风险

- **加载顺序有社区争议**：多数资料说「文件名靠后的后读覆盖」，少数老教程说相反。稳妥做法是自己实测：同时装两个改同一资源的包，一个 Z 开头一个 0 开头，进游戏看谁生效。本项目当前 `Z透明结算` 与 `Z(去红X补丁)` 改的是不同 IMG 路径，理论上不冲突。
- 避免中文文件名、空格、括号等特殊字符可能导致的排序异常（但本机两个 Z 补丁都是中文名且能正常用，说明这套客户端接受中文名）。
- 不要改 `.NPK` 后缀；重打包必须重算 SHA-256 校验码，否则整包被忽略。
- 客户端版本更新可能改变 IMG 路径或帧数，导致补丁白块/红叉，需要换对应版本补丁。
- 这些是本地客户端贴图修改，不涉及服务端，但用于在线账号时可能触发反作弊，请仅在本机单机环境使用。

## 相关文件

- `S2A3单机版/客户端/ImagePacks2/Z(去红X补丁).NPK`
- 待加入：`E:\MyGame\DNF\S2A3假人单机版-70\ACT12\其他大佬分享的\资源文件\Z透明结算.NPK`
- PvfStudio2 工具内置 NPK 管理器（`NpkManagerDialog`），可浏览 NPK 内 IMG 索引

### 参考来源

- [1] https://github.com/hooyantsing/npk-api
- [2] https://github.com/langresser/dnfextrator
- [3] http://hooyantsing.github.io/0x000D-%E6%8F%AD%E7%A7%98NPK%E6%96%87%E4%BB%B6%E6%95%B0%E6%8D%AE%E7%BB%93%E6%9E%84
- [4] https://www.likecs.com/show-203789951.html
