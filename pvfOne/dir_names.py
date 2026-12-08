"""PVF 路径中文说明映射。

用于 pvfOne 侧边栏显示：说明列要解释「这个目录/文件具体是干什么的」，
不是简单贴一个类型标签（如「目录」「文本」「注册表」）。
路径名保持英文（PVF 内部真实路径），中文只是显示层。

中文说明来源：
- DNF PVF 通用结构知识 + 本项目 docs/research 实证
- 顶层目录说明经过校验：只写能从 PVF 内容观察到的职责
"""

from pathlib import Path

# 顶层目录：中文名 + 职责说明
DIR_NAMES = {
    'aicharacter': 'AI角色 · NPC 战斗/行为脚本',
    'appendage': '状态APD · 角色状态/增益效果参数',
    'aura': '光环 · 光环类装扮属性',
    'character': '角色 · 职业基础参数与技能树',
    'common': '公共 · 跨模块共用的基础数据',
    'creature': '宠物 · 宠物属性与技能',
    'data': '数据 · 通用数据表',
    'dungeon': '副本 · 地下城地图、难度与掉落',
    'equipment': '装备 · 武器防装属性与装扮',
    'etc': '杂项配置 · 掉落概率/难度等玩法参数',
    'event': '活动 · 限时活动相关配置',
    'itemshop': '商城 · 商城物品与礼包配置',
    'map': '地图 · 地图布局、关卡与怪物配置',
    'monster': '怪物 · 怪物属性、AI 与掉落',
    'npc': 'NPC · NPC 外观、对话与行为',
    'passiveobject': '被动对象 · 召唤物/陷阱等实体',
    'pet': '宠物 · 宠物系统数据',
    'quest': '任务 · 主线/支线任务定义',
    'region': '地区 · 区域与地图分区',
    'sample': '示例 · 模板与示例文件',
    'skill': '技能 · 技能脚本、等级与中文名表',
    'stackable': '堆叠物 · 消耗品/材料等可堆叠物品',
    'town': '城镇 · 城镇入口、NPC 位置与功能',
    'worldmap': '世界地图 · 大地图区域与移动',
    'stringtable': '字符串表 · 多语言文本池',
    'stagemap': '阶段地图 · 关卡阶段配置',
    'ui': '界面 · UI 布局与图标配置',
}

# 二级目录：中文名 + 职责说明
SUBDIR_NAMES = {
    'animation': '动画 · 序列帧动画数据',
    'character': '角色 · 按职业分类的数据',
    'common': '通用 · 各职业共用部分',
    'monster': '怪物 · 怪物相关资源',
    'npc': 'NPC · NPC 相关资源',
    'weapon': '武器 · 按武器类型分类',
    'avatar': '装扮 · 时装外观部件',
    'config': '配置 · 参数设置',
    'script': '脚本 · NUT 脚本逻辑',
    'image': '贴图 · 图像资源',
    'sound': '音效 · 声音资源',
    'item': '物品 · 物品条目',
    'set': '套装 · 套装组合配置',
    # 以下按 PVF 实际内容核对，其余子目录名（多为具体怪物/地图名）留空
    'actionobject': '动作对象 · 可交互实体/机关',
    'ai': 'AI 行为 · 思考模式与技能判断',
    'cash': '商城物品 · 点券/礼包类道具',
    'creature': '生物 · 宠物与召唤生物',
    'effect': '特效 · 粒子与效果动画',
    'emblem': '徽章 · 技能/属性徽章',
    'etc': '杂项 · 其他配置与资源',
    'event': '活动 · 限时活动配置与物品',
    'inventory': '背包 · 背包/物品栏界面',
    'mapobject': '地图对象 · 陷阱/机关等对象',
    'material': '材料 · 合成/制作材料',
    'professional': '职业物品 · 附魔珠/药水/傀儡',
    'quest': '任务 · 任务与任务物品',
    'recipe': '配方 · 装备制作配方',
    'sample': '示例 · 模板与示例文件',
    'skill': '技能数据 · 职业技能配置',
    'spirit': '幻灵 · 精灵类攻击与特效',
    'ui': '界面 · UI 布局与配置',
}

