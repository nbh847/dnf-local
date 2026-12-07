"""PVF 顶层目录中文显示名映射。

来自 pvfStudio2 文件树中观察到的显示名（截图实证），用于 pvfOne 侧边栏显示。
路径名仍是英文（PVF 内部真实路径），中文名只是显示层。
"""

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
    'etc': '杂项文件',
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
    'stackable': '可堆叠物',
    'town': '城镇',
    'worldmap': '世界地图',
    'stringtable': '字符串表',
    'stringtable.bin': '字符串表',
}


def display_name(segment: str) -> str:
    """返回段的显示名：有中文映射则 '英文 中文'，否则原样。"""
    cn = DIR_NAMES.get(segment.lower())
    return f'{segment} {cn}' if cn else segment
