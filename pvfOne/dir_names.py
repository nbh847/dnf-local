"""PVF 路径中文显示名映射。

用于 pvfOne 侧边栏显示：目录名、文件扩展名、常见具体文件的中文说明。
路径名仍是英文（PVF 内部真实路径），中文只是显示层。

中文名来源：
- 顶层目录：pvfStudio2 文件树截图实证
- 文件扩展名：DNF PVF 通用知识（equ=装备、skl=技能、mob=怪物…）
"""

from pathlib import Path

# 顶层目录中文名
DIR_NAMES = {
    'aicharacter': 'AI角色',
    'appendage': '状态APD',
    'aura': '光环',
    'character': '角色',
    'common': '公共',
    'creature': '宠物',
    'data': '数据',
    'dungeon': '副本',
    'equipment': '装备',
    'etc': '杂项配置',
    'event': '活动',
    'itemshop': '商城',
    'map': '地图',
    'monster': '怪物',
    'npc': 'NPC',
    'passiveobject': '被动对象',
    'pet': '宠物',
    'quest': '任务',
    'region': '地区',
    'sample': '示例',
    'skill': '技能',
    'stackable': '堆叠物',
    'town': '城镇',
    'worldmap': '世界地图',
    'stringtable': '字符串表',
}

# 二级目录中文名（跨顶层通用）
SUBDIR_NAMES = {
    'animation': '动画',
    'character': '角色',
    'common': '通用',
    'monster': '怪物',
    'npc': 'NPC',
    'weapon': '武器',
    'avatar': '装扮',
    'config': '配置',
    'script': '脚本',
    'image': '贴图',
    'sound': '音效',
    'item': '物品',
    'set': '套装',
}

# 扩展名中文说明
EXT_NAMES = {
    '.equ': '装备', '.skl': '技能', '.mob': '怪物', '.npc': 'NPC角色',
    '.etc': '配置表', '.tbl': '数据表', '.lst': '注册表', '.chn': '中文文本',
    '.ani': '动画', '.act': '动作', '.atk': '攻击信息', '.ptl': '粒子',
    '.lay': '动作层', '.obj': '被动对象', '.apd': '状态APD', '.utc': '用户技能',
    '.twn': '城镇', '.map': '地图', '.dgn': '副本', '.qst': '任务',
    '.stk': '堆叠物', '.cre': '宠物', '.vpc': 'NPC脚本', '.nut': '脚本',
    '.txt': '文本', '.bin': '二进制', '.img': '贴图', '.wav': '音效',
    '.dat': '数据', '.idx': '索引',
}

# 常见具体文件的中文说明（精确路径匹配）
FILE_NAMES = {
    'equipment/equipment.lst': '装备注册表',
    'equipment/equipment.chn.str': '装备中文名称表',
    'stackable/stackable.lst': '堆叠物注册表',
    'stackable/stackable.chn.str': '堆叠物中文名称表',
    'monster/monster.lst': '怪物注册表',
    'monster/monstername.lst': '怪物名称表',
    'town/town.lst': '城镇注册表',
    'map/map.lst': '地图注册表',
    'dungeon/dungeon.lst': '副本注册表',
    'quest/quest.lst': '任务注册表',
    'string.lst': '字符串表',
    'n_string.lst': '字符串索引',
    'stringtable.bin': '字符串表二进制',
    'etc/itemdropinfo_monster_hell.etc': '深渊怪物掉落概率表',
    'etc/itemdropinfo.etc': '掉落概率表',
    'etc/equipmentupgrade.etc': '装备升级配置',
}


def dir_display(segment: str, depth: int = 0) -> str:
    """目录段显示名：有映射则 '英文 · 中文'，否则原样。depth 用于选不同词典。"""
    table = DIR_NAMES if depth == 0 else SUBDIR_NAMES
    cn = table.get(segment.lower())
    return f'{segment} · {cn}' if cn else segment


def file_display(path: str) -> str:
    """文件显示名：精确路径 > 扩展名类型说明。"""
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
        '.nut': '#a0522d', '.chn': '#2e8b3a',
    }.get(ext, '#333333')
