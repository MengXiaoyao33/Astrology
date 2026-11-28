"""
星盘性格分析模块统一入口（支持 1.0 经典版 与 2.0 升级版切换）
输入：planet_info（行星和轴信息），asteroid_info（小行星和虚点信息），
      house_table（宫位信息），body_aspects（相位信息），version（"1.0" 或 "2.0"）
输出：{ relative_traits: { trait: { score, label } }, extra_traits: { trait: score } }
"""

from personality_v1 import calculate_personality as calculate_personality_v1
from personality_v2 import calculate_personality as calculate_personality_v2


def calculate_personality(planet_info, asteroid_info, house_table, body_aspects, version="2.0", is_day=None):
    """按指定版本分发性格分析计算，默认使用 2.0 升级版"""
    ver = str(version).strip() if version is not None else "2.0"
    if ver == "1.0":
        return calculate_personality_v1(planet_info, asteroid_info, house_table, body_aspects)
    return calculate_personality_v2(planet_info, asteroid_info, house_table, body_aspects, is_day=is_day)