# 扩展名：中文名 + 职责说明（替换原来的「目录/文本/注册表」标签）
EXT_NAMES = {
    '.equ': '装备定义 · 属性/等级/外观',
    '.skl': '技能脚本 · 技能效果与等级参数',
    '.mob': '怪物定义 · 属性/AI/掉落',
    '.npc': 'NPC 定义 · 外观/对话/行为',
    '.etc': '参数表 · 掉落/难度等玩法配置',
    '.tbl': '数据表 · 数值/等级/概率表',
    '.lst': '名称/注册列表 · 字符串到 ID 的映射',
    '.chn': '中文字符串表 · GBK 编码的本地化文本',
    '.kor': '韩文字符串表 · 原始韩文文本',
    '.jpn': '日文字符串表 · 日文文本',
    '.str': '字符串表 · 多语言文本条目',
    '.ani': '动画数据 · 序列帧',
    '.act': '动作数据 · 角色动作指令',
    '.atk': '攻击信息 · 攻击判定与伤害',
    '.ptl': '粒子效果 · 特效粒子',
    '.lay': '动作层 · 动画分层',
    '.obj': '被动对象 · 召唤物/装置定义',
    '.apd': '状态APD · 增益/减益状态',
    '.utc': '用户技能 · 自定义技能',
    '.twn': '城镇入口 · 城镇地图连接点',
    '.map': '地图数据 · 关卡布局',
    '.dgn': '副本数据 · 地下城配置',
    '.qst': '任务定义 · 任务流程与奖励',
    '.stk': '堆叠物 · 可堆叠物品定义',
    '.cre': '宠物 · 宠物数据',
    '.vpc': 'NPC脚本 · NPC 逻辑',
    '.nut': 'NUT脚本 · Squirrel 运行时脚本',
    '.txt': '文本说明 · 说明文档/提示',
    '.bin': '二进制数据',
    '.img': '贴图 · 图像资源',
    '.wav': '音效 · 声音资源',
    '.dat': '数据文件',
    '.idx': '索引文件',
    '.key': '按键配置 · 连招/技能键位',
    '.til': '地图瓦片 · 地图组成单元',
    # 以下按 PVF 实际内容核对；未确认的扩展名留空
    '.ai': 'AI行为脚本 · 思考/技能判断模式',
    '.als': '动画列表 · 动画引用与组合',
    '.aic': 'AI角色配置 · 角色 AI 参数',
    '.stk': '堆叠物 · 物品属性/等级/堆叠',
    '.wrd': '场景脚本 · 环境/房间逻辑',
    '.gdata': '引导数据 · 新手引导页面配置',
    '.shp': '商店配置 · NPC 商店与售卖物品',
    '.sd': '技能/界面数据 · 详细参数与 UI 配置',
    '.rtf': 'RTF 文档 · 格式说明文档',
    '.chr': '角色定义 · 职业与成长类型',
    '.ui': '界面数据 · UI 布局配置',
}

# 常见具体文件的中文说明（精确路径匹配，优先级最高）
FILE_NAMES = {
    'string.lst': '字符串文件注册表 · 编号到 .chn/.kor/.jpn 文件名',
    'equipment/equipment.lst': '装备注册表 · 装备名到 ID 的映射',
    'equipment/equipment.chn.str': '装备中文名称表 · GBK 编码',
    'stackable/stackable.lst': '堆叠物注册表',
    'stackable/stackable.chn.str': '堆叠物中文名称表',
    'monster/monster.lst': '怪物注册表',
    'monster/monstername.lst': '怪物名称表',
    'town/town.lst': '城镇注册表',
    'map/map.lst': '地图注册表',
    'dungeon/dungeon.lst': '副本注册表',
    'quest/quest.lst': '任务注册表',
    'skill/skill.chn.str': '技能中文名称表 · 游戏显示的中文技能名来源',
    'skill/skill.kor.str': '技能韩文原文表',
    'n_string.lst': '字符串索引',
    'stringtable.bin': '字符串表二进制',
    'etc/itemdropinfo_monster_hell.etc': '深渊怪物掉落概率表',
    'etc/itemdropinfo.etc': '掉落概率表',
    'etc/equipmentupgrade.etc': '装备升级配置',
    # 根目录名称表（名称 → ID），按 PVF 实际内容核对
    'aicharactername.lst': 'AI角色名称表 · 韩文名到 ID',
    'itemname.lst': '物品名称表 · 韩文名到 ID',
    'monstername.lst': '怪物名称表 · 韩文名到 ID',
    'npcname.lst': 'NPC名称表 · 韩文名到 ID',
    'passiveobjectname.lst': '被动对象名称表 · 韩文名到 ID',
    'skillname0.lst': '技能名称表 0 · 韩文名到 ID',
    'skillname1.lst': '技能名称表 1 · 韩文名到 ID',
    'skillname2.lst': '技能名称表 2 · 韩文名到 ID',
    'skillname3.lst': '技能名称表 3 · 韩文名到 ID',
    'skillname4.lst': '技能名称表 4 · 韩文名到 ID',
    'skillname5.lst': '技能名称表 5 · 韩文名到 ID',
    # 根目录注册表 / 配置 / 文档
    'japlotalcommander_scriptlist.txt': '脚本文件列表 · 编号到脚本路径',
    'korlotalcommander_scriptlist.txt': '脚本文件列表 · 编号到脚本路径',
    'lst file control for international.txt': '国际版脚本配置 · 各国追加脚本说明',
    'howtoaddstring.txt': '字符串添加说明 · 多语言写法文档',
    'howtostringadd.txt': '字符串添加说明 · 多语言写法文档',
}


def dir_display(segment: str, depth: int = 0) -> str:
    """目录段显示名：有映射则 '英文 · 中文说明'，否则原样。"""
    table = DIR_NAMES if depth == 0 else SUBDIR_NAMES
    cn = table.get(segment.lower())
    return f'{segment} · {cn}' if cn else segment


def file_display(path: str) -> str:
    """文件显示名：精确路径 > 扩展名说明。"""
    name = path.rsplit('/', 1)[-1]
    exact = FILE_NAMES.get(path.lower())
    if exact:
        return f'{name} · {exact}'
    ext = Path(name).suffix.lower()
    cn = EXT_NAMES.get(ext)
    return f'{name} · {cn}' if cn else name


def ext_color(path: str) -> str:
    """按扩展名返回颜色，用于树节点着色。"""
    ext = Path(path).suffix.lower()
    return {
        '.equ': '#1a6fb0', '.skl': '#2e8b3a', '.mob': '#b03030',
        '.etc': '#8a6d1a', '.tbl': '#8a6d1a', '.lst': '#6a3fa0',
        '.ani': '#20808a', '.act': '#20808a', '.atk': '#20808a',
        '.nut': '#a0522d', '.chn': '#2e8b3a', '.str': '#2e8b3a',
    }.get(ext, '#333333')
