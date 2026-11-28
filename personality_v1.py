"""
性格分析模块，基于星盘数据计算16组相对性格和10个额外性格得分
输入：planet_info（行星和轴信息），asteroid_info（小行星和虚点信息），
      house_table（宫位信息），body_aspects（相位信息）
输出：{ relative_traits: { trait: { score, label } }, extra_traits: { trait: score } }
"""


import re
from itertools import combinations

# 星座分类
FIRE_SIGNS = ["白羊座", "狮子座", "射手座"]
AIR_SIGNS = ["双子座", "天秤座", "水瓶座"]
EARTH_SIGNS = ["金牛座", "处女座", "摩羯座"]
WATER_SIGNS = ["巨蟹座", "天蝎座", "双鱼座"]

def extract_sign_name(sign_string):
    """从format_degree的输出（如'白羊座♈0º30′'）提取星座名称（如'白羊座'）"""
    if not sign_string or not isinstance(sign_string, str):
        return ""
    try:
        match = re.search(r"([\u4e00-\u9fff]+)", sign_string)
        if match:
            return match.group(1)
        return sign_string.strip()
    except Exception:
        return sign_string

def extract_aspect_info(aspect_string):
    """从aspect字段（如'Sun 合相 Jupiter'）提取相位信息，返回{point1, point2, aspect_type}"""
    if not aspect_string or not isinstance(aspect_string, str):
        return {"point1": "", "point2": "", "aspect_type": ""}
    try:
        parts = aspect_string.strip().split()
        if len(parts) != 3:
            return {"point1": "", "point2": "", "aspect_type": ""}
        point1, aspect_type, point2 = parts
        return {
            "point1": point1,
            "point2": point2,
            "aspect_type": aspect_type
        }
    except Exception:
        return {"point1": "", "point2": "", "aspect_type": ""}

def score_extrovert_introvert(planet_info, asteroid_info, house_table, body_aspects):
    """计算外向 vs 内向得分，基于星盘数据"""
    score = 4.0  # 基础分，设置为3.0以平衡外向/内向（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "mars_venus": 2.0,      # 火星与金星状态
        "aspect_energy": 3.0,   # 相位能量
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("asc_fire", "上升星座在火象星座",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in FIRE_SIGNS, 2.5, "core_signs"),
        ("asc_air", "上升星座在风象星座",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in AIR_SIGNS, 1.0, "core_signs"),
        ("asc_water", "上升星座在水象星座",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in WATER_SIGNS, -1.0, "core_signs"),
        ("asc_earth", "上升星座在土象星座",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in EARTH_SIGNS, -2.0, "core_signs"),
        ("sun_fire", "太阳星座在火象星座",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Sun"), 1.0, "core_signs"),
        ("sun_air", "太阳星座在风象星座",
         lambda: any(extract_sign_name(p[1]) in AIR_SIGNS for p in planet_info if p[0] == "Sun"), 0.5, "core_signs"),
        ("sun_water", "太阳星座在水象星座",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Sun"), -0.5, "core_signs"),
        ("sun_earth", "太阳星座在土象星座",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS for p in planet_info if p[0] == "Sun"), -1.0, "core_signs"),
        ("moon_fire", "月亮星座在火象星座",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Moon"), 1.0, "core_signs"),
        ("moon_air", "月亮星座在风象星座",
         lambda: any(extract_sign_name(p[1]) in AIR_SIGNS for p in planet_info if p[0] == "Moon"), 0.5, "core_signs"),
        ("moon_water", "月亮星座在水象星座",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Moon"), -0.5, "core_signs"),
        ("moon_earth", "月亮星座在土象星座",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS for p in planet_info if p[0] == "Moon"), -1.0, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("personal_active_house", "个人行星在1/5/11宫",
         lambda: sum(0.5 for p in planet_info if p[0] in ["Sun", "Moon", "Mercury", "Venus", "Mars"] and p[2] in ["1宫", "5宫", "11宫"]), None, "house_activity"),
        ("personal_inactive_house", "个人行星在4/8/12宫",
         lambda: sum(-0.5 for p in planet_info if p[0] in ["Sun", "Moon", "Mercury", "Venus", "Mars"] and p[2] in ["4宫", "8宫", "12宫"]), None, "house_activity"),
        ("mercury_7_10_house", "水星在7/10宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] in ["7宫", "10宫"]), None, "house_activity"),
        # 3. 火星与金星状态（最高2分）
        ("mars_fire_air", "火星在火象/风象星座",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS + AIR_SIGNS for p in planet_info if p[0] == "Mars"), 1.0, "mars_venus"),
        ("mars_earth_water", "火星在土象/水象星座",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS + WATER_SIGNS for p in planet_info if p[0] == "Mars"), -0.5, "mars_venus"),
        ("venus_fire_air", "金星在火象/风象星座",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS + AIR_SIGNS for p in planet_info if p[0] == "Venus"), 1.0, "mars_venus"),
        ("venus_earth_water", "金星在土象/水象星座",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS + WATER_SIGNS for p in planet_info if p[0] == "Venus"), -0.5, "mars_venus"),
        # 4. 相位能量（最高3分）
        ("personal_jupiter_uranus_conj_trine", "个人行星+上升与木星/天王星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Asc"] and
                         info["point2"] in ["Jupiter", "Uranus"] and
                         info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Asc"] and
                         info["point1"] in ["Jupiter", "Uranus"] and
                         info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("sun_asc_jupiter_uranus_sextile", "太阳/上升与木星/天王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Sun", "Asc"] and
                         info["point2"] in ["Jupiter", "Uranus"] and
                         info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Sun", "Asc"] and
                         info["point1"] in ["Jupiter", "Uranus"] and
                         info["aspect_type"] == "六分相")), None, "aspect_energy"),
        ("personal_saturn_neptune_pluto_conj_square_opp", "个人行星+上升与土星/海王星/冥王星合相/四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Asc"] and
                         info["point2"] in ["Saturn", "Neptune", "Pluto"] and
                         info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Asc"] and
                         info["point1"] in ["Saturn", "Neptune", "Pluto"] and
                         info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_energy"),
        ("mercury_mars_conj", "水星合相火星",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        # 5. 补充规则（最高2分）
        ("north_node_leo_7th", "北交点在狮子座第七宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "7宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("fortune_aries_3rd", "宿命点在白羊座第三宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Vertex"), 2.0, "supplemental"),
        ("north_node_aries_7th", "北交点在白羊座第七宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "7宫" for p in asteroid_info if p[0] == "North_node"), 1.0, "supplemental"),
        ("ceres_gemini_3rd", "谷神星在双子座第三宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Ceres"), 1.0, "supplemental"),
        ("south_node_cancer_4th", "南交点在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "South_node"), -2.0, "supplemental"),
        ("chiron_cancer_4th", "凯龙星在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Chiron"), -2.0, "supplemental"),
        ("vesta_capricorn_12th", "灶神星在摩羯座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "12宫" for p in asteroid_info if p[0] == "Vesta"), -1.0, "supplemental"),
        ("lilith_scorpio_12th", "莉莉丝在天蝎座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" and p[2] == "12宫" for p in asteroid_info if p[0] == "Lilith"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "外向" if score > 5 else "内向"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

# 其他相对性格函数框架（固定 4 分）
def score_passionate_calm(planet_info, asteroid_info, house_table, body_aspects):
    """计算热情 vs 冷静得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡热情/冷静（5分为分界）
    max_scores = {
        "core_signs": 5.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_energy": 3.0,   # 相位能量
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高5分）
        ("moon_venus_fire", "月亮/金星在火象星座",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Moon", "Venus"] and extract_sign_name(p[1]) in FIRE_SIGNS), None, "core_signs"),
        ("moon_venus_earth", "月亮/金星在土象星座",
         lambda: sum(-2.0 for p in planet_info if p[0] in ["Moon", "Venus"] and extract_sign_name(p[1]) in EARTH_SIGNS), None, "core_signs"),
        ("asc_leo", "上升星座在狮子座",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "狮子座", 1.0, "core_signs"),
        ("moon_aries", "月亮在白羊座",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Moon"), 0.5, "core_signs"),
        ("moon_aries_mars_conj_trine", "月亮在白羊座且与火星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Moon") and
                        ((info["point1"] == "Moon" and info["point2"] == "Mars" and info["aspect_type"] in ["合相", "三分相"]) or
                         (info["point2"] == "Moon" and info["point1"] == "Mars" and info["aspect_type"] in ["合相", "三分相"]))), None, "core_signs"),
        ("venus_leo_sagittarius", "金星在狮子座/射手座",
         lambda: any(extract_sign_name(p[1]) in ["狮子座", "射手座"] for p in planet_info if p[0] == "Venus"), 0.5, "core_signs"),
        ("mars_aries_sagittarius", "火星在白羊座/射手座",
         lambda: any(extract_sign_name(p[1]) in ["白羊座", "射手座"] for p in planet_info if p[0] == "Mars"), 1.0, "core_signs"),
        ("venus_gemini", "金星在双子座",
         lambda: any(extract_sign_name(p[1]) == "双子座" for p in planet_info if p[0] == "Venus"), 0.5, "core_signs"),
        ("mars_venus_capricorn_virgo_cancer", "火星/金星在摩羯座/处女座/巨蟹座",
         lambda: sum(-0.5 for p in planet_info if p[0] in ["Mars", "Venus"] and extract_sign_name(p[1]) in ["摩羯座", "处女座", "巨蟹座"]), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("venus_moon_mars_active_house", "金星/月亮/火星在1/5/11宫",
         lambda: sum(0.5 for p in planet_info if p[0] in ["Venus", "Moon", "Mars"] and p[2] in ["1宫", "5宫", "11宫"]), None, "house_activity"),
        ("venus_moon_12th_house", "金星/月亮在12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Venus", "Moon"] and p[2] == "12宫"), None, "house_activity"),
        ("moon_8th_house", "月亮在8宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Moon" and p[2] == "8宫"), None, "house_activity"),
        ("mars_venus_3rd_house", "火星/金星在3宫",
         lambda: sum(0.5 for p in planet_info if p[0] in ["Mars", "Venus"] and p[2] == "3宫"), None, "house_activity"),
        # 3. 相位能量（最高3分）
        ("moon_venus_jupiter_uranus_conj_trine", "月亮/金星与木星/天王星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Moon", "Venus"] and info["point2"] in ["Jupiter", "Uranus"] and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Moon", "Venus"] and info["point1"] in ["Jupiter", "Uranus"] and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mercury_mars_conj", "水星合相火星",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("moon_venus_saturn_pluto_conj_square_opposition", "月亮/金星与土星/冥王星合相/四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Moon", "Venus"] and info["point2"] in ["Saturn", "Pluto"] and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] in ["Moon", "Venus"] and info["point1"] in ["Saturn", "Pluto"] and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_energy"),
        ("venus_mars_trine", "金星三分相火星",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Mars" and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Venus" and info["point1"] == "Mars" and info["aspect_type"] == "三分相")), None, "aspect_energy"),
        ("venus_mars_conj", "金星合相火星",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Mars" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Venus" and info["point1"] == "Mars" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("mars_venus_saturn_conj_square", "火星/金星与土星合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Venus"] and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] in ["Mars", "Venus"] and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_energy"),
        ("moon_saturn_conj", "月亮与土星合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        # 4. 补充规则（最高2分）
        ("fortune_aries_5th", "宿命点在白羊座第五宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Vertex"), 2.0, "supplemental"),
        ("ceres_leo_5th", "谷神星在狮子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Ceres"), 2.0, "supplemental"),
        ("lilith_aries_1st", "莉莉丝在白羊座第一宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Lilith"), 1.0, "supplemental"),
        ("moon_sagittarius_9th", "月亮在射手座第九宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in planet_info if p[0] == "Moon"), 1.0, "supplemental"),
        ("vesta_capricorn_6th", "灶神星在摩羯座第六宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vesta"), -2.0, "supplemental"),
        ("ceres_virgo_4th", "谷神星在处女座第四宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Ceres"), -2.0, "supplemental"),
        ("pallas_capricorn_10th", "智神星在摩羯座第十宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
        ("south_node_aquarius_11th", "南交点在水瓶座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info if p[0] == "South_node"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "热情" if score > 5 else "冷静"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_empathetic_self(planet_info, asteroid_info, house_table, body_aspects):
    """计算共情 vs 自我得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡共情/自我（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_energy": 4.0,   # 相位影响
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("moon_water", "月亮在水象星座",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Moon"), 2.0, "core_signs"),
        ("asc_air", "上升在风象星座",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in AIR_SIGNS, 1.0, "core_signs"),
        ("mercury_water", "水星在水象星座",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Mercury"), 1.0, "core_signs"),
        ("mercury_earth", "水星在土象星座",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS for p in planet_info if p[0] == "Mercury"), -1.0, "core_signs"),
        ("venus_pisces_cancer_libra", "金星在双鱼/巨蟹/天秤",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "巨蟹座", "天秤座"] for p in planet_info if p[0] == "Venus"), 2.0, "core_signs"),
        ("moon_aries_leo_capricorn", "月亮在白羊/狮子/摩羯",
         lambda: any(extract_sign_name(p[1]) in ["白羊座", "狮子座", "摩羯座"] for p in planet_info if p[0] == "Moon"), -2.0, "core_signs"),
        ("asc_aries_capricorn_scorpio", "上升在白羊/摩羯/天蝎",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["白羊座", "摩羯座", "天蝎座"], -1.0, "core_signs"),
        ("mercury_aries_capricorn", "水星在白羊/摩羯",
         lambda: any(extract_sign_name(p[1]) in ["白羊座", "摩羯座"] for p in planet_info if p[0] == "Mercury"), -0.5, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("moon_venus_4_7_house", "月亮/金星在4/7宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Moon", "Venus"] and p[2] in ["4宫", "7宫"]), None, "house_activity"),
        ("moon_venus_1_10_house", "月亮/金星在1/10宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Moon", "Venus"] and p[2] in ["1宫", "10宫"]), None, "house_activity"),
        ("venus_pisces_cancer_7th", "金星在双鱼/巨蟹且在7宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Venus" and extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"] and p[2] == "7宫"), None, "house_activity"),
        ("venus_capricorn_10th", "金星在摩羯且在10宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Venus" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫"), None, "house_activity"),
        # 3. 相位影响（最高4分）
        ("moon_venus_neptune_conj_trine", "月亮/金星与海王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Moon", "Venus"] and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Moon", "Venus"] and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("moon_cancer_neptune_conj_trine", "月亮在巨蟹且与海王星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) == "巨蟹座" for p in planet_info if p[0] == "Moon") and
                        ((info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                         (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]))), None, "aspect_energy"),
        ("moon_venus_neptune_sextile", "月亮/金星与海王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Moon", "Venus"] and info["point2"] == "Neptune" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Moon", "Venus"] and info["point1"] == "Neptune" and info["aspect_type"] == "六分相")), None, "aspect_energy"),
        ("moon_venus_jupiter_trine", "月亮/金星与木星三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Moon", "Venus"] and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
                        (info["point2"] in ["Moon", "Venus"] and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")), None, "aspect_energy"),
        ("mercury_neptune_conj_trine", "水星与海王星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("moon_venus_saturn_pluto_conj_square", "月亮/金星与土星/冥王星合相/四分相",
         lambda: sum(-2.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Moon", "Venus"] and info["point2"] in ["Saturn", "Pluto"] and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] in ["Moon", "Venus"] and info["point1"] in ["Saturn", "Pluto"] and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_energy"),
        ("mercury_pluto_conj", "水星与冥王星合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("mercury_water_neptune_conj_trine", "水星在水象且与海王星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Mercury") and
                        ((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                         (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]))), None, "aspect_energy"),
        ("moon_capricorn_saturn_conj_square", "月亮在摩羯且与土星合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) == "摩羯座" for p in planet_info if p[0] == "Moon") and
                        ((info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]) or
                         (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]))), None, "aspect_energy"),
        ("mercury_virgo_pluto_conj", "水星在处女且与冥王星合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) == "处女座" for p in planet_info if p[0] == "Mercury") and
                        ((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                         (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "合相"))), None, "aspect_energy"),
        ("mercury_air_fire_mars_conj", "水星在风象/火象且与火星合相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) in AIR_SIGNS + FIRE_SIGNS for p in planet_info if p[0] == "Mercury") and
                        ((info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "合相") or
                         (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "合相"))), None, "aspect_energy"),
        # 4. 补充规则（最高2分）
        ("chiron_pisces_12th", "凯龙星在双鱼座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info if p[0] == "Chiron"), 2.0, "supplemental"),
        ("moon_cancer_8th", "月亮在巨蟹座第八宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "8宫" for p in planet_info if p[0] == "Moon"), 2.0, "supplemental"),
        ("ceres_libra_7th", "谷神星在天秤座第七宫",
         lambda: any(extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in asteroid_info if p[0] == "Ceres"), 1.0, "supplemental"),
        ("north_node_pisces_12th", "北交点在双鱼座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info if p[0] == "North_node"), 1.0, "supplemental"),
        ("lilith_leo_1st", "莉莉丝在狮子座第一宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Lilith"), -2.0, "supplemental"),
        ("fortune_aries_1st", "宿命点在白羊座第一宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Vertex"), -2.0, "supplemental"),
        ("north_node_leo_5th", "北交点在狮子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "North_node"), -1.0, "supplemental"),
        ("ceres_aries_6th", "谷神星在白羊座第六宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Ceres"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "共情" if score > 5 else "自我"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_ambitious_indifferent(planet_info, asteroid_info, house_table, body_aspects):
    """计算进取 vs 淡泊得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡进取/淡泊（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_energy": 4.0,   # 相位影响
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("sun_moon_mars_aries_capricorn_leo", "太阳/月亮/火星在白羊/摩羯/狮子",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Sun", "Moon", "Mars"] and extract_sign_name(p[1]) in ["白羊座", "摩羯座", "狮子座"]), None, "core_signs"),
        ("sun_fire_earth", "太阳在火象/土象",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS + EARTH_SIGNS for p in planet_info if p[0] == "Sun"), 0.5, "core_signs"),
        ("mars_asc_aries_capricorn", "火星/上升在白羊/摩羯",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mars" and extract_sign_name(p[1]) in ["白羊座", "摩羯座"]) +
                 (1.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["白羊座", "摩羯座"] else 0), None, "core_signs"),
        ("mars_air", "火星在风象",
         lambda: any(extract_sign_name(p[1]) in AIR_SIGNS for p in planet_info if p[0] == "Mars"), 0.5, "core_signs"),
        ("sun_mars_water", "太阳/火星在水象",
         lambda: sum(-0.5 for p in planet_info if p[0] in ["Sun", "Mars"] and extract_sign_name(p[1]) in WATER_SIGNS), None, "core_signs"),
        ("sun_pisces_cancer", "太阳在双鱼/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"] for p in planet_info if p[0] == "Sun"), -1.0, "core_signs"),
        ("moon_pisces_taurus", "月亮在双鱼/金牛",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "金牛座"] for p in planet_info if p[0] == "Moon"), -1.5, "core_signs"),
        ("moon_libra", "月亮在天秤",
         lambda: any(extract_sign_name(p[1]) == "天秤座" for p in planet_info if p[0] == "Moon"), -1.0, "core_signs"),
        ("asc_pisces", "上升在双鱼",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "双鱼座", -1.0, "core_signs"),
        ("venus_fire_air", "金星在火象/风象",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS + AIR_SIGNS for p in planet_info if p[0] == "Venus"), 0.5, "core_signs"),
        ("venus_taurus_cancer_pisces", "金星在金牛/巨蟹/双鱼",
         lambda: any(extract_sign_name(p[1]) in ["金牛座", "巨蟹座", "双鱼座"] for p in planet_info if p[0] == "Venus"), -0.5, "core_signs"),
        ("mercury_pisces", "水星在双鱼",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" for p in planet_info if p[0] == "Mercury"), -0.5, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("mars_sun_10th", "火星/太阳在10宫",
         lambda: sum(2.0 for p in planet_info if p[0] in ["Mars", "Sun"] and p[2] == "10宫"), None, "house_activity"),
        ("mars_sun_1_6_11_house", "火星/太阳在1/6/11宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mars", "Sun"] and p[2] in ["1宫", "6宫", "11宫"]), None, "house_activity"),
        ("moon_venus_4_12_house", "月亮/金星在4/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Moon", "Venus"] and p[2] in ["4宫", "12宫"]), None, "house_activity"),
        ("mars_8th", "火星在8宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] == "8宫"), None, "house_activity"),
        ("mars_2nd", "火星在2宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "2宫"), None, "house_activity"),
        # 3. 相位影响（最高4分）
        ("mars_sun_jupiter_uranus_conj_trine", "火星/太阳与木星/天王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] in ["Jupiter", "Uranus"] and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] in ["Jupiter", "Uranus"] and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mars_sun_saturn_conj_trine", "火星/太阳与土星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mars_sun_jupiter_uranus_sextile", "火星/太阳与木星/天王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] in ["Jupiter", "Uranus"] and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] in ["Jupiter", "Uranus"] and info["aspect_type"] == "六分相")), None, "aspect_energy"),
        ("mars_sun_pluto_conj_trine", "火星/太阳与冥王星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mars_sun_saturn_pluto_square_opposition", "火星/太阳与土星/冥王星四分相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] in ["Saturn", "Pluto"] and info["aspect_type"] in ["四分相", "冲相"]) or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] in ["Saturn", "Pluto"] and info["aspect_type"] in ["四分相", "冲相"])), None, "aspect_energy"),
        ("mars_sun_mercury_conj_trine", "火星/太阳与水星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] == "Mercury" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] == "Mercury" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mars_sun_neptune_conj_square_opposition", "火星/太阳与海王星合相/四分相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Sun"] and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] in ["Mars", "Sun"] and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_energy"),
        ("moon_neptune_conj", "月亮与海王星合相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("mars_moon_venus_conj", "火星/月亮与金星合相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Moon"] and info["point2"] == "Venus" and info["aspect_type"] == "合相") or
                        (info["point2"] in ["Mars", "Moon"] and info["point1"] == "Venus" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("mars_aries_1st_jupiter_conj", "火星在白羊且在1宫且与木星合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in planet_info if p[0] == "Mars") and
                        ((info["point1"] == "Mars" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                         (info["point2"] == "Mars" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相"))), None, "aspect_energy"),
        ("venus_pisces_12th_moon_conj", "金星在双鱼且在12宫且与月亮合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in planet_info if p[0] == "Venus") and
                        ((info["point1"] == "Venus" and info["point2"] == "Moon" and info["aspect_type"] == "合相") or
                         (info["point2"] == "Venus" and info["point1"] == "Moon" and info["aspect_type"] == "合相"))), None, "aspect_energy"),
        # 4. 补充规则（最高2分）
        ("fortune_aries_10th", "宿命点在白羊座第十宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Vertex"), 2.0, "supplemental"),
        ("north_node_leo_1st", "北交点在狮子座第一宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "1宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("pallas_sagittarius_9th", "智神星在射手座第九宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("ceres_aries_5th", "谷神星在白羊座第五宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Ceres"), 1.0, "supplemental"),
        ("south_node_pisces_12th", "南交点在双鱼座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info if p[0] == "South_node"), -2.0, "supplemental"),
        ("chiron_aquarius_9th", "凯龙星在水瓶座第九宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "9宫" for p in asteroid_info if p[0] == "Chiron"), -2.0, "supplemental"),
        ("pallas_virgo_6th", "智神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
        ("ceres_pisces_11th", "谷神星在双鱼座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "11宫" for p in asteroid_info if p[0] == "Ceres"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "进取" if score > 5 else "淡泊"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_proactive_laidback(planet_info, asteroid_info, house_table, body_aspects):
    """计算主动 vs 随和得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡主动/随和（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_tendency": 3.0,  # 宫位倾向
        "aspect_energy": 3.0,   # 相位能量
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("asc_fire", "上升在火象",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in FIRE_SIGNS, 1.5, "core_signs"),
        ("mercury_fire", "水星在火象",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Mercury"), 1.0, "core_signs"),
        ("venus_aries_leo", "金星在白羊/狮子",
         lambda: any(extract_sign_name(p[1]) in ["白羊座", "狮子座"] for p in planet_info if p[0] == "Venus"), 1.0, "core_signs"),
        ("mars_fire_air", "火星在火象/风象",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS + AIR_SIGNS for p in planet_info if p[0] == "Mars"), 0.5, "core_signs"),
        ("moon_aries", "月亮在白羊",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Moon"), 0.5, "core_signs"),
        ("moon_water", "月亮在水象",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Moon"), -0.5, "core_signs"),
        ("mercury_aries", "水星在白羊",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Mercury"), 0.5, "core_signs"),
        ("mercury_water_earth", "水星在水象/土象",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS + EARTH_SIGNS for p in planet_info if p[0] == "Mercury"), -1.0, "core_signs"),
        ("venus_pisces_cancer", "金星在双鱼/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"] for p in planet_info if p[0] == "Venus"), -1.0, "core_signs"),
        ("venus_libra", "金星在天秤",
         lambda: any(extract_sign_name(p[1]) == "天秤座" for p in planet_info if p[0] == "Venus"), -0.5, "core_signs"),
        ("asc_libra_pisces", "上升在天秤/双鱼",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["天秤座", "双鱼座"], -1.0, "core_signs"),
        ("mars_pisces_cancer", "火星在双鱼/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"] for p in planet_info if p[0] == "Mars"), -0.5, "core_signs"),
        # 2. 宫位倾向（最高3分）
        ("mercury_venus_mars_1st", "水星/金星/火星在第1宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mercury", "Venus", "Mars"] and p[2] == "1宫"), None, "house_tendency"),
        ("mars_3rd_10th", "火星在第3/10宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] in ["3宫", "10宫"]), None, "house_tendency"),
        ("mercury_9th", "水星在第9宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "9宫"), None, "house_tendency"),
        ("venus_4th_12th", "金星在第4/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Venus" and p[2] in ["4宫", "12宫"]), None, "house_tendency"),
        ("mercury_venus_7th", "水星/金星在第7宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mercury", "Venus"] and p[2] == "7宫"), None, "house_tendency"),
        ("mars_6th", "火星在第6宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and p[2] == "6宫"), None, "house_tendency"),
        # 3. 相位能量（最高3分）
        ("mercury_mars_jupiter_uranus_conj_trine", "水星/火星与木星/天王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] in ["Jupiter", "Uranus"] and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] in ["Jupiter", "Uranus"] and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mercury_mars_jupiter_uranus_sextile", "水星/火星与木星/天王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] in ["Jupiter", "Uranus"] and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] in ["Jupiter", "Uranus"] and info["aspect_type"] == "六分相")), None, "aspect_energy"),
        ("mercury_mars_conj_trine", "水星与火星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("asc_mars_mercury_conj", "上升与火星/水星合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Ascendant" and info["point2"] in ["Mars", "Mercury"] and info["aspect_type"] == "合相") or
                        (info["point2"] == "Ascendant" and info["point1"] in ["Mars", "Mercury"] and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("mercury_venus_neptune_conj_trine", "水星/金星与海王星合相/三分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Venus"] and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mercury", "Venus"] and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_energy"),
        ("mercury_venus_neptune_sextile", "水星/金星与海王星六分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Venus"] and info["point2"] == "Neptune" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Mercury", "Venus"] and info["point1"] == "Neptune" and info["aspect_type"] == "六分相")), None, "aspect_energy"),
        ("venus_saturn_conj_opposition", "金星与土星合相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "冲相"]) or
                        (info["point2"] == "Venus" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "冲相"])), None, "aspect_energy"),
        ("mercury_pluto_opposition", "水星与冥王星冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "冲相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "冲相")), None, "aspect_energy"),
        ("mercury_pluto_square", "水星与冥王星四分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")), None, "aspect_energy"),
        ("uranus_asc_conj", "天王星与上升合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Ascendant" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Ascendant" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")), None, "aspect_energy"),
        ("venus_jupiter_trine", "金星与木星三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Venus" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")), None, "aspect_energy"),
        # 4. 典型强化（最高2分）
        ("mars_air_10th_mercury_fire", "火星风象在10宫+水星火象",
         lambda: any(
             p[0] == "Mars" and extract_sign_name(p[1]) in AIR_SIGNS and p[2] == "10宫" for p in planet_info) and
                 any(p[0] == "Mercury" and extract_sign_name(p[1]) in FIRE_SIGNS for p in planet_info), 1.0,
         "typical_strengthening"),
        ("asc_leo_mercury_aries_uranus_conj", "上升狮子+水星白羊且与天王星合相",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "狮子座" and
                 any(p[0] == "Mercury" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mercury_fire_1st_jupiter_conj", "水星火象且在1宫且与木星合相",
         lambda: any(
             p[0] == "Mercury" and extract_sign_name(p[1]) in FIRE_SIGNS and p[2] == "1宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mars_air_fire_7th_sun_mercury_conj_trine", "火星风象/火象且在7宫且与太阳/水星合相/三分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) in AIR_SIGNS + FIRE_SIGNS and p[2] == "7宫" for p in
                     planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] in ["Sun", "Mercury"] and info["aspect_type"] in [
                     "合相", "三分相"]) or
                     (info["point2"] == "Mars" and info["point1"] in ["Sun", "Mercury"] and info["aspect_type"] in [
                         "合相", "三分相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("asc_aries_mercury_aries_mars_3rd", "上升白羊+水星白羊+火星3宫",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "白羊座" and
                 any(p[0] == "Mercury" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any(p[0] == "Mars" and p[2] == "3宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mercury_aries_1st_mars_air", "水星在白羊在1宫+火星在风象",
         lambda: any(
             p[0] == "Mercury" and extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in planet_info) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) in AIR_SIGNS for p in planet_info), 1.0,
         "typical_strengthening"),
        ("mercury_sagittarius_mars_gemini_conj", "水星射手+火星双子+水星与火星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mars_earth_water_7th", "火星在土象/水象且在7宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) in EARTH_SIGNS + WATER_SIGNS and p[2] == "7宫" for p in
                     planet_info), -0.5, "typical_strengthening"),
        ("mars_cancer_7th_saturn_opposition", "火星在巨蟹且在7宫且与土星冲相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "7宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -0.5,
         "typical_strengthening"),
        ("mars_7th_neptune_saturn_square_opposition", "火星在7宫且与海王星/土星四分相/冲相",
         lambda: any(p[0] == "Mars" and p[2] == "7宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] in ["Neptune", "Saturn"] and info["aspect_type"] in [
                     "四分相", "冲相"]) or
                     (info["point2"] == "Mars" and info["point1"] in ["Neptune", "Saturn"] and info["aspect_type"] in [
                         "四分相", "冲相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -0.5,
         "typical_strengthening"),
        ("venus_pisces_12th_neptune_conj", "金星在双鱼且在12宫且与海王星合相",
         lambda: any(
             p[0] == "Venus" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Venus" and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Venus" and info["point1"] == "Neptune" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("mercury_cancer_7th_neptune_trine", "水星在巨蟹且在7宫且与海王星三分相",
         lambda: any(
             p[0] == "Mercury" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "7宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info[
                     "aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("asc_libra_venus_capricorn_saturn_conj", "上升天秤+金星摩羯+上升/金星与土星合相",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "天秤座" and
                 any(p[0] == "Venus" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] in ["Ascendant", "Venus"] and info["point2"] == "Saturn" and info[
                     "aspect_type"] == "合相") or
                     (info["point2"] in ["Ascendant", "Venus"] and info["point1"] == "Saturn" and info[
                         "aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("fortune_aries_1st", "福点在白羊座第一宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Fortune"),
         2.0, "supplemental"),
        ("fortune_sagittarius_3rd", "宿命点在射手座第三宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Fortune"),
         2.0, "supplemental"),
        ("north_node_aries_7th", "北交点在白羊座第七宫",
         lambda: any(
             extract_sign_name(p[1]) == "白羊座" and p[2] == "7宫" for p in asteroid_info if p[0] == "North_node"), 1.0,
         "supplemental"),
        ("vesta_leo_5th", "灶神星在狮子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Vesta"),
         1.0, "supplemental"),
        ("south_node_libra_11th", "南交点在天秤座第十一宫",
         lambda: any(
             extract_sign_name(p[1]) == "天秤座" and p[2] == "11宫" for p in asteroid_info if p[0] == "South_node"),
         -2.0, "supplemental"),
        ("ceres_pisces_6th", "谷神星在双鱼座第六宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Ceres"),
         -2.0, "supplemental"),
        ("moon_cancer_4th", "月亮在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info if p[0] == "Moon"),
         -1.0, "supplemental"),
        ("pallas_libra_7th", "智神星在天秤座第七宫",
         lambda: any(extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in asteroid_info if p[0] == "Pallas"),
         -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(
                f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "主动" if score > 5 else "随和"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_inclusive_rigid(planet_info, asteroid_info, house_table, body_aspects):
    """计算包容 vs 刚性得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡包容/刚性（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃度
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("moon_venus_pisces", "月亮/金星在双鱼",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Moon", "Venus"] and extract_sign_name(p[1]) == "双鱼座"), None, "core_signs"),
        ("sun_mercury_asc_pisces_cancer", "太阳/水星/上升在双鱼/巨蟹",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Sun", "Mercury"] and extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"]) +
                 (1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["双鱼座", "巨蟹座"] else 0), None, "core_signs"),
        ("moon_libra_cancer", "月亮在天秤/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["天秤座", "巨蟹座"] for p in planet_info if p[0] == "Moon"), 0.5, "core_signs"),
        ("mars_virgo_scorpio", "火星在处女/天蝎",
         lambda: any(extract_sign_name(p[1]) in ["处女座", "天蝎座"] for p in planet_info if p[0] == "Mars"), -0.5, "core_signs"),
        ("moon_aries_virgo_capricorn", "月亮在白羊/处女/摩羯",
         lambda: any(extract_sign_name(p[1]) in ["白羊座", "处女座", "摩羯座"] for p in planet_info if p[0] == "Moon"), -1.0, "core_signs"),
        ("mercury_virgo_capricorn_scorpio", "水星在处女/摩羯/天蝎",
         lambda: any(extract_sign_name(p[1]) in ["处女座", "摩羯座", "天蝎座"] for p in planet_info if p[0] == "Mercury"), -1.0, "core_signs"),
        ("asc_sun_aries_virgo", "上升/太阳在白羊/处女",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["白羊座", "处女座"]) +
                 (1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["白羊座", "处女座"] else 0), -1.0, "core_signs"),
        # 2. 宫位活跃度（最高3分）
        ("venus_moon_4th_9th", "金星/月亮落4、9宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Venus", "Moon"] and p[2] in ["4宫", "9宫"]), None, "house_activity"),
        ("mercury_venus_12th", "水星/金星在12宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mercury", "Venus"] and p[2] == "12宫"), None, "house_activity"),
        ("mercury_mars_3rd", "水星/火星在3宫",
         lambda: sum(-0.5 for p in planet_info if p[0] in ["Mercury", "Mars"] and p[2] == "3宫"), None, "house_activity"),
        ("mercury_mars_6th_10th", "水星/火星落6、10宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mercury", "Mars"] and p[2] in ["6宫", "10宫"]), None, "house_activity"),
        ("mars_1st", "火星在1宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "1宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("venus_moon_mercury_neptune_conj_trine", "金星/月亮/水星与海王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Venus", "Moon", "Mercury"] and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Venus", "Moon", "Mercury"] and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("venus_moon_jupiter_sextile", "金星/月亮与木星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Venus", "Moon"] and info["point2"] == "Jupiter" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Venus", "Moon"] and info["point1"] == "Jupiter" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("venus_jupiter_conj_trine", "金星与木星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Venus" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_mars_pluto_conj_square_opposition", "水星/火星与冥王星合相/四分相/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_influence"),
        ("venus_saturn_conj_square_opposition", "金星与土星合相/四分相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] == "Venus" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_influence"),
        ("mercury_saturn_square", "水星与土星四分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "四分相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "四分相")), None, "aspect_influence"),
        # 4. 典型强化（最高2分）
        ("mercury_venus_pisces_neptune_conj", "水星双鱼+金星双鱼+水星/金星与海王星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any(p[0] == "Venus" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] in ["Mercury", "Venus"] and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                     (info["point2"] in ["Mercury", "Venus"] and info["point1"] == "Neptune" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5, "typical_strengthening"),
        ("moon_12th_venus_jupiter_trine", "月亮12宫+金星与木星三分相",
         lambda: any(p[0] == "Moon" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Venus" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Venus" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("asc_pisces_venus_pisces_moon_neptune_trine", "上升双鱼+金星双鱼+月亮与海王星三分相",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "双鱼座" and
                 any(p[0] == "Venus" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_virgo_mars_10th_pluto_opposition", "水星处女+火星10宫+水星/火星与冥王星冲相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any(p[0] == "Mars" and p[2] == "10宫" for p in planet_info) and
                 any((info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Pluto" and info["aspect_type"] == "冲相") or
                     (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Pluto" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.5, "typical_strengthening"),
        ("mars_virgo_pluto_conj_asc_aries", "火星处女且与冥王星合相+上升白羊",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
                 extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "白羊座", -1.0, "typical_strengthening"),
        ("moon_aries_mercury_scorpio_venus_saturn_conj", "月亮白羊+水星天蝎+金星与土星合相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any(p[0] == "Mercury" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any((info["point1"] == "Venus" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Venus" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("ceres_cancer_4th", "谷神星在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Ceres"), 2.0, "supplemental"),
        ("juno_libra_7th", "婚神星在天秤座第七宫",
         lambda: any(extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in asteroid_info if p[0] == "Juno"), 2.0, "supplemental"),
        ("north_node_aquarius_11th", "北交点在水瓶座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info if p[0] == "North_node"), 1.0, "supplemental"),
        ("chiron_pisces_12th", "凯龙星在双鱼座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info if p[0] == "Chiron"), 1.0, "supplemental"),
        ("fortune_capricorn_10th", "宿命点在摩羯座第十宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Vertex"), -2.0, "supplemental"),
        ("south_node_scorpio_8th", "南交点在天蝎座第八宫",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" and p[2] == "8宫" for p in asteroid_info if p[0] == "South_node"), -2.0, "supplemental"),
        ("pallas_virgo_6th", "智神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
        ("ceres_taurus_2nd", "谷神星在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in asteroid_info if p[0] == "Ceres"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "包容" if score > 5 else "刚性"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_intuitive_rational(planet_info, asteroid_info, house_table, body_aspects):
    """计算直觉 vs 理性得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡直觉/理性（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0     # 规则补充
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("mercury_cancer_pisces_aquarius_sagittarius", "水星在巨蟹/双鱼/水瓶/射手",
         lambda: any(extract_sign_name(p[1]) in ["巨蟹座", "双鱼座", "水瓶座", "射手座"] for p in planet_info if p[0] == "Mercury"), 1.5, "core_signs"),
        ("mercury_scorpio", "水星在天蝎",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" for p in planet_info if p[0] == "Mercury"), 0.5, "core_signs"),
        ("mercury_earth", "水星在土象",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS for p in planet_info if p[0] == "Mercury"), -1.5, "core_signs"),
        ("asc_sun_pisces_sagittarius_aquarius", "上升/太阳在双鱼/射手/水瓶",
         lambda: sum(0.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["双鱼座", "射手座", "水瓶座"]) +
                 (0.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["双鱼座", "射手座", "水瓶座"] else 0), None, "core_signs"),
        ("asc_sun_virgo_capricorn", "上升/太阳在处女/摩羯",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["处女座", "摩羯座"]) +
                 (-0.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["处女座", "摩羯座"] else 0), None, "core_signs"),
        ("moon_water", "月亮在水象",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Moon"), 0.5, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("mercury_moon_9th", "水星/月亮在9宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mercury", "Moon"] and p[2] == "9宫"), None, "house_activity"),
        ("mercury_mars_6th", "水星/火星在6宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mercury", "Mars"] and p[2] == "6宫"), None, "house_activity"),
        ("venus_mercury_8th_12th", "金星/水星在8/12宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Venus", "Mercury"] and p[2] in ["8宫", "12宫"]), None, "house_activity"),
        ("mercury_1st", "水星在1宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "1宫"), None, "house_activity"),
        ("mercury_10th", "水星在10宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "10宫"), None, "house_activity"),
        ("mercury_3rd", "水星在3宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and p[2] == "3宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("mercury_moon_neptune_conj_trine", "水星/月亮与海王星三分相/合相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Moon"] and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mercury", "Moon"] and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_moon_neptune_sextile", "水星/月亮与海王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Moon"] and info["point2"] == "Neptune" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Mercury", "Moon"] and info["point1"] == "Neptune" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mercury_jupiter_conj_trine", "水星与木星三分相/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_mars_uranus_conj_trine", "水星/火星与天王星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_saturn_conj_square", "水星与土星合相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mercury_pluto_conj_square", "水星与冥王星四分相/合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mercury_mars_opposition", "水星与火星冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "冲相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("mercury_jupiter_sextile_opposition", "水星与木星六分相/冲相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["六分相", "冲相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["六分相", "冲相"])), None, "aspect_influence"),
        # 4. 典型强化（最高2分）
        ("mercury_pisces_12th_neptune_conj", "水星在双鱼且在12宫且与海王星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_sagittarius_9th_jupiter_conj", "水星在射手且在9宫且与木星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_virgo_pluto_square_mars_capricorn", "水星在处女且与冥王四分相+火星在摩羯",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info), -1.0, "typical_strengthening"),
        ("mercury_virgo_10th_pluto_square", "水星在处女且在10宫且与冥王四分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" and p[2] == "10宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        # 5. 规则补充（最高2分）
        ("lilith_pisces_8th", "莉莉丝在双鱼座第八宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "8宫" for p in asteroid_info if p[0] == "Lilith"), 2.0, "supplemental"),
        ("north_node_pisces_12th", "北交点在双鱼座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("moon_cancer_4th", "月亮在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info if p[0] == "Moon"), 1.0, "supplemental"),
        ("pallas_aquarius_11th_positive", "智神星在水瓶座第十一宫（正向）",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("pallas_virgo_6th", "智神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Pallas"), -2.0, "supplemental"),
        ("vesta_taurus_2nd", "灶神星在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in asteroid_info if p[0] == "Vesta"), -2.0, "supplemental"),
        ("pallas_libra_7th", "智神星在天秤座第七宫",
         lambda: any(extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:.2f}")

    label = "直觉" if score > 5 else "理性"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}


def score_steady_restless(planet_info, asteroid_info, house_table, body_aspects):
    """计算沉稳 vs 躁动得分，基于星盘数据"""
    score = 5.0  # 基础分，设置为3.0以平衡沉稳/躁动（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_activity": 3.0,  # 宫位活跃度
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型组合强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("moon_earth", "月亮在土象",
         lambda: any(extract_sign_name(p[1]) in EARTH_SIGNS for p in planet_info if p[0] == "Moon"), 2.0, "core_signs"),
        ("moon_libra_aquarius", "月亮在天秤/水瓶",
         lambda: any(extract_sign_name(p[1]) in ["天秤座", "水瓶座"] for p in planet_info if p[0] == "Moon"), 1.0, "core_signs"),
        ("asc_sun_taurus_capricorn", "上升/太阳在金牛/摩羯",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["金牛座", "摩羯座"]) +
                 (1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["金牛座", "摩羯座"] else 0), None, "core_signs"),
        ("mars_water", "火星在水象",
         lambda: any(extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info if p[0] == "Mars"), -1.0, "core_signs"),
        ("mars_pisces_aries", "火星在双鱼/白羊",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "白羊座"] for p in planet_info if p[0] == "Mars"), -0.5, "core_signs"),
        ("moon_aries_leo_pisces", "月亮在白羊/狮子/双鱼",
         lambda: any(extract_sign_name(p[1]) in ["白羊座", "狮子座", "双鱼座"] for p in planet_info if p[0] == "Moon"), -2.0, "core_signs"),
        ("moon_sagittarius_scorpio_cancer_gemini", "月亮在射手/天蝎/巨蟹/双子",
         lambda: any(extract_sign_name(p[1]) in ["射手座", "天蝎座", "巨蟹座", "双子座"] for p in planet_info if p[0] == "Moon"), -1.0, "core_signs"),
        ("sun_libra_aquarius", "太阳在天秤/水瓶",
         lambda: any(extract_sign_name(p[1]) in ["天秤座", "水瓶座"] for p in planet_info if p[0] == "Sun"), 0.5, "core_signs"),
        ("mercury_aquarius", "水星在水瓶",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" for p in planet_info if p[0] == "Mercury"), 0.5, "core_signs"),
        # 2. 宫位活跃度（最高3分）
        ("moon_10th", "月亮在10宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] == "10宫"), None, "house_activity"),
        ("moon_1st_4th_12th", "月亮在1/4/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["1宫", "4宫", "12宫"]), None, "house_activity"),
        ("mars_1st", "火星在1宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "1宫"), None, "house_activity"),
        ("moon_6th_8th", "月亮在6/8宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Moon" and p[2] in ["6宫", "8宫"]), None, "house_activity"),
        ("moon_3rd_9th", "月亮在3/9宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Moon" and p[2] in ["3宫", "9宫"]), None, "house_activity"),
        ("mars_3rd", "火星在3宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and p[2] == "3宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("moon_saturn_conj_trine", "月亮与土星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("moon_saturn_sextile", "月亮与土星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "六分相") or
                        (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("moon_pluto_conj_trine", "月亮与冥王合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("moon_mercury_conj_trine", "月亮与水星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Mercury" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Mercury" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("moon_mercury_sextile", "月亮与水星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Mercury" and info["aspect_type"] == "六分相") or
                        (info["point2"] == "Moon" and info["point1"] == "Mercury" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("moon_venus_trine", "月亮与金星三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Venus" and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Moon" and info["point1"] == "Venus" and info["aspect_type"] == "三分相")), None, "aspect_influence"),
        ("moon_mars_conj_opposition_square", "月亮与火星合相/冲相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Mars" and info["aspect_type"] in ["合相", "冲相", "四分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Mars" and info["aspect_type"] in ["合相", "冲相", "四分相"])), None, "aspect_influence"),
        ("moon_uranus_conj_square", "月亮与天王合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("moon_neptune_conj_square", "月亮与海王合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mercury_saturn_conj_trine", "水星与土星三分相/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_uranus_pluto_square", "水星与天王/冥王四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] in ["Uranus", "Pluto"] and info["aspect_type"] == "四分相") or
                        (info["point2"] == "Mercury" and info["point1"] in ["Uranus", "Pluto"] and info["aspect_type"] == "四分相")), None, "aspect_influence"),
        ("mercury_mars_opposition_square", "水星与火星冲相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] in ["冲相", "四分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] in ["冲相", "四分相"])), None, "aspect_influence"),
        # 4. 典型组合强化（最高2分）
        ("moon_capricorn_10th_saturn_trine", "月亮在摩羯且在10宫且与土星三分相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5, "typical_strengthening"),
        ("moon_pisces_12th_mars_conj", "月亮在双鱼且在12宫且与火星合相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Mars" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Mars" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.5, "typical_strengthening"),
        ("mercury_virgo_moon_air_mercury_trine", "水星处女+月亮风象+水星与月亮三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any(p[0] == "Moon" and extract_sign_name(p[1]) in AIR_SIGNS for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Moon" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Moon" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("moon_cancer_4th_uranus_square", "月亮在巨蟹且在4宫且与天王四分相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Uranus" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Uranus" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_capricorn_saturn_conj_moon_libra", "水星摩羯且与土星合相+月亮天秤",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
                 any(p[0] == "Moon" and extract_sign_name(p[1]) == "天秤座" for p in planet_info), 1.0, "typical_strengthening"),
        ("moon_aries_mars_square_mars_cancer", "月亮白羊且与火星四分相+火星巨蟹",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Mars" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Mars" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info), -1.5, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("fortune_taurus_4th", "宿命点在金牛座第四宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Vertex"), 2.0, "supplemental"),
        ("ceres_virgo_6th", "谷神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Ceres"), 2.0, "supplemental"),
        ("moon_taurus_2nd", "月亮在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in planet_info if p[0] == "Moon"), 1.0, "supplemental"),
        ("pallas_capricorn_10th", "智神星在摩羯座第十宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("lilith_gemini_1st", "莉莉丝在双子座第一宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Lilith"), -2.0, "supplemental"),
        ("north_node_sagittarius_9th", "北交点在射手座第九宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in asteroid_info if p[0] == "North_node"), -2.0, "supplemental"),
        ("lilith_aries_5th", "莉莉丝在白羊座第五宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Lilith"), -1.0, "supplemental"),
        ("chiron_gemini_3rd", "凯龙星在双子座第三宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Chiron"), -1.0, "supplemental"),
    ]
    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(
                f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "沉稳" if score > 5 else "躁动"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_adventurous_cautious(planet_info, asteroid_info, house_table, body_aspects):
    """计算冒险 vs 稳健得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡冒险/稳健（5分为分界）
    max_scores = {
        "core_signs": 4.0,  # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0  # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("mars_fire", "火星在火象",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Mars"), 2.0, "core_signs"),
        ("sun_fire", "太阳在火象",
         lambda: any(extract_sign_name(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Sun"), 1.0, "core_signs"),
        ("sun_mars_aquarius", "太阳/火星在水瓶",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Sun", "Mars"] and extract_sign_name(p[1]) == "水瓶座"), None,
         "core_signs"),
        ("mercury_sagittarius_aquarius_aries", "水星在射手/水瓶/白羊",
         lambda: any(
             extract_sign_name(p[1]) in ["射手座", "水瓶座", "白羊座"] for p in planet_info if p[0] == "Mercury"), 1.0,
         "core_signs"),
        ("asc_sun_aries_sagittarius", "上升在白羊/射手",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["白羊座", "射手座"]) +
                 (1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in [
                     "白羊座", "射手座"] else 0), None, "core_signs"),
        ("mars_libra", "火星在天秤",
         lambda: any(extract_sign_name(p[1]) == "天秤座" for p in planet_info if p[0] == "Mars"), -0.5, "core_signs"),
        ("mars_cancer", "火星在巨蟹",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" for p in planet_info if p[0] == "Mars"), -1.0, "core_signs"),
        ("mars_pisces_earth", "火星在双鱼/土象",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座"] + EARTH_SIGNS for p in planet_info if p[0] == "Mars"), -1.5,
         "core_signs"),
        ("mercury_virgo_capricorn", "水星在处女/摩羯",
         lambda: any(extract_sign_name(p[1]) in ["处女座", "摩羯座"] for p in planet_info if p[0] == "Mercury"), -1.0,
         "core_signs"),
        ("asc_sun_capricorn_taurus", "上升在摩羯/金牛",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["摩羯座", "金牛座"]) +
                 (-1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in [
                     "摩羯座", "金牛座"] else 0), None, "core_signs"),
        ("moon_sagittarius", "月亮在射手",
         lambda: any(extract_sign_name(p[1]) == "射手座" for p in planet_info if p[0] == "Moon"), 0.5, "core_signs"),
        ("mars_scorpio", "火星在天蝎",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" for p in planet_info if p[0] == "Mars"), 0.5, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("mars_1st_9th", "火星在1/9宫",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mars" and p[2] in ["1宫", "9宫"]), None, "house_activity"),
        ("mars_3rd", "火星在3宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] == "3宫"), None, "house_activity"),
        ("mercury_9th", "水星在第9宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mercury" and p[2] == "9宫"), None, "house_activity"),
        ("mars_4th_6th_12th", "火星在4/6/12宫",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Mars" and p[2] in ["4宫", "6宫", "12宫"]), None,
         "house_activity"),
        ("mars_2nd", "火星在2宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "2宫"), None, "house_activity"),
        ("mercury_mars_saturn_sun_10th", "水星/火星/土星在第10宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mercury", "Mars", "Saturn", "Sun"] and p[2] == "10宫"),
         None, "house_activity"),
        ("sun_1st_9th", "太阳在1/9宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Sun" and p[2] in ["1宫", "9宫"]), None, "house_activity"),
        ("sun_4th", "太阳在4宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Sun" and p[2] == "4宫"), None, "house_activity"),
        ("saturn_6th", "土星在6宫",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Saturn" and p[2] == "6宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("mars_mercury_uranus_conj_trine", "火星/水星与天王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Uranus" and info[
             "aspect_type"] in ["合相", "三分相"]) or
                     (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Uranus" and info["aspect_type"] in [
                         "合相", "三分相"])), None, "aspect_influence"),
        ("mars_mercury_uranus_sextile", "火星/水星与天王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Uranus" and info[
             "aspect_type"] == "六分相") or
                     (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Uranus" and info[
                         "aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mars_mercury_jupiter_conj_trine", "水星/火星与木星三分相/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Jupiter" and info[
             "aspect_type"] in ["合相", "三分相"]) or
                     (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Jupiter" and info["aspect_type"] in [
                         "合相", "三分相"])), None, "aspect_influence"),
        ("mars_neptune_conj_opposition_square", "火星与海王合相/冲相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "冲相", "四分相"]) or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "冲相","四分相"])),
         None, "aspect_influence"),
        ("mars_neptune_trine", "火星与海王三分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if
                     (info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "三分相")),
         None, "aspect_influence"),
        ("mars_mercury_saturn_conj_square", "水星/火星与土星合相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Saturn" and info[
             "aspect_type"] in ["合相", "四分相"]) or
                     (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Saturn" and info["aspect_type"] in [
                         "合相", "四分相"])), None, "aspect_influence"),
        ("mars_mercury_saturn_opposition", "水星/火星与土星冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Saturn" and info[
             "aspect_type"] == "冲相") or
                     (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Saturn" and info[
                         "aspect_type"] == "冲相")), None, "aspect_influence"),
        ("mars_pluto_conj_trine", "火星与冥王合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相",
                                                                                                            "三分相"]) or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相",
                                                                                                         "三分相"])),
         None, "aspect_influence"),
        ("mercury_pluto_square", "水星与冥王四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if
                     (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")),
         None, "aspect_influence"),
        # 4. 典型强化（最高2分）
        ("mars_1st_uranus_conj", "火星在1宫且与天王合相",
         lambda: any(p[0] == "Mars" and p[2] == "1宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mars_aries_1st_uranus_trine", "火星在白羊且在1宫且与天王三分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5,
         "typical_strengthening"),
        ("mars_sagittarius_9th_jupiter_conj", "火星在射手且在9宫且与木星合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mars_capricorn_6th_saturn_conj", "火星在摩羯且在6宫且与土星合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.5,
         "typical_strengthening"),
        ("mars_taurus_2nd_neptune_square", "火星在金牛且在2宫且与海王四分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.5,
         "typical_strengthening"),
        ("mercury_virgo_saturn_conj_mars_capricorn", "水星处女且与土星合相+火星摩羯",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info), -1.0,
         "typical_strengthening"),
        ("mars_cancer_10th_saturn_square", "火星在巨蟹且在10宫且与土星四分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "10宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("saturn_6th_mars_water", "土星在6宫+火星在水象",
         lambda: any(p[0] == "Saturn" and p[2] == "6宫" for p in planet_info) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) in WATER_SIGNS for p in planet_info), -1.0,
         "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("north_node_sagittarius_9th", "北交点在射手座第九宫",
         lambda: any(
             extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in asteroid_info if p[0] == "North_node"), 2.0,
         "supplemental"),
        ("fortune_aries_3rd", "宿命点在白羊座第三宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Vertex"),
         2.0, "supplemental"),
        ("fortune_gemini_5th", "福点在双子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Fortune"),
         1.0, "supplemental"),
        ("pallas_sagittarius_3rd", "智神星在射手座第三宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Pallas"),
         1.0, "supplemental"),
        ("vesta_taurus_2nd", "灶神星在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in asteroid_info if p[0] == "Vesta"),
         -2.0, "supplemental"),
        ("ceres_capricorn_6th", "谷神星在摩羯座第六宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Ceres"),
         -2.0, "supplemental"),
        ("south_node_virgo_6th", "南交点在处女座第六宫",
         lambda: any(
             extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "South_node"),
         -1.0, "supplemental"),
        ("pallas_taurus_11th", "智神星在金牛座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "11宫" for p in asteroid_info if p[0] == "Pallas"),
         -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(
                f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "冒险" if score > 5 else "稳健"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_idealistic_practical(planet_info, asteroid_info, house_table, body_aspects):
    """计算理想 vs 实用得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡理想/实用（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位影响
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("sun_mars_mercury_sagittarius_aquarius_pisces", "火星/水星/太阳在射手/水瓶/双鱼",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Sun", "Mars", "Mercury"] and
                     extract_sign_name(p[1]) in ["射手座", "水瓶座", "双鱼座"]), None, "core_signs"),
        ("asc_sun_pisces_aquarius", "上升/太阳在双鱼/水瓶",
         lambda: sum(0.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["双鱼座", "水瓶座"]) +
                 (0.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["双鱼座", "水瓶座"] else 0), None, "core_signs"),
        ("mars_mercury_capricorn_virgo", "火星/水星在摩羯/处女",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mars", "Mercury"] and
                     extract_sign_name(p[1]) in ["摩羯座", "处女座"]), None, "core_signs"),
        ("asc_sun_taurus_capricorn", "上升/太阳在金牛/摩羯",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["金牛座", "摩羯座"]) +
                 (-0.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["金牛座", "摩羯座"] else 0), None, "core_signs"),
        ("venus_pisces", "金星在双鱼",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" for p in planet_info if p[0] == "Venus"), 0.5, "core_signs"),
        ("mars_taurus_cancer", "火星在金牛/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["金牛座", "巨蟹座"] for p in planet_info if p[0] == "Mars"), -0.5, "core_signs"),
        ("mercury_aries", "水星在白羊",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Mercury"), 0.5, "core_signs"),
        ("mercury_taurus", "水星在金牛",
         lambda: any(extract_sign_name(p[1]) == "金牛座" for p in planet_info if p[0] == "Mercury"), -0.5, "core_signs"),
        # 2. 宫位影响（最高3分）
        ("mercury_mars_9th", "水星/火星在9宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mercury", "Mars"] and p[2] == "9宫"), None, "house_influence"),
        ("mars_mercury_2nd_6th_10th", "火星/水星在2/6/10宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mars", "Mercury"] and p[2] in ["2宫", "6宫", "10宫"]), None, "house_influence"),
        ("venus_mercury_12th", "金星/水星在12宫",
         lambda: sum(0.5 for p in planet_info if p[0] in ["Venus", "Mercury"] and p[2] == "12宫"), None, "house_influence"),
        ("mars_3rd", "火星在3宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mars" and p[2] == "3宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("mars_mercury_neptune_conj_trine", "水星/火星与海王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mars_mercury_neptune_sextile", "水星/火星与海王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Neptune" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Neptune" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mercury_jupiter_conj_trine", "水星与木星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_jupiter_sextile", "水星与木星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] == "六分相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mars_mercury_saturn_conj_square", "水星/火星与土星合相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mars_mercury_saturn_opposition", "水星/火星与土星冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Mercury"] and info["point2"] == "Saturn" and info["aspect_type"] == "冲相") or
                        (info["point2"] in ["Mars", "Mercury"] and info["point1"] == "Saturn" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("mercury_uranus_conj_trine", "水星与天王星三分相/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_pluto_conj_square", "水星与冥王四分相/合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mercury_pluto_opposition", "水星与冥王冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "冲相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("mercury_venus_conj_trine", "水星与金星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Venus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Venus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        # 4. 典型强化（最高2分）
        ("mercury_pisces_9th", "水星在双鱼且在9宫",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "9宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mars_sagittarius_jupiter_trine", "火星在射手且与木星三分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("sun_aquarius_uranus_trine", "太阳在水瓶且与天王三分相",
         lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Sun" and info["point2"] == "Uranus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Sun" and info["point1"] == "Uranus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_capricorn_saturn_conj", "水星在摩羯且与土星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mars_taurus_2nd", "火星在金牛且在2宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mercury_virgo_pluto_square", "水星在处女且与冥王四分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mars_pisces_neptune_trine", "火星在双鱼且与海王三分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5, "typical_strengthening"),
        ("mercury_aries_jupiter_conj", "水星在白羊且与木星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 0.5, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("north_node_aquarius_9th", "北交点在水瓶座第九宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "9宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("fortune_pisces_11th", "福点在双鱼座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "11宫" for p in asteroid_info if p[0] == "Fortune"), 2.0, "supplemental"),
        ("pallas_sagittarius_9th", "智神星在射手座第九宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("north_node_leo_5th", "北交点在狮子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "North_node"), 1.0, "supplemental"),
        ("vesta_virgo_2nd", "灶神星在处女座第二宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "2宫" for p in asteroid_info if p[0] == "Vesta"), -2.0, "supplemental"),
        ("ceres_capricorn_10th", "谷神星在摩羯座第十宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Ceres"), -2.0, "supplemental"),
        ("south_node_taurus_2nd", "南交点在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in asteroid_info if p[0] == "South_node"), -1.0, "supplemental"),
        ("pallas_virgo_6th", "智神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "理想" if score > 5 else "实用"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_resilient_fragile(planet_info, asteroid_info, house_table, body_aspects):
    """计算坚韧 vs 脆弱得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡坚韧/脆弱（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位影响
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 3.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("saturn_capricorn_scorpio", "土星在摩羯/天蝎",
         lambda: any(extract_sign_name(p[1]) in ["摩羯座", "天蝎座"] for p in planet_info if p[0] == "Saturn"), 1.5, "core_signs"),
        ("moon_taurus_capricorn", "月亮在金牛/摩羯",
         lambda: any(extract_sign_name(p[1]) in ["金牛座", "摩羯座"] for p in planet_info if p[0] == "Moon"), 1.0, "core_signs"),
        ("sun_scorpio_capricorn_taurus", "太阳在天蝎/摩羯/金牛",
         lambda: any(extract_sign_name(p[1]) in ["天蝎座", "摩羯座", "金牛座"] for p in planet_info if p[0] == "Sun"), 1.0, "core_signs"),
        ("mars_capricorn_scorpio", "火星在摩羯/天蝎",
         lambda: any(extract_sign_name(p[1]) in ["摩羯座", "天蝎座"] for p in planet_info if p[0] == "Mars"), 1.0, "core_signs"),
        ("moon_pisces_cancer", "月亮在双鱼/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"] for p in planet_info if p[0] == "Moon"), -1.5, "core_signs"),
        ("sun_pisces_cancer", "太阳在双鱼/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"] for p in planet_info if p[0] == "Sun"), -1.0, "core_signs"),
        ("mars_cancer_pisces", "火星在巨蟹/双鱼",
         lambda: any(extract_sign_name(p[1]) in ["巨蟹座", "双鱼座"] for p in planet_info if p[0] == "Mars"), -0.5, "core_signs"),
        # 2. 宫位影响（最高3分）
        ("saturn_1st_6th_10th", "土星在第1/6/10宫",
         lambda: sum(2.0 for p in planet_info if p[0] == "Saturn" and p[2] in ["1宫", "6宫", "10宫"]), None, "house_influence"),
        ("moon_2nd", "月亮在第2宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] == "2宫"), None, "house_influence"),
        ("mars_10th", "火星在第10宫",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mars" and p[2] == "10宫"), None, "house_influence"),
        ("moon_mars_12th", "月亮/火星在第12宫",
         lambda: sum(-1.5 for p in planet_info if p[0] in ["Moon", "Mars"] and p[2] == "12宫"), None, "house_influence"),
        ("moon_4th", "月亮在第4宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] == "4宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("saturn_sun_moon_conj_trine", "土星与太阳/月亮合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Sun", "Moon"] and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Sun", "Moon"] and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("saturn_sun_moon_sextile", "土星与太阳/月亮六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Sun", "Moon"] and info["point2"] == "Saturn" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Sun", "Moon"] and info["point1"] == "Saturn" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mars_saturn_conj_trine", "火星与土星三分相/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mars_pluto_conj_trine", "火星与冥王合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("moon_neptune_conj_square", "月亮与海王合相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("moon_neptune_opposition", "月亮与海王冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] == "冲相") or
                        (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("mars_moon_neptune_opposition", "火星/月亮与海王冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mars", "Moon"] and info["point2"] == "Neptune" and info["aspect_type"] == "冲相") or
                        (info["point2"] in ["Mars", "Moon"] and info["point1"] == "Neptune" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("moon_pluto_opposition_square", "月亮与冥王冲相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Pluto" and info["aspect_type"] in ["冲相", "四分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Pluto" and info["aspect_type"] in ["冲相", "四分相"])), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("mars_capricorn_saturn_trine", "火星在摩羯且与土星三分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("moon_taurus_2nd", "月亮在金牛且在第2宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mars_scorpio_pluto_conj", "火星在天蝎且与冥王合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("sun_leo_saturn_trine", "太阳在狮子且与土星三分相",
         lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "狮子座" for p in planet_info) and
                 any((info["point1"] == "Sun" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Sun" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("asc_capricorn_mars_10th", "上升在摩羯+火星在第10宫",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "摩羯座" and
                 any(p[0] == "Mars" and p[2] == "10宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("moon_capricorn_saturn_trine_sextile", "月亮在摩羯且与土星三分相/六分相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] in ["三分相", "六分相"]) or
                     (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] in ["三分相", "六分相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_virgo_pluto_trine", "水星在处女且与冥王三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_pisces_neptune_square", "火星在双鱼且与海王四分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -0.5, "typical_strengthening"),
        ("moon_cancer_pisces_12th", "月亮在巨蟹/双鱼且在第12宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) in ["巨蟹座", "双鱼座"] and p[2] == "12宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("moon_pisces_mars_conj_opposition", "月亮在双鱼且与火星合相/冲相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Mars" and info["aspect_type"] in ["合相", "冲相"]) or
                     (info["point2"] == "Moon" and info["point1"] == "Mars" and info["aspect_type"] in ["合相", "冲相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("sun_moon_pisces_neptune_conj", "太阳/月亮在双鱼且与海王合相",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Sun", "Moon"] and extract_sign_name(p[1]) == "双鱼座" and
                     any((info["point1"] == p[0] and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                         (info["point2"] == p[0] and info["point1"] == "Neptune" and info["aspect_type"] == "合相")
                         for a in body_aspects for info in [extract_aspect_info(a["aspect"])])), None, "typical_strengthening"),
        ("asc_pisces_mars_6th", "上升在双鱼+火星在第6宫",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "双鱼座" and
                 any(p[0] == "Mars" and p[2] == "6宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mars_cancer_neptune_opposition", "火星在巨蟹且与海王冲相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_libra_uranus_square", "月亮在天秤且与天王四分相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "天秤座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Uranus" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Uranus" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mars_taurus_10th", "火星在金牛且在10宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "金牛座" and p[2] == "10宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("sun_taurus_saturn_conj", "太阳在金牛且与土星合相",
         lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Sun" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Sun" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_libra_12th", "火星在天秤且在12宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天秤座" and p[2] == "12宫" for p in planet_info), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("fortune_taurus_8th", "宿命点在金牛座第八宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "8宫" for p in asteroid_info if p[0] == "Fortune"), 2.0,
         "supplemental"),
        ("chiron_capricorn_6th", "凯龙星在摩羯座第六宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Chiron"), 2.0,
         "supplemental"),
        ("vesta_capricorn_6th", "灶神星在摩羯座第六宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vesta"), 1.0,
         "supplemental"),
        ("north_node_taurus_2nd", "北交点在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in asteroid_info if p[0] == "North_node"), 1.0,
         "supplemental"),
        ("chiron_cancer_4th", "凯龙星在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Chiron"), -2.0,
         "supplemental"),
        ("south_node_cancer_8th", "南交点在巨蟹座第八宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "8宫" for p in asteroid_info if p[0] == "South_node"),
         -1.0, "supplemental"),
        ("lilith_pisces_4th", "莉莉丝在双鱼座第四宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Lilith"), -1.0,
         "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "坚韧" if score > 5 else "脆弱"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_innovative_conservative(planet_info, asteroid_info, house_table, body_aspects):
    """计算创新 vs 守旧得分，基于星盘数据"""
    score = 3.0  # 基础分，设置为3.0以平衡创新/守旧（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位影响
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 3.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("mercury_uranus_mars_aquarius", "水星/天王星/火星在水瓶",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mercury", "Uranus", "Mars"] and
                     extract_sign_name(p[1]) == "水瓶座"), None, "core_signs"),
        ("sun_asc_sagittarius_aquarius_aries", "太阳/上升在射手/水瓶/白羊",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["射手座", "水瓶座", "白羊座"]) +
                 (1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["射手座", "水瓶座", "白羊座"] else 0), None, "core_signs"),
        ("mercury_gemini_sagittarius", "水星在双子/射手",
         lambda: any(extract_sign_name(p[1]) in ["双子座", "射手座"] for p in planet_info if p[0] == "Mercury"), 0.5, "core_signs"),
        ("mars_sagittarius", "火星在射手",
         lambda: any(extract_sign_name(p[1]) == "射手座" for p in planet_info if p[0] == "Mars"), 0.5, "core_signs"),
        ("mercury_mars_taurus_capricorn_cancer", "水星/火星在金牛/摩羯/巨蟹",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mercury", "Mars"] and
                     extract_sign_name(p[1]) in ["金牛座", "摩羯座", "巨蟹座"]), None, "core_signs"),
        ("moon_capricorn", "月亮在摩羯",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" for p in planet_info if p[0] == "Moon"), -1.0, "core_signs"),
        ("sun_asc_capricorn_taurus", "上升/太阳在摩羯/金牛",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["摩羯座", "金牛座"]) +
                 (-0.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["摩羯座", "金牛座"] else 0), None, "core_signs"),
        ("moon_taurus_cancer", "月亮在金牛/巨蟹",
         lambda: any(extract_sign_name(p[1]) in ["金牛座", "巨蟹座"] for p in planet_info if p[0] == "Moon"), -0.5, "core_signs"),
        # 2. 宫位影响（最高3分）
        ("mercury_uranus_11th", "水星/天王星在第11宫",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Mercury", "Uranus"] and p[2] == "11宫"), None, "house_influence"),
        ("mars_mercury_9th", "火星/水星在第9宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mars", "Mercury"] and p[2] == "9宫"), None, "house_influence"),
        ("mercury_3rd", "水星在第3宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "3宫"), None, "house_influence"),
        ("moon_mercury_2nd_4th_6th", "月亮/水星在第2/4/6宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Moon", "Mercury"] and p[2] in ["2宫", "4宫", "6宫"]), None, "house_influence"),
        ("mars_10th", "火星在第10宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and p[2] == "10宫"), None, "house_influence"),
        ("moon_6th", "月亮在第6宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Moon" and p[2] == "6宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("mercury_mars_uranus_conj_trine", "水星/火星与天王星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_mars_uranus_sextile", "水星/火星与天王星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Uranus" and info["aspect_type"] == "六分相") or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Uranus" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mercury_jupiter_conj_trine", "水星与木星三分相/合相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_mars_saturn_conj_square", "水星/火星与土星合相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mercury_mars_saturn_opposition", "水星/火星与土星冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] in ["Mercury", "Mars"] and info["point2"] == "Saturn" and info["aspect_type"] == "冲相") or
                        (info["point2"] in ["Mercury", "Mars"] and info["point1"] == "Saturn" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("moon_saturn_conj_square", "月亮与土星合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mercury_pluto_conj_square", "水星与冥王四分相/合相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("mercury_aquarius_uranus_trine", "水星在水瓶且与天王星三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_sagittarius_9th", "火星在射手且在9宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mercury_gemini_3rd", "水星在双子且在3宫",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双子座" and p[2] == "3宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("sun_aquarius_uranus_trine", "太阳在水瓶且与天王三分相",
         lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Sun" and info["point2"] == "Uranus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Sun" and info["point1"] == "Uranus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_taurus_saturn_conj", "水星在金牛且与土星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_capricorn_6th", "月亮在摩羯且在6宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mercury_cancer_4th", "水星在巨蟹且在4宫",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mars_capricorn_saturn_conj", "火星在摩羯且与土星合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_aries_uranus_sextile", "水星在白羊且与天王星六分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "六分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "六分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_aquarius_11th", "火星在水瓶且在11宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("moon_cancer_2nd", "月亮在巨蟹且在2宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "2宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mars_taurus_saturn_square", "火星在金牛且与土星四分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("north_node_aquarius_11th", "北交点在水瓶座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("fortune_aquarius_11th", "宿命点在水瓶座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info if p[0] == "Vertex"), 2.0, "supplemental"),
        ("pallas_aquarius_3rd", "智神星在水瓶座第三宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("lilith_gemini_5th", "莉莉丝在双子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Lilith"), 1.0, "supplemental"),
        ("south_node_taurus_4th", "南交点在金牛座第四宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "4宫" for p in asteroid_info if p[0] == "South_node"), -2.0, "supplemental"),
        ("ceres_scorpio_8th", "谷神星在天蝎座第八宫",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" and p[2] == "8宫" for p in asteroid_info if p[0] == "Ceres"), -2.0, "supplemental"),
        ("vesta_virgo_6th", "灶神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vesta"), -1.0, "supplemental"),
        ("pallas_taurus_2nd", "智神星在金牛座第二宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "创新" if score > 5 else "守旧"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_disciplined_spontaneous(planet_info, asteroid_info, house_table, body_aspects):
    """计算自律 vs 随性得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡自律/随性（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位影响
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 3.0,  # 典型强化组合
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("saturn_capricorn_virgo", "土星在摩羯/处女",
         lambda: any(extract_sign_name(p[1]) in ["摩羯座", "处女座"] for p in planet_info if p[0] == "Saturn"), 2.0, "core_signs"),
        ("mercury_mars_capricorn_virgo", "水星/火星在摩羯/处女",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Mercury", "Mars"] and
                     extract_sign_name(p[1]) in ["摩羯座", "处女座"]), None, "core_signs"),
        ("asc_sun_virgo", "上升/太阳在处女",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) == "处女座") +
                 (1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "处女座" else 0), None, "core_signs"),
        ("mars_scorpio", "火星在天蝎",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" for p in planet_info if p[0] == "Mars"), 1.0, "core_signs"),
        ("mars_moon_pisces_sagittarius", "火星/月亮在双鱼/射手",
         lambda: sum(-1.5 for p in planet_info if p[0] in ["Mars", "Moon"] and
                     extract_sign_name(p[1]) in ["双鱼座", "射手座"]), None, "core_signs"),
        ("asc_sun_mercury_sagittarius_pisces", "上升/太阳/水星在射手/双鱼",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Sun", "Mercury"] and
                     extract_sign_name(p[1]) in ["射手座", "双鱼座"]) +
                 (-1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["射手座", "双鱼座"] else 0), None, "core_signs"),
        # 2. 宫位影响（最高3分）
        ("saturn_1st_6th", "土星在1/6宫",
         lambda: sum(2.0 for p in planet_info if p[0] == "Saturn" and p[2] in ["1宫", "6宫"]), None, "house_influence"),
        ("mars_mercury_6th", "火星/水星在6宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mars", "Mercury"] and p[2] == "6宫"), None, "house_influence"),
        ("mercury_10th", "水星在10宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mercury" and p[2] == "10宫"), None, "house_influence"),
        ("mars_12th", "火星在12宫",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Mars" and p[2] == "12宫"), None, "house_influence"),
        ("moon_5th_12th", "月亮在5/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["5宫", "12宫"]), None, "house_influence"),
        ("mercury_5th", "水星在5宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "5宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("saturn_mars_conj_trine", "土星与火星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("saturn_mars_sextile", "土星与火星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "六分相") or
                        (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("saturn_mercury_trine", "土星与水星三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")), None, "aspect_influence"),
        ("mercury_pluto_conj_trine", "水星与冥王合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("saturn_sun_conj_trine", "土星与太阳合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Sun" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Sun" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mars_neptune_conj_square_opposition", "火星与海王星合相/四分/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_influence"),
        ("mercury_neptune_conj_square", "水星与海王合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相"])), None, "aspect_influence"),
        ("mars_uranus_opposition", "火星与天王冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "冲相") or
                        (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        # 4. 典型强化组合（最高3分）
        ("mars_virgo_6th", "火星在处女且在6宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mercury_capricorn_pluto_trine", "水星在摩羯且与冥王三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("saturn_capricorn_sun_trine", "土星在摩羯且与太阳三分相",
         lambda: any(p[0] == "Saturn" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Sun" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Sun" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_virgo_saturn_trine", "水星在处女且与土星三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "处女座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_scorpio_saturn_conj", "火星在天蝎且与土星合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_pisces_neptune_conj", "火星在双鱼且与海王合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_sagittarius_neptune_square", "水星在射手且与海王四分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_sagittarius_5th", "月亮在射手且在5宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "射手座" and p[2] == "5宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mercury_pisces_5th", "水星在双鱼且在5宫",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "5宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mars_sagittarius_uranus_opposition", "火星在射手且与天王冲相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("vesta_capricorn_6th", "灶神星在摩羯座第六宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vesta"), 2.0, "supplemental"),
        ("fortune_virgo_6th", "宿命点在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vertex"), 2.0, "supplemental"),
        ("ceres_libra_12th", "谷神星在天秤座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "天秤座" and p[2] == "12宫" for p in asteroid_info if p[0] == "Ceres"), 1.0, "supplemental"),
        ("pallas_capricorn_10th", "智神星在摩羯座第十宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("lilith_sagittarius_5th", "莉莉丝在射手座第五宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Lilith"), -2.0, "supplemental"),
        ("south_node_pisces_9th", "南交点在双鱼座第九宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "9宫" for p in asteroid_info if p[0] == "South_node"), -2.0, "supplemental"),
        ("fortune_gemini_3rd", "福点在双子座第三宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Fortune"), -1.0, "supplemental"),
        ("pallas_aries_1st", "智神星在白羊座第一宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "自律" if score > 5 else "随性"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_detailed_bigpicture(planet_info, asteroid_info, house_table, body_aspects):
    """计算细致 vs 宏观得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡细致/宏观（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位影响
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 3.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("mercury_virgo_taurus", "水星在处女/金牛",
         lambda: any(extract_sign_name(p[1]) in ["处女座", "金牛座"] for p in planet_info if p[0] == "Mercury"), 2.0, "core_signs"),
        ("mercury_capricorn", "水星在摩羯",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" for p in planet_info if p[0] == "Mercury"), 1.5, "core_signs"),
        ("moon_virgo_capricorn", "月亮在处女/摩羯",
         lambda: any(extract_sign_name(p[1]) in ["处女座", "摩羯座"] for p in planet_info if p[0] == "Moon"), 1.5, "core_signs"),
        ("asc_virgo_taurus", "上升在处女/金牛",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["处女座", "金牛座"], 1.5, "core_signs"),
        ("mercury_cancer", "水星在巨蟹",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" for p in planet_info if p[0] == "Mercury"), 1.0, "core_signs"),
        ("mercury_sagittarius_gemini_aquarius", "水星在射手/双子/水瓶",
         lambda: any(extract_sign_name(p[1]) in ["射手座", "双子座", "水瓶座"] for p in planet_info if p[0] == "Mercury"), -1.5, "core_signs"),
        ("asc_sun_sagittarius_aquarius", "上升/太阳在射手/水瓶",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["射手座", "水瓶座"]) +
                 (-1.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["射手座", "水瓶座"] else 0), None, "core_signs"),
        ("mars_sagittarius_aquarius", "火星在射手/水瓶",
         lambda: any(extract_sign_name(p[1]) in ["射手座", "水瓶座"] for p in planet_info if p[0] == "Mars"), -1.0, "core_signs"),
        ("mercury_aries", "水星在白羊",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Mercury"), -1.0, "core_signs"),
        ("mercury_libra", "水星在天秤",
         lambda: any(extract_sign_name(p[1]) == "天秤座" for p in planet_info if p[0] == "Mercury"), -0.5, "core_signs"),
        # 2. 宫位影响（最高3分）
        ("mercury_2nd_6th_8th", "水星在2/6/8宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mercury" and p[2] in ["2宫", "6宫", "8宫"]), None, "house_influence"),
        ("moon_6th", "月亮在6宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] == "6宫"), None, "house_influence"),
        ("mars_6th", "火星在6宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mars" and p[2] == "6宫"), None, "house_influence"),
        ("mercury_3rd", "水星在3宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "3宫"), None, "house_influence"),
        ("mercury_9th_11th", "水星在9/11宫",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Mercury" and p[2] in ["9宫", "11宫"]), None, "house_influence"),
        ("mars_9th", "火星在9宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "9宫"), None, "house_influence"),
        ("moon_9th_11th", "月亮在9/11宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["9宫", "11宫"]), None, "house_influence"),
        ("mercury_12th", "水星在12宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "12宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("mercury_saturn_conj_trine", "水星与土星合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_saturn_sextile", "水星与土星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "六分相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mercury_pluto_conj_trine", "水星与冥王合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("moon_saturn_trine", "月亮与土星三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")), None, "aspect_influence"),
        ("mercury_jupiter_conj_trine", "水星与木星合相/三分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_neptune_conj_square_opposition", "水星与海王合相/四分相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_influence"),
        ("mercury_uranus_conj_trine", "水星与天王合相/三分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_mars_moon_conj", "水星与火星/月亮合相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] in ["Mars", "Moon"] and info["aspect_type"] == "合相") or
                        (info["point2"] == "Mercury" and info["point1"] in ["Mars", "Moon"] and info["aspect_type"] == "合相")), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("mercury_moon_virgo_6th", "水星/月亮在处女且在6宫",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mercury", "Moon"] and
                     extract_sign_name(p[1]) == "处女座" and p[2] == "6宫"), None, "typical_strengthening"),
        ("mercury_taurus_capricorn_saturn_trine", "水星在金牛/摩羯且与土星三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) in ["金牛座", "摩羯座"] for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_capricorn_virgo_pluto_trine", "水星在摩羯/处女且与冥王三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) in ["摩羯座", "处女座"] for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_sagittarius_jupiter_conj", "水星在射手且与木星合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_gemini_9th", "水星在双子且在9宫",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双子座" and p[2] == "9宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("mercury_gemini_uranus_conj", "水星在双子且与天王合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_aquarius_neptune_square", "水星在水瓶且与海王四分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("asc_sagittarius_mercury_12th", "上升在射手+水星在12宫",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "射手座" and
                 any(p[0] == "Mercury" and p[2] == "12宫" for p in planet_info), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("vesta_virgo_6th", "灶神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vesta"), 2.0, "supplemental"),
        ("pallas_virgo_3rd", "智神星在处女座第三宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Pallas"), 2.0, "supplemental"),
        ("ceres_cancer_4th", "谷神星在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "Ceres"), 1.0, "supplemental"),
        ("fortune_taurus_6th", "宿命点在金牛座第六宫",
         lambda: any(extract_sign_name(p[1]) == "金牛座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Vertex"), 1.0, "supplemental"),
        ("north_node_sagittarius_9th", "北交点在射手座第九宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in asteroid_info if p[0] == "North_node"), -2.0, "supplemental"),
        ("pallas_aquarius_11th", "智神星在水瓶座第十一宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info if p[0] == "Pallas"), -2.0, "supplemental"),
        ("fortune_leo_5th", "宿命点在狮子座第五宫",
         lambda: any(extract_sign_name(p[1]) == "狮子座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Fortune"), -1.0, "supplemental"),
        ("moon_aquarius_9th", "月亮在水瓶座第九宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "9宫" for p in planet_info if p[0] == "Moon"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "细致" if score > 5 else "宏观"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}


def score_independent_dependent(planet_info, asteroid_info, house_table, body_aspects):
    """计算独立 vs 依赖得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡独立/依赖（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位影响
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 3.0,  # 典型强化组合
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("mars_sun_aries_capricorn", "火星/太阳在白羊/摩羯",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Mars", "Sun"] and
                     extract_sign_name(p[1]) in ["白羊座", "摩羯座"]), None, "core_signs"),
        ("asc_aquarius_capricorn", "上升在水瓶/摩羯",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["水瓶座", "摩羯座"], 1.0, "core_signs"),
        ("mercury_aquarius_capricorn_aries", "水星在水瓶/摩羯/白羊",
         lambda: any(extract_sign_name(p[1]) in ["水瓶座", "摩羯座", "白羊座"] for p in planet_info if p[0] == "Mercury"), 1.0, "core_signs"),
        ("moon_aquarius_sagittarius", "月亮在水瓶/射手",
         lambda: any(extract_sign_name(p[1]) in ["水瓶座", "射手座"] for p in planet_info if p[0] == "Moon"), 1.0, "core_signs"),
        ("venus_aries", "金星在白羊",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Venus"), 1.0, "core_signs"),
        ("moon_cancer_pisces", "月亮在巨蟹/双鱼",
         lambda: any(extract_sign_name(p[1]) in ["巨蟹座", "双鱼座"] for p in planet_info if p[0] == "Moon"), -1.5, "core_signs"),
        ("asc_sun_cancer_pisces", "上升/太阳在巨蟹/双鱼",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["巨蟹座", "双鱼座"]) +
                 (-1.0 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["巨蟹座", "双鱼座"] else 0), None, "core_signs"),
        ("asc_sun_libra", "上升/太阳在天秤",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) == "天秤座") +
                 (-0.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "天秤座" else 0), None, "core_signs"),
        ("venus_cancer_pisces_libra", "金星在巨蟹/双鱼/天秤",
         lambda: any(extract_sign_name(p[1]) in ["巨蟹座", "双鱼座", "天秤座"] for p in planet_info if p[0] == "Venus"), -1.0, "core_signs"),
        ("moon_taurus", "月亮在金牛",
         lambda: any(extract_sign_name(p[1]) == "金牛座" for p in planet_info if p[0] == "Moon"), -1.0, "core_signs"),
        # 2. 宫位影响（最高3分）
        ("mars_1st_10th", "火星在1/10宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] in ["1宫", "10宫"]), None, "house_influence"),
        ("moon_11th", "月亮在11宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] == "11宫"), None, "house_influence"),
        ("sun_10th", "太阳在10宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and p[2] == "10宫"), None, "house_influence"),
        ("mercury_3rd", "水星在3宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "3宫"), None, "house_influence"),
        ("moon_4th_7th_12th", "月亮在4/7/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["4宫", "7宫", "12宫"]), None, "house_influence"),
        ("venus_7th_12th", "金星在7/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Venus" and p[2] in ["7宫", "12宫"]), None, "house_influence"),
        ("sun_7th", "太阳在7宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Sun" and p[2] == "7宫"), None, "house_influence"),
        ("mars_12th", "火星在12宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and p[2] == "12宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("sun_uranus_conj_trine_sextile", "太阳与天王合相/三分相/六分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Sun" and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "三分相", "六分相"]) or
                        (info["point2"] == "Sun" and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "三分相", "六分相"])), None, "aspect_influence"),
        ("moon_uranus_conj_trine", "月亮与天王合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Uranus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mars_saturn_trine_conj", "火星与土星三分相/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] in ["三分相", "合相"]) or
                        (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] in ["三分相", "合相"])), None, "aspect_influence"),
        ("mercury_uranus_conj", "水星与天王合相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")), None, "aspect_influence"),
        ("moon_neptune_conj_square_opposition", "月亮与海王合相/四分相/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "四分相", "冲相"])), None, "aspect_influence"),
        ("venus_neptune_conj_opposition", "金星与海王合相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Venus" and info["point2"] == "Neptune" and info["aspect_type"] in ["合相", "冲相"]) or
                        (info["point2"] == "Venus" and info["point1"] == "Neptune" and info["aspect_type"] in ["合相", "冲相"])), None, "aspect_influence"),
        ("moon_venus_conj_trine", "月亮与金星合相/三分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Venus" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Moon" and info["point1"] == "Venus" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mars_neptune_square", "火星与海王四分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
                        (info["point2"] == "Mars" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("sun_aries_uranus_trine", "太阳在白羊且与天王三分相",
         lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Sun" and info["point2"] == "Uranus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Sun" and info["point1"] == "Uranus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_capricorn_1st", "火星在摩羯且在1宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "1宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("moon_aquarius_uranus_conj", "月亮在水瓶且与天王合相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_aquarius_uranus_trine", "水星在水瓶且与天王三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("moon_cancer_4th", "月亮在巨蟹且在4宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("venus_pisces_neptune_conj", "金星在双鱼且与海王合相",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Venus" and info["point2"] == "Neptune" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Venus" and info["point1"] == "Neptune" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_taurus_venus_conj", "月亮在金牛且与金星合相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Venus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Venus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("asc_libra_moon_12th", "上升在天秤+月亮在12宫",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "天秤座" and
                 any(p[0] == "Moon" and p[2] == "12宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("venus_cancer_7th", "金星在巨蟹且在7宫",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "7宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("moon_pisces_neptune_opposition", "月亮在双鱼且与海王冲相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("lilith_aries_1st", "莉莉丝在白羊座第一宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in asteroid_info if p[0] == "Lilith"), 2.0, "supplemental"),
        ("north_node_aquarius_10th", "北交点在水瓶座第十宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "10宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("pallas_sagittarius_3rd", "智神星在射手座第三宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("ceres_aries_5th", "谷神星在白羊座第五宫",
         lambda: any(extract_sign_name(p[1]) == "白羊座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Ceres"), 1.0, "supplemental"),
        ("south_node_cancer_4th", "南交点在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "South_node"), -2.0, "supplemental"),
        ("juno_libra_7th", "婚神星在天秤座第七宫",
         lambda: any(extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in asteroid_info if p[0] == "Juno"), -2.0, "supplemental"),
        ("ceres_virgo_6th", "谷神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Ceres"), -1.0, "supplemental"),
        ("moon_pisces_12th", "月亮在双鱼座第十二宫",
         lambda: any(extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in planet_info if p[0] == "Moon"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "独立" if score > 5 else "依赖"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}

def score_versatile_focused(planet_info, asteroid_info, house_table, body_aspects):
    """计算多变 vs 专注得分，基于星盘数据"""
    score = 4.5  # 基础分，设置为3.0以平衡多变/专注（5分为分界）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 3.0,  # 典型强化
        "supplemental": 2.0     # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("mercury_moon_gemini_sagittarius_aquarius", "水星/月亮在双子/射手/水瓶",
         lambda: sum(2.0 for p in planet_info if p[0] in ["Mercury", "Moon"] and
                     extract_sign_name(p[1]) in ["双子座", "射手座", "水瓶座"]), None, "core_signs"),
        ("asc_sun_gemini_sagittarius_aquarius", "上升/太阳在双子/射手/水瓶",
         lambda: sum(1.5 for p in planet_info if p[0] == "Sun" and extract_sign_name(p[1]) in ["双子座", "射手座", "水瓶座"]) +
                 (1.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["双子座", "射手座", "水瓶座"] else 0), None, "core_signs"),
        ("mars_gemini_sagittarius_aquarius", "火星在双子/射手/水瓶",
         lambda: any(extract_sign_name(p[1]) in ["双子座", "射手座", "水瓶座"] for p in planet_info if p[0] == "Mars"), 1.5, "core_signs"),
        ("venus_gemini", "金星在双子",
         lambda: any(extract_sign_name(p[1]) == "双子座" for p in planet_info if p[0] == "Venus"), 1.0, "core_signs"),
        ("mercury_aries", "水星在白羊",
         lambda: any(extract_sign_name(p[1]) == "白羊座" for p in planet_info if p[0] == "Mercury"), 0.5, "core_signs"),
        ("mercury_virgo_taurus", "水星在处女/金牛",
         lambda: any(extract_sign_name(p[1]) in ["处女座", "金牛座"] for p in planet_info if p[0] == "Mercury"), -2.0, "core_signs"),
        ("mercury_mars_sun_capricorn", "水星/火星/太阳在摩羯",
         lambda: sum(-1.5 for p in planet_info if p[0] in ["Mercury", "Mars", "Sun"] and
                     extract_sign_name(p[1]) == "摩羯座"), None, "core_signs"),
        ("moon_asc_earth", "月亮/上升在土象",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Moon" and extract_sign_name(p[1]) in ["金牛座", "处女座", "摩羯座"]) +
                 (-1.5 if extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in ["金牛座", "处女座", "摩羯座"] else 0), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("mercury_3rd_9th_11th", "水星在3/9/11宫",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mercury" and p[2] in ["3宫", "9宫", "11宫"]), None, "house_influence"),
        ("mars_9th", "火星在9宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] == "9宫"), None, "house_influence"),
        ("mars_venus_3rd", "火星/金星在3宫",
         lambda: sum(0.5 for p in planet_info if p[0] in ["Mars", "Venus"] and p[2] == "3宫"), None, "house_influence"),
        ("moon_3rd_9th_11th", "月亮在3/9/11宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["3宫", "9宫", "11宫"]), None, "house_influence"),
        ("mercury_12th", "水星在12宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "12宫"), None, "house_influence"),
        ("mercury_2nd_6th_8th", "水星在2/6/8宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and p[2] in ["2宫", "6宫", "8宫"]), None, "house_influence"),
        ("mars_10th", "火星在10宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "10宫"), None, "house_influence"),
        ("moon_6th", "月亮在6宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] == "6宫"), None, "house_influence"),
        ("moon_2nd", "月亮在2宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Moon" and p[2] == "2宫"), None, "house_influence"),
        ("mars_6th", "火星在6宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and p[2] == "6宫"), None, "house_influence"),
        ("mercury_4th", "水星在4宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "4宫"), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("mercury_jupiter_conj_trine", "水星与木星合相/三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_moon_neptune_conj_square_opposition", "水星/月亮与海王合相/四分相/冲相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Mercury", "Moon"] and info["point2"] == "Neptune") or
                         (info["point2"] in ["Mercury", "Moon"] and info["point1"] == "Neptune")) and
                        info["aspect_type"] in ["合相", "四分相", "冲相"]), None, "aspect_influence"),
        ("mercury_uranus_venus_trine", "水星与天王/金星三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] in ["Uranus", "Venus"] and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Mercury" and info["point1"] in ["Uranus", "Venus"] and info["aspect_type"] == "三分相")), None, "aspect_influence"),
        ("mercury_moon_uranus_conj_opposition", "水星/月亮与天王合相/冲相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Mercury", "Moon"] and info["point2"] == "Uranus") or
                         (info["point2"] in ["Mercury", "Moon"] and info["point1"] == "Uranus")) and
                        info["aspect_type"] in ["合相", "冲相"]), None, "aspect_influence"),
        ("mars_uranus_opposition", "火星与天王冲相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "冲相") or
                        (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "冲相")), None, "aspect_influence"),
        ("mercury_saturn_conj_trine", "水星与土星合相/三分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("mercury_saturn_sextile", "水星与土星六分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "六分相") or
                        (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "六分相")), None, "aspect_influence"),
        ("mercury_pluto_conj_trine", "水星与冥王合相/三分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"]) or
                        (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["合相", "三分相"])), None, "aspect_influence"),
        ("moon_saturn_trine", "月亮与土星三分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if (info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                        (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")), None, "aspect_influence"),
        # 4. 典型强化组合（最高3分）
        ("mercury_gemini_sagittarius_9th", "水星在双子/射手且在9宫",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) in ["双子座", "射手座"] and p[2] == "9宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mercury_gemini_uranus_neptune_conj", "水星在双子且与天王/海王合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] in ["Uranus", "Neptune"] and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] in ["Uranus", "Neptune"] and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_aries_uranus_opposition", "水星在白羊且与天王冲相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_aquarius_neptune_square", "水星在水瓶且与海王四分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mercury_sagittarius_jupiter_conj_trine", "水星在射手且与木星合相/三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"]) or
                     (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] in ["合相", "三分相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("mars_gemini_uranus_opposition", "火星在双子且与天王冲相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("moon_gemini_3rd", "月亮在双子且在3宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双子座" and p[2] == "3宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mars_capricorn_saturn_trine", "火星在摩羯且与土星三分相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_taurus_saturn_trine", "月亮在金牛且与土星三分相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_mercury_virgo_6th", "月亮/水星在处女且在6宫",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Moon", "Mercury"] and
                     extract_sign_name(p[1]) == "处女座" and p[2] == "6宫"), None, "typical_strengthening"),
        ("mercury_taurus_saturn_trine", "水星在金牛且与土星三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_taurus_pluto_conj", "水星在金牛且与冥王合相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mercury_capricorn_pluto_trine", "水星在摩羯且与冥王三分相",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("asc_virgo_mercury_6th", "上升在处女+水星在6宫",
         lambda: extract_sign_name(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) == "处女座" and
                 any(p[0] == "Mercury" and p[2] == "6宫" for p in planet_info), -1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("fortune_gemini_3rd", "福点在双子座第三宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Fortune"), 2.0, "supplemental"),
        ("north_node_gemini_9th", "北交点在双子座第九宫",
         lambda: any(extract_sign_name(p[1]) == "双子座" and p[2] == "9宫" for p in asteroid_info if p[0] == "North_node"), 2.0, "supplemental"),
        ("lilith_sagittarius_5th", "莉莉丝在射手座第五宫",
         lambda: any(extract_sign_name(p[1]) == "射手座" and p[2] == "5宫" for p in asteroid_info if p[0] == "Lilith"), 1.0, "supplemental"),
        ("pallas_aquarius_3rd", "智神星在水瓶座第三宫",
         lambda: any(extract_sign_name(p[1]) == "水瓶座" and p[2] == "3宫" for p in asteroid_info if p[0] == "Pallas"), 1.0, "supplemental"),
        ("fortune_scorpio_8th", "宿命点在天蝎座第八宫",
         lambda: any(extract_sign_name(p[1]) == "天蝎座" and p[2] == "8宫" for p in asteroid_info if p[0] == "Fortune"), -2.0, "supplemental"),
        ("vesta_capricorn_10th", "灶神星在摩羯座第十宫",
         lambda: any(extract_sign_name(p[1]) == "摩羯座" and p[2] == "10宫" for p in asteroid_info if p[0] == "Vesta"), -2.0, "supplemental"),
        ("pallas_virgo_6th", "智神星在处女座第六宫",
         lambda: any(extract_sign_name(p[1]) == "处女座" and p[2] == "6宫" for p in asteroid_info if p[0] == "Pallas"), -1.0, "supplemental"),
        ("north_node_cancer_4th", "北交点在巨蟹座第四宫",
         lambda: any(extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info if p[0] == "North_node"), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, min(10, score + applied_delta))
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "多变" if score > 5 else "专注"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return {"score": score, "label": label}
# 额外性格函数框架（固定 4 分）
def score_humor(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "幽默"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_responsibility(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "负责"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_curiosity(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "好奇"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_perseverance(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "坚持"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_frankness(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.5
    max_scores = {
        "core_signs": 4.0,  # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0  # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}
    rules = [
        # 1. 核心星座（最高4分）
        ("mars_aries_sagittarius_aquarius", "火星在白羊/射手/水瓶",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mars" and
                     extract_sign_name(p[1]) in ["白羊座", "射手座", "水瓶座"]), None, "core_signs"),
        ("mercury_sagittarius_aquarius", "水星在射手/水瓶",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mercury" and
                     extract_sign_name(p[1]) in ["射手座", "水瓶座"]), None, "core_signs"),
        ("asc_sun_aries_sagittarius", "上升/太阳在白羊/射手",
         lambda: sum (1.0 for p in planet_info if p[0] in ["Asc","Sun"] and
                    extract_sign_name(p[1]) in ["白羊座","射手座"]),None, "core_signs"),
        ("moon_aries", "月亮在白羊",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and
                     extract_sign_name(p[1]) == "白羊座"), None, "core_signs"),
        ("mercury_scorpio_pisces", "水星在天蝎/双鱼",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Mercury" and
                     extract_sign_name(p[1]) in ["天蝎座", "双鱼座"]), None, "core_signs"),
        ("mercury_cancer", "水星在巨蟹",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and
                     extract_sign_name(p[1]) == ["巨蟹座"]), None, "core_signs"),
    ("mercury_gemini", "水星在双子",
     lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and
                 extract_sign_name(p[1]) == ["双子座"]), None, "core_signs"),
    ("mars_gemini", "火星在双子",
    lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and
                extract_sign_name(p[1]) == ["双子座"]), None, "core_signs"),
    # 2. 宫位活跃（最高3分）
    ("mercury_1st_3rd_9th", "水星在1/3/9宫",
     lambda: sum(1.5 for p in planet_info if p[0] == "Mercury" and p[2] in ["1宫", "3宫", "9宫"]), None, "house_activity"),
    ("mars_3rd", "火星在3宫",
     lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] == "3宫"), None, "house_activity"),
    ("asc_sun_1st", "上升/太阳在1宫",
     lambda: sum(1.0 for p in planet_info if p[0] in["Asc", "Sun"] and p[2] == "1宫"),None, "house_activity"),
     ("mercury_12th", "水星在12宫",
     lambda: sum(-1.5 for p in planet_info if p[0] == "Mercury" and p[2] == "12宫"), None, "house_activity"),
    ("mars_12th", "火星在12宫",
     lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "12宫"), None, "house_activity"),
    ("moon_12th", "月亮在12宫",
     lambda: sum(-0.5 for p in planet_info if p[0] == "Moon" and p[2] == "12宫"), None, "house_activity"),
    ("mercury_8th", "水星在8宫",
     lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and p[2] == "8宫"), None, "house_activity"),
    # 3. 相位影响（最高3分）
    ("mercury_mars_conj_trine", "水星与火星合相/三分相",
     lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Mars") or
        (info["point2"] == "Mercury" and info["point1"] == "Mars")) and
        info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("mercury_mars_sextile", "水星与火星六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Mars") or
        (info["point2"] == "Mercury" and info["point1"] == "Mars")) and
        info["aspect_type"] == "六分相"), None, "aspect_influence"),
        ("mercury_jupiter_trine", "水星与木星三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Jupiter") or
        (info["point2"] == "Mercury" and info["point1"] == "Jupiter")) and
        info["aspect_type"] == "三分相"), None, "aspect_influence"),
        ("mercury_sun_conj", "水星与太阳合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Sun") or
        (info["point2"] == "Mercury" and info["point1"] == "Sun")) and
        info["aspect_type"] == "合相"), None, "aspect_influence"),
        ("mercury_neptune_conj_opposition_square", "水星与海王合相/冲相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Neptune") or
        (info["point2"] == "Mercury" and info["point1"] == "Neptune")) and
        info["aspect_type"] in ["合相", "冲相", "四分相"]), None, "aspect_influence"),
        ("mercury_pluto_conj_square", "水星与冥王合相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Pluto") or
        (info["point2"] == "Mercury" and info["point1"] == "Pluto")) and
        info["aspect_type"] in ["合相", "四分相"]), None, "aspect_influence"),
        ("mercury_pluto_opposition", "水星与冥王冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Pluto") or
        (info["point2"] == "Mercury" and info["point1"] == "Pluto")) and
        info["aspect_type"] == "冲相"), None, "aspect_influence"),
        ("mercury_uranus_conj_trine_sextile", "水星与天王合相/三分相/六分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Uranus") or
        (info["point2"] == "Mercury" and info["point1"] == "Uranus")) and
        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("mercury_uranus_opposition_square", "水星与天王冲相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
    if ((info["point1"] == "Mercury" and info["point2"] == "Uranus") or
        (info["point2"] == "Mercury" and info["point1"] == "Uranus")) and
        info["aspect_type"] in ["冲相", "四分相"]), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("mercury_sagittarius_jupiter_trine_mars_sagittarius", "水星在射手且与木星三分相+火星在射手",
         lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info[
                     "aspect_type"] == "三分相") or
    (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
    ("mercury_sagittarius_9th_mars_trine", "水星在射手且在9宫且与火星三分相",
    lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "三分相") or
    (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "三分相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
    ("mercury_aquarius_9th_mars_sextile", "水星在水瓶且在9宫且与火星六分相",
    lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "水瓶座" and p[2] == "9宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Mars" and info["aspect_type"] == "六分相") or
    (info["point2"] == "Mercury" and info["point1"] == "Mars" and info["aspect_type"] == "六分相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
    ("mars_aries_mercury_1st_sun_conj", "火星在白羊+水星在1宫且与太阳合相",
    lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
            any(p[0] == "Mercury" and p[2] == "1宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Sun" and info["aspect_type"] == "合相") or
    (info["point2"] == "Mercury" and info["point1"] == "Sun" and info["aspect_type"] == "合相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
    ("moon_aries_mars_3rd_mercury_jupiter_trine", "月亮在白羊+火星在3宫+水星与木星三分相",
    lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
            any(p[0] == "Mars" and p[2] == "3宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
    (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
    ("mercury_scorpio_12th_pluto_conj", "水星在天蝎且在12宫且与冥王合相",
    lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "天蝎座" and p[2] == "12宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
    (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
    ("mercury_pisces_neptune_square_mars_12th", "水星在双鱼且与海王四分相+火星在12宫",
    lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
            any(p[0] == "Mars" and p[2] == "12宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Neptune" and info["aspect_type"] == "四分相") or
    (info["point2"] == "Mercury" and info["point1"] == "Neptune" and info["aspect_type"] == "四分相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
    ("moon_scorpio_mercury_8th_pluto_opposition", "月亮在天蝎+水星在8宫且与冥王冲相",
    lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
            any(p[0] == "Mercury" and p[2] == "8宫" for p in planet_info) and
            any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "冲相") or
    (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "冲相")
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
    # 5. 补充规则（最高2分）
    ("chiron_1st_6th_12th_mercury_conj_trine", "凯龙星在1/6/12宫且与水星合相/三分相",
    lambda: any(p[0] == "Chiron" and p[2] in ["1宫", "6宫", "12宫"] for p in asteroid_info) and
            any(((info["point1"] == "Chiron" and info["point2"] == "Mercury") or
                 (info["point2"] == "Chiron" and info["point1"] == "Mercury")) and
    info["aspect_type"] in ["合相", "三分相"]
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
    ("chiron_3rd_uranus_neptune_pluto_square_opposition", "凯龙星在3宫且与天王/海王/冥王四分相/冲相",
    lambda: any(p[0] == "Chiron" and p[2] == "3宫" for p in asteroid_info) and
            any(((info["point1"] == "Chiron" and info["point2"] in ["Uranus", "Neptune", "Pluto"]) or
                 (info["point2"] == "Chiron" and info["point1"] in ["Uranus", "Neptune", "Pluto"])) and
    info["aspect_type"] in ["四分相", "冲相"]
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), -1.0, "supplemental"),
    ("lilith_aries_1st", "莉莉丝在白羊座且在1宫",
    lambda: any(p[0] == "Lilith" and extract_sign_name(p[1]) == "白羊座" and p[2] == "1宫" for p in
                asteroid_info), 1.0, "supplemental"),
    ("lilith_7th_neptune_square_opposition", "莉莉丝在7宫且与海王冲相/四分相",
     lambda: any(p[0] == "Lilith" and p[2] == "7宫" for p in asteroid_info) and
             any(((info["point1"] == "Lilith" and info["point2"] == "Neptune") or
                  (info["point2"] == "Lilith" and info["point1"] == "Neptune")) and
    info["aspect_type"] in ["冲相", "四分相"]
    for a in body_aspects for info in[extract_aspect_info(a["aspect"])]), -1.0, "supplemental"),
    ("north_node_aries_sagittarius_7th_9th", "北交点在白羊/射手且在7/9宫",
    lambda: any(p[0] == "North_node" and extract_sign_name(p[1]) in ["白羊座", "射手座"] and p[2] in ["7宫", "9宫"]
    for p in asteroid_info), 1.0, "supplemental"),
    ("south_node_libra_7th", "南交点在天秤座且在7宫",
    lambda: any(p[0] == "South_node" and extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in asteroid_info),
            -1.0, "supplemental"),
    ("south_node_pisces_12th", "南交点在双鱼且在12宫",
     lambda: any(
         p[0] == "South_node" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info),
     -1.0, "supplemental"),
    ("fortune_aquarius_11th", "福点在水瓶座且在11宫",
     lambda: any(p[0] == "Fortune" and extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info),
     1.0, "supplemental"),
    ("moon_gemini_chiron_12th", "月亮在双子+凯龙星在12宫",
     lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
             any(p[0] == "Chiron" and p[2] == "12宫" for p in asteroid_info), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, score + applied_delta)
            group_scores[group] += applied_delta
            print( f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")


    label = "坦率"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_decisiveness(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "果断"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_adaptability(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "适应"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_expression(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "表达"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_trust(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.5  # 基础分
    max_scores = {
        "core_signs": 4.0,  # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0  # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}
    rules = [
        # 1. 核心星座（最高4分）
        ("moon_venus_pisces_cancer", "月亮/金星在双鱼/巨蟹",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Moon", "Venus"] and
                     extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"]), None, "core_signs"),
        ("mercury_pisces_sagittarius", "水星在双鱼/射手",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mercury" and
                     extract_sign_name(p[1]) in ["双鱼座", "射手座"]), None, "core_signs"),
        ("asc_sun_pisces_cancer", "上升/太阳在双鱼/巨蟹",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Asc", "Sun"] and
                     extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"]), None, "core_signs"),
        ("moon_venus_scorpio_capricorn", "月亮/金星在天蝎/摩羯",
         lambda: sum(-1.5 for p in planet_info if p[0] in ["Moon", "Venus"] and
                     extract_sign_name(p[1]) in ["天蝎座", "摩羯座"]), None, "core_signs"),
        ("mercury_scorpio_capricorn", "水星在天蝎/摩羯",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and
                     extract_sign_name(p[1]) in ["天蝎座", "摩羯座"]), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("moon_venus_4th_12th", "月亮/金星在4宫/12宫",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Moon", "Venus"] and p[2] in ["4宫", "12宫"]), None,
         "house_activity"),
        ("mercury_9th", "水星在9宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mercury" and p[2] == "9宫"), None, "house_activity"),
        ("moon_8th", "月亮在8宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] == "8宫"), None, "house_activity"),
        ("mercury_8th_12th", "水星在8宫/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and p[2] in ["8宫", "12宫"]), None,
         "house_activity"),
        ("venus_8th", "金星在8宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Venus" and p[2] == "8宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("moon_venus_neptune_conj_trine", "月亮/金星与海王合相/三分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Moon", "Venus"] and info["point2"] == "Neptune") or
                         (info["point2"] in ["Moon", "Venus"] and info["point1"] == "Neptune")) and
                     info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("moon_venus_neptune_sextile", "月亮/金星与海王六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Moon", "Venus"] and info["point2"] == "Neptune") or
                         (info["point2"] in ["Moon", "Venus"] and info["point1"] == "Neptune")) and
                     info["aspect_type"] == "六分相"), None, "aspect_influence"),
        ("mercury_jupiter_trine", "水星与木星三分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mercury" and info["point2"] == "Jupiter") or
                         (info["point2"] == "Mercury" and info["point1"] == "Jupiter")) and
                     info["aspect_type"] == "三分相"), None, "aspect_influence"),
        ("moon_pluto_conj_opposition_square", "月亮与冥王合相/冲相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Moon" and info["point2"] == "Pluto") or
                         (info["point2"] == "Moon" and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["合相", "冲相", "四分相"]), None, "aspect_influence"),
        ("mercury_pluto_conj_opposition_square", "水星与冥王合相/冲相/四分相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mercury" and info["point2"] == "Pluto") or
                         (info["point2"] == "Mercury" and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["合相", "冲相", "四分相"]), None, "aspect_influence"),
        ("mercury_neptune_trine_sextile", "水星与海王三分相/六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mercury" and info["point2"] == "Neptune") or
                         (info["point2"] == "Mercury" and info["point1"] == "Neptune")) and
                     info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("moon_saturn_conj_square", "月亮与土星合相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Moon" and info["point2"] == "Saturn") or
                         (info["point2"] == "Moon" and info["point1"] == "Saturn")) and
                     info["aspect_type"] in ["合相", "四分相"]), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("moon_pisces_neptune_trine_venus_pisces", "月亮在双鱼且与海王三分相+金星在双鱼",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any(p[0] == "Venus" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("venus_cancer_mercury_sagittarius_9th", "金星在巨蟹+水星在射手且在9宫",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
                 any(p[0] == "Mercury" and extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in planet_info),
         1.0, "typical_strengthening"),
        ("moon_4th_venus_12th_mercury_jupiter_trine", "月亮在4宫+金星在12宫+水星与木星三分相",
         lambda: any(p[0] == "Moon" and p[2] == "4宫" for p in planet_info) and
                 any(p[0] == "Venus" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Jupiter" and info[
                     "aspect_type"] == "三分相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("moon_scorpio_mercury_8th_pluto_conj", "月亮在天蝎+水星在8宫且与冥王合相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Mercury" and p[2] == "8宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("moon_cancer_neptune_sextile_trine_venus_4th", "月亮在巨蟹且与海王六分相/三分相+金星在4宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
                 any(p[0] == "Venus" and p[2] == "4宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] in ["六分相",
                                                                                                           "三分相"]) or
                     (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] in ["六分相",
                                                                                                           "三分相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mercury_8th_pluto_square_opposition", "水星在8宫且与冥王四分相/冲相",
         lambda: any(p[0] == "Mercury" and p[2] == "8宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] in ["四分相",
                                                                                                            "冲相"]) or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] in ["四分相",
                                                                                                            "冲相"])
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("venus_capricorn_mercury_scorpio_moon_8th", "金星在摩羯+水星在天蝎+月亮在8宫",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any(p[0] == "Mercury" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Moon" and p[2] == "8宫" for p in planet_info), -1.0, "typical_strengthening"),
        ("moon_capricorn_saturn_conj_mercury_12th", "月亮在摩羯且与土星合相+水星在12宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any(p[0] == "Mercury" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Saturn" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Saturn" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("moon_pisces_neptune_7th", "月亮在双鱼+海王星在7宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any(p[0] == "Neptune" and p[2] == "7宫" for p in planet_info), 1.0, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("north_node_pisces_12th", "北交点在双鱼且在12宫",
         lambda: any(
             p[0] == "North_node" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "12宫" for p in asteroid_info),
         1.0, "supplemental"),
        ("north_node_pisces_neptune_conj", "北交点在双鱼且与海王合相",
         lambda: any(p[0] == "North_node" and extract_sign_name(p[1]) == "双鱼座" for p in asteroid_info) and
                 any(((info["point1"] == "North_node" and info["point2"] == "Neptune") or
                      (info["point2"] == "North_node" and info["point1"] == "Neptune")) and
                     info["aspect_type"] == "合相"
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("south_node_sagittarius_9th", "南交点在射手且在9宫",
         lambda: any(
             p[0] == "South_node" and extract_sign_name(p[1]) == "射手座" and p[2] == "9宫" for p in asteroid_info),
         1.0, "supplemental"),
        ("south_node_cancer_4th", "南交点在巨蟹座且在4宫",
         lambda: any(
             p[0] == "South_node" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in asteroid_info),
         2.0, "supplemental"),
        ("venus_cancer_chiron_4th", "金星在巨蟹+凯龙星在4宫",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
                 any(p[0] == "Chiron" and p[2] == "4宫" for p in asteroid_info), 1.0, "supplemental"),
        ("lilith_11th_sun_libra", "莉莉丝在11宫且太阳在天秤",
         lambda: any(p[0] == "Lilith" and p[2] == "11宫" for p in asteroid_info) and
                 any(p[0] == "Sun" and extract_sign_name(p[1]) == "天秤座" for p in planet_info), 1.0, "supplemental"),
        ("lilith_aquarius_11th", "莉莉丝在水瓶座且在11宫",
         lambda: any(
             p[0] == "Lilith" and extract_sign_name(p[1]) == "水瓶座" and p[2] == "11宫" for p in asteroid_info),-1.0, "supplemental"),

    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, score + applied_delta)
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "信赖"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_creativity(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "创意"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score



def score_loyalty(planet_info, asteroid_info, house_table, body_aspects):
    score = 5.0  # 基础分
    max_scores = {
        "core_signs": 4.0,  # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0  # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}
    rules = [
        # 1. 核心星座（最高4分）
        ("mars_aries_leo", "火星在白羊/狮子",
         lambda: sum(1.5 for p in planet_info if p[0] == "Mars" and
                     extract_sign_name(p[1]) in ["白羊座", "狮子座"]), None, "core_signs"),
        ("mars_sagittarius", "火星在射手",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and
                     extract_sign_name(p[1]) == "射手座"), None, "core_signs"),
        ("mars_aquarius", "火星在水瓶",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and
                     extract_sign_name(p[1]) == "水瓶座"), None, "core_signs"),
        ("sun_leo_sagittarius", "太阳在狮子/射手",
         lambda: sum(1.5 for p in planet_info if p[0] == "Sun" and
                     extract_sign_name(p[1]) in ["狮子座", "射手座"]), None, "core_signs"),
        ("sun_aries", "太阳在白羊",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and
                     extract_sign_name(p[1]) == "白羊座"), None, "core_signs"),
        ("moon_leo_cancer", "月亮在狮子/巨蟹",
        lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and
                    extract_sign_name(p[1]) in ["狮子座", "巨蟹座"]), None, "core_signs"),
        ("venus_aries_sagittarius", "金星在白羊/射手",
        lambda: sum(1.0 for p in planet_info if p[0] == "Venus" and
                    extract_sign_name(p[1]) in ["白羊座", "射手座"]), None, "core_signs"),
        ("moon_gemini_aquarius", "月亮在双子/水瓶",
        lambda: sum(-1.5 for p in planet_info if p[0] == "Moon" and
                    extract_sign_name(p[1]) in ["双子座", "水瓶座"]), None, "core_signs"),
        ("mercury_gemini_aquarius", "水星在双子/水瓶",
        lambda: sum(-1.0 for p in planet_info if p[0] == "Mercury" and
                    extract_sign_name(p[1]) in ["双子座", "水瓶座"]), None, "core_signs"),
        ("venus_gemini_aquarius", "金星在双子/水瓶",
        lambda: sum(-0.5 for p in planet_info if p[0] == "Venus" and
                    extract_sign_name(p[1]) in ["双子座", "水瓶座"]), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("mars_1st_5th_11th", "火星在1/5/11宫",
        lambda: sum(
            1.5 for p in planet_info if p[0] == "Mars" and p[2] in ["1宫", "5宫", "11宫"]), None, "house_activity"),
        ("sun_11th", "太阳在11宫",
        lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and p[2] == "11宫"), None, "house_activity"),
        ("moon_4th", "月亮在4宫",
        lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] == "4宫"), None, "house_activity"),
        ("mars_12th", "火星在12宫",
        lambda: sum(-1.0 for p in planet_info if p[0] == "Mars" and p[2] == "12宫"), None, "house_activity"),
        ("moon_venus_12th", "月亮/金星在12宫",
        lambda: sum(-0.5 for p in planet_info if p[0] in ["Moon", "Venus"] and p[2] == "12宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("mars_sun_conj_trine", "火星与太阳合相/三分相",
        lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Mars" and info["point2"] == "Sun") or
                        (info["point2"] == "Mars" and info["point1"] == "Sun")) and
                    info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("mars_sun_sextile", "火星与太阳六分相",
        lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Mars" and info["point2"] == "Sun") or
                        (info["point2"] == "Mars" and info["point1"] == "Sun")) and
                    info["aspect_type"] == "六分相"), None, "aspect_influence"),
        ("mars_jupiter_trine_sextile", "火星与木星三分相/六分相",
        lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Mars" and info["point2"] == "Jupiter") or
                        (info["point2"] == "Mars" and info["point1"] == "Jupiter")) and
                    info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("venus_mars_trine_conj", "金星与火星三分相/合相",
        lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Venus" and info["point2"] == "Mars") or
                        (info["point2"] == "Venus" and info["point1"] == "Mars")) and
                    info["aspect_type"] in ["三分相", "合相"]), None, "aspect_influence"),
        ("venus_uranus_square_opposition", "金星与天王四分相/冲相",
        lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Venus" and info["point2"] == "Uranus") or
                        (info["point2"] == "Venus" and info["point1"] == "Uranus")) and
                    info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("moon_uranus_conj_opposition_square", "月亮与天王合相/冲相/四分相",
        lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Moon" and info["point2"] == "Uranus") or
                        (info["point2"] == "Moon" and info["point1"] == "Uranus")) and
                    info["aspect_type"] in ["合相", "冲相", "四分相"]), None, "aspect_influence"),
        ("mercury_uranus_conj_opposition_square", "水星与天王合相/冲相/四分相",
        lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Mercury" and info["point2"] == "Uranus") or
                        (info["point2"] == "Mercury" and info["point1"] == "Uranus")) and
                    info["aspect_type"] in ["合相", "冲相", "四分相"]), None, "aspect_influence"),
        ("moon_neptune_square_opposition", "月亮与海王四分相/冲相",
        lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Moon" and info["point2"] == "Neptune") or
                        (info["point2"] == "Moon" and info["point1"] == "Neptune")) and
                    info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("mars_aries_jupiter_trine", "火星在白羊且与木星三分相",
        lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
        any((info["point1"] == "Mars" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
        (info["point2"] == "Mars" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
        for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5, "typical_strengthening"),
        ("mars_11th_sun_trine", "火星在11宫且与太阳三分相",
        lambda: any(p[0] == "Mars" and p[2] == "11宫" for p in planet_info) and
        any((info["point1"] == "Mars" and info["point2"] == "Sun" and info["aspect_type"] == "三分相") or
            (info["point2"] == "Mars" and info["point1"] == "Sun" and info["aspect_type"] == "三分相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5, "typical_strengthening"),
        ("sun_sagittarius_mars_5th", "太阳在射手+火星在5宫",
        lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "射手座" for p in planet_info) and
        any(p[0] == "Mars" and p[2] == "5宫" for p in planet_info), 1.5, "typical_strengthening"),
        ("moon_cancer_4th", "月亮在巨蟹且在4宫",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("venus_aries_mars_trine", "金星在白羊且与火星三分相",
        lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
        any((info["point1"] == "Venus" and info["point2"] == "Mars" and info["aspect_type"] == "三分相") or
            (info["point2"] == "Venus" and info["point1"] == "Mars" and info["aspect_type"] == "三分相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "typical_strengthening"),
        ("moon_leo_mars_1st", "月亮在狮子+火星在1宫",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "狮子座" for p in planet_info) and
        any(p[0] == "Mars" and p[2] == "1宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("moon_aquarius_uranus_square_opposition", "月亮在水瓶且与天王冲相/四分相",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
        any((info["point1"] == "Moon" and info["point2"] == "Uranus" and info["aspect_type"] in ["冲相", "四分相"]) or
            (info["point2"] == "Moon" and info["point1"] == "Uranus" and info["aspect_type"] in ["冲相", "四分相"])
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.5, "typical_strengthening"),
        ("venus_gemini_mercury_uranus_conj", "金星在双子+水星与天王合相",
        lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
        any((info["point1"] == "Mercury" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
            (info["point2"] == "Mercury" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("moon_gemini_neptune_opposition", "月亮在双子且与海王冲相",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双子座" for p in planet_info) and
        any((info["point1"] == "Moon" and info["point2"] == "Neptune" and info["aspect_type"] == "冲相") or
            (info["point2"] == "Moon" and info["point1"] == "Neptune" and info["aspect_type"] == "冲相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "typical_strengthening"),
        ("mars_moon_12th", "火星在12宫+月亮在12宫",
        lambda: any(p[0] == "Mars" and p[2] == "12宫" for p in planet_info) and
        any(p[0] == "Moon" and p[2] == "12宫" for p in planet_info), -0.5, "typical_strengthening"),
        ("mercury_capricorn_2nd", "水星在摩羯且在2宫",
        lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "2宫" for p in planet_info),
        -0.5, "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("vertex_1st_mars_conj", "宿命点在1宫且与火星合相",
        lambda: any(p[0] == "Vertex" and p[2] == "1宫" for p in asteroid_info) and
        any(((info["point1"] == "Vertex" and info["point2"] == "Mars") or
             (info["point2"] == "Vertex" and info["point1"] == "Mars")) and
            info["aspect_type"] == "合相"
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("vertex_11th_jupiter_conj_trine", "宿命点在11宫且与木星合相/三分相",
        lambda: any(p[0] == "Vertex" and p[2] == "11宫" for p in asteroid_info) and
        any(((info["point1"] == "Vertex" and info["point2"] == "Jupiter") or
             (info["point2"] == "Vertex" and info["point1"] == "Jupiter")) and
            info["aspect_type"] in ["合相", "三分相"]
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("chiron_11th_venus_trine", "凯龙星在11宫且与金星三分相",
        lambda: any(p[0] == "Chiron" and p[2] == "11宫" for p in asteroid_info) and
        any(((info["point1"] == "Chiron" and info["point2"] == "Venus") or
             (info["point2"] == "Chiron" and info["point1"] == "Venus")) and
            info["aspect_type"] == "三分相"
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("lilith_7th_neptune_square_opposition", "莉莉丝在7宫且与海王星四分相/冲相",
        lambda: any(p[0] == "Lilith" and p[2] == "7宫" for p in asteroid_info) and
        any(((info["point1"] == "Lilith" and info["point2"] == "Neptune") or
             (info["point2"] == "Lilith" and info["point1"] == "Neptune")) and
            info["aspect_type"] in ["四分相", "冲相"]
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "supplemental"),
        ("fortune_8th_uranus_neptune_square_opposition", "福点在8宫且与天王/海王冲相/四分相",
        lambda: any(p[0] == "Fortune" and p[2] == "8宫" for p in asteroid_info) and
        any(((info["point1"] == "Fortune" and info["point2"] in ["Uranus", "Neptune"]) or
             (info["point2"] == "Fortune" and info["point1"] in ["Uranus", "Neptune"])) and
            info["aspect_type"] in ["冲相", "四分相"]
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, score + applied_delta)
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "忠义"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_one(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def get_sign_element(sign):
    """返回星座的元素（火、土、风、水）"""
    elements = { "白羊座": "火", "狮子座": "火", "射手座": "火",
                 "金牛座": "土", "处女座": "土", "摩羯座": "土",
                 "双子座": "风", "天秤座": "风", "水瓶座": "风",
                 "巨蟹座": "水", "天蝎座": "水", "双鱼座": "水"
    }
    return elements.get(sign, "")

def check_grand_trine(planet_info, body_aspects, required_bodies=None, element=None):
    """检查是否形成大三角（三个星体在同一元素中，每对形成三分相）"""
    # 获取星体和星座 #
    allowed_bodies = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto","Asc", "Mc"]
    bodies = [(p[0], extract_sign_name(p[1])) for p in planet_info if p[0] in allowed_bodies]
    if required_bodies: bodies = [b for b in bodies if b[0] in required_bodies or not required_bodies]
    if element: bodies = [b for b in bodies if get_sign_element(b[1]) == element]
    # 检查三分相
    trines = [(info["point1"], info["point2"])
              for a in body_aspects
              for info in [extract_aspect_info(a["aspect"])]
              if info["aspect_type"] == "三分相"]

    for combo in combinations([b[0] for b in bodies], 3):
        b1, b2, b3 = combo
        signs = [b[1] for b in bodies if b[0] in combo]
        if len(set(get_sign_element(s) for s in signs if s)) != 1:
            continue
        if ((b1, b2) in trines or (b2, b1) in trines) and \
                ((b2, b3) in trines or (b3, b2) in trines) and \
                ((b1, b3) in trines or (b3, b1) in trines):
            if required_bodies:
                if all(r in combo for r in required_bodies):
                    return True
            else:
                return True
    return False

def check_minor_trine(planet_info, body_aspects, required_bodies):
    """检查是否形成小三角（一个三分相，两个六分相，包含指定星体）"""
    allowed_bodies = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto","Asc", "Mc"]
    # 获取星体 #
    bodies = [(p[0], extract_sign_name(p[1])) for p in planet_info if p[0] in allowed_bodies]
    bodies = [b for b in bodies if b[0] in required_bodies]

    # 检查三分相和六分相
    trines = [(info["point1"], info["point2"])
              for a in body_aspects
              for info in [extract_aspect_info(a["aspect"])]
              if info["aspect_type"] == "三分相"]
    sextiles = [(info["point1"], info["point2"])
                for a in body_aspects
                for info in [extract_aspect_info(a["aspect"])]
                if info["aspect_type"] == "六分相"]

    # 查找三个星体的组合
    for combo in combinations([b[0] for b in bodies], 3):
        b1, b2, b3 = combo
        # 检查是否有一个三分相和两个六分相
        if (((b1, b2) in trines or (b2, b1) in trines) and
            ((b2, b3) in sextiles or (b3, b2) in sextiles) and
            ((b1, b3) in sextiles or (b3, b1) in sextiles)) or \
            (((b2, b3) in trines or (b3, b2) in trines) and
             ((b1, b2) in sextiles or (b2, b1) in sextiles) and
             ((b1, b3) in sextiles or (b3, b1) in sextiles)) or \
            (((b1, b3) in trines or (b3, b1) in trines) and
             ((b1, b2) in sextiles or (b2, b1) in sextiles) and
             ((b2, b3) in sextiles or (b3, b2) in sextiles)):
             return True
    return False

def score_rich(planet_info, asteroid_info, house_table, body_aspects):
    """计算富贵得分，基于星盘数据"""
    score = 0.0  # 基础分，设置为0.0（单维富贵得分）
    max_scores = {
        "core_signs": 4.0,      # 核心星座
        "house_influence": 4.0,  # 宫位活跃
        "aspect_influence": 4.0,  # 相位影响
        "pattern_structure": 5.0,  # 格局结构
        "typical_strengthening": 3.0,  # 典型强化
        "supplemental": 3.0     # 补充规则 #
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("venus_taurus_libra_pisces", "金星在金牛/天秤/双鱼",
         lambda: sum(1.5 for p in planet_info if p[0] == "Venus" and
                     extract_sign_name(p[1]) in ["金牛座", "天秤座", "双鱼座"]), None, "core_signs"),
        ("jupiter_taurus_cancer_sagittarius_pisces", "木星在金牛/巨蟹/射手/双鱼",
         lambda: sum(1.5 for p in planet_info if p[0] == "Jupiter" and
                     extract_sign_name(p[1]) in ["金牛座", "巨蟹座", "射手座", "双鱼座"]), None, "core_signs"),
        ("sun_leo_sagittarius_aries", "太阳在狮子/射手/白羊",
         lambda: sum(1.0 for p in planet_info if p[0] == "Sun" and
                     extract_sign_name(p[1]) in ["狮子座", "射手座", "白羊座"]), None, "core_signs"),
        ("moon_taurus_cancer", "月亮在金牛/巨蟹",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and
                     extract_sign_name(p[1]) in ["金牛座", "巨蟹座"]), None, "core_signs"),
        ("venus_virgo", "金星在处女",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Venus" and
                     extract_sign_name(p[1]) == ["处女座"]), None, "core_signs"),
        ("jupiter_capricorn", "木星在摩羯",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Jupiter" and
                     extract_sign_name(p[1]) == ["摩羯座"]), None, "core_signs"),
        ("moon_sagittarius_aquarius", "月亮在射手/水瓶",
        lambda: sum(-0.5 for p in planet_info if p[0] == "Moon" and
                    extract_sign_name(p[1]) in ["射手座", "水瓶座"]), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("jupiter_2nd_5th_8th_10th", "木星在2/5/8/10宫",
        lambda: sum(1.5 for p in planet_info if
                    p[0] == "Jupiter" and p[2] in ["2宫", "5宫", "8宫", "10宫"]), None, "house_influence"),
        ("jupiter_11th", "木星在11宫",
        lambda: sum(0.5 for p in planet_info if p[0] == "Jupiter" and p[2] == "11宫"), None, "house_influence"),
        ("venus_2nd_5th_10th", "金星在2/5/10宫",
        lambda: sum(
            1.5 for p in planet_info if p[0] == "Venus" and p[2] in ["2宫", "5宫", "10宫"]), None, "house_influence"),
        ("venus_8th_11th", "金星在8/11宫",
        lambda: sum(1.0 for p in planet_info if p[0] == "Venus" and p[2] in ["8宫", "11宫"]), None, "house_influence"),
        ("sun_1st_2nd_5th_10th_11th", "太阳在1/2/5/10/11宫",
        lambda: sum(1.0 for p in planet_info if
                    p[0] == "Sun" and p[2] in ["1宫", "2宫", "5宫", "10宫", "11宫"]), None, "house_influence"),
        ("moon_2nd_4th_5th_8th", "月亮在2/4/5/8宫",
        lambda: sum(
            1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["2宫", "4宫", "5宫", "8宫"]), None, "house_influence"),
        ("pluto_2nd_8th_10th", "冥王在2/8/10宫",
        lambda: sum(
            1.0 for p in planet_info if p[0] == "Pluto" and p[2] in ["2宫", "8宫", "10宫"]), None, "house_influence"),
        ("saturn_2nd_6th_10th", "土星在2/6/10宫",
        lambda: sum(
            0.5 for p in planet_info if p[0] == "Saturn" and p[2] in ["2宫", "6宫", "10宫"]), None, "house_influence"),
        ("venus_jupiter_12th", "金星/木星在12宫",
        lambda: sum(-1.0 for p in planet_info if p[0] in ["Venus", "Jupiter"] and p[2] == "12宫"), None, "house_influence"),
        ("moon_6th_12th", "月亮在6/12宫",
        lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["6宫", "12宫"]), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("venus_jupiter_conj_trine_sextile", "金星与木星合相/三分相/六分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Venus" and info["point2"] == "Jupiter") or
                         (info["point2"] == "Venus" and info["point1"] == "Jupiter")) and
                        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("venus_sun_pluto_trine_sextile", "金星/太阳与冥王三分相/六分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Venus", "Sun"] and info["point2"] == "Pluto") or
                         (info["point2"] in ["Venus", "Sun"] and info["point1"] == "Pluto")) and
                        info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("jupiter_uranus_conj_trine_sextile", "木星与天王合相/三分相/六分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Jupiter" and info["point2"] == "Uranus") or
                         (info["point2"] == "Jupiter" and info["point1"] == "Uranus")) and
                        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("jupiter_pluto_conj_trine_sextile", "木星与冥王合相/三分相/六分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Jupiter" and info["point2"] == "Pluto") or
                         (info["point2"] == "Jupiter" and info["point1"] == "Pluto")) and
                        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("sun_jupiter_conj_trine_sextile", "太阳与木星合相/三分相/六分相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Sun" and info["point2"] == "Jupiter") or
                         (info["point2"] == "Sun" and info["point1"] == "Jupiter")) and
                        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("venus_jupiter_sun_saturn_conj_trine_sextile", "金星/木星/太阳与土星合相/三分相/六分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Venus", "Jupiter", "Sun"] and info["point2"] == "Saturn") or
                         (info["point2"] in ["Venus", "Jupiter", "Sun"] and info["point1"] == "Saturn")) and
                        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("sun_jupiter_venus_mc_conj_trine_sextile", "太阳/木星/金星与中天合相/三分相/六分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Sun", "Jupiter", "Venus"] and info["point2"] == "Mc") or
                         (info["point2"] in ["Sun", "Jupiter", "Venus"] and info["point1"] == "Mc")) and
                        info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("moon_venus_jupiter_conj_trine", "月亮与金星/木星合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Moon" and info["point2"] in ["Venus", "Jupiter"]) or
                         (info["point2"] == "Moon" and info["point1"] in ["Venus", "Jupiter"])) and
                        info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("moon_saturn_square_opposition", "月亮与土星四分相/冲相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Moon" and info["point2"] == "Saturn") or
                         (info["point2"] == "Moon" and info["point1"] == "Saturn")) and
                        info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("venus_neptune_square_opposition", "金星与海王冲相/四分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Venus" and info["point2"] == "Neptune") or
                         (info["point2"] == "Venus" and info["point1"] == "Neptune")) and
                        info["aspect_type"] in ["冲相", "四分相"]), None, "aspect_influence"),
        # 4. 格局结构（最高5分）
        ("earth_grand_trine", "土象大三角成立",
        lambda: check_grand_trine(planet_info, body_aspects, element="土"), 1.5, "pattern_structure"),
        ("fire_grand_trine", "火象大三角成立",
        lambda: check_grand_trine(planet_info, body_aspects, element="火"), 2.0, "pattern_structure"),
        ("grand_trine_venus_jupiter", "大三角（包含金星和木星）成立",
        lambda: check_grand_trine(planet_info, body_aspects, required_bodies=["Venus", "Jupiter"]), 2.0, "pattern_structure"),
        ("minor_trine_venus_jupiter_sun_uranus_pluto_mc",
        "小三角（包含金星/木星/太阳/天王/冥王/中天中的3个）成立",
        lambda: check_minor_trine(planet_info, body_aspects,
                                  required_bodies=["Venus", "Jupiter", "Sun", "Uranus", "Pluto", "Mc"]),
        1.5, "pattern_structure"),
        # 5. 典型强化（最高3分）
        ("venus_sagittarius_cancer_jupiter_libra_taurus", "金星在射手/巨蟹+木星在天秤/金牛",
        lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) in ["射手座", "巨蟹座"] for p in planet_info) and
        any(p[0] == "Jupiter" and extract_sign_name(p[1]) in ["天秤座", "金牛座"] for p in planet_info),
        1.5, "typical_strengthening"),
        ("venus_2nd_8th_jupiter_2nd_8th", "金星在2/8宫+木星在2/8宫",
        lambda: any(p[0] == "Venus" and p[2] in ["2宫", "8宫"] for p in planet_info) and
        any(p[0] == "Jupiter" and p[2] in ["2宫", "8宫"] for p in planet_info),
        1.0, "typical_strengthening"),
        ("jupiter_mc_conj_sun_mc_conj", "木星与中天合相+太阳与中天合相",
        lambda: any((info["point1"] == "Jupiter" and info["point2"] == "Mc" and info["aspect_type"] == "合相") or
                    (info["point2"] == "Jupiter" and info["point1"] == "Mc" and info["aspect_type"] == "合相")
                    for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
        any((info["point1"] == "Sun" and info["point2"] == "Mc" and info["aspect_type"] == "合相") or
            (info["point2"] == "Sun" and info["point1"] == "Mc" and info["aspect_type"] == "合相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.5, "typical_strengthening"),
        ("sun_mc_conj_pluto_mc_conj", "太阳与中天合相+冥王与中天合相",
        lambda: any((info["point1"] == "Sun" and info["point2"] == "Mc" and info["aspect_type"] == "合相") or
                    (info["point2"] == "Sun" and info["point1"] == "Mc" and info["aspect_type"] == "合相")
                    for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
        any((info["point1"] == "Pluto" and info["point2"] == "Mc" and info["aspect_type"] == "合相") or
            (info["point2"] == "Pluto" and info["point1"] == "Mc" and info["aspect_type"] == "合相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.0, "typical_strengthening"),
        ("jupiter_2nd_8th_uranus_trine_sextile", "木星在2宫/8宫且与天王三分/六合",
        lambda: any(p[0] == "Jupiter" and p[2] in ["2宫", "8宫"] for p in planet_info) and
        any((info["point1"] == "Jupiter" and info["point2"] == "Uranus" and info["aspect_type"] in ["三分相", "六分相"]) or
            (info["point2"] == "Jupiter" and info["point1"] == "Uranus" and info["aspect_type"] in ["三分相", "六分相"])
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.0, "typical_strengthening"),
        ("venus_taurus_jupiter_trine", "金星在金牛且与木星三分相",
        lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
        any((info["point1"] == "Venus" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
            (info["point2"] == "Venus" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.0, "typical_strengthening"),
        ("jupiter_sagittarius_10th", "木星在射手且在10宫",
        lambda: any(p[0] == "Jupiter" and extract_sign_name(p[1]) == "射手座" and p[2] == "10宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("jupiter_pisces_11th", "木星在双鱼且在11宫",
         lambda: any(p[0] == "Jupiter" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "11宫" for p in planet_info),
         1.0, "typical_strengthening"),
        ("sun_leo_jupiter_trine", "太阳在狮子且与木星三分相",
         lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "狮子座" for p in planet_info) and
             any((info["point1"] == "Sun" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
                 (info["point2"] == "Sun" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
                 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
         1.0, "typical_strengthening"),
        ("moon_taurus_2nd", "月亮在金牛且在2宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in planet_info),
         1.0, "typical_strengthening"),
        ("venus_libra_mc_conj", "金星在天秤且与中天合相",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "天秤座" for p in planet_info) and
             any((info["point1"] == "Venus" and info["point2"] == "Mc" and info["aspect_type"] == "合相") or
                 (info["point2"] == "Venus" and info["point1"] == "Mc" and info["aspect_type"] == "合相")
                 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
         1.0, "typical_strengthening"),
        ("jupiter_cancer_venus_trine", "木星在巨蟹且与金星三分相",
         lambda: any(p[0] == "Jupiter" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
             any((info["point1"] == "Jupiter" and info["point2"] == "Venus" and info["aspect_type"] == "三分相") or
                 (info["point2"] == "Jupiter" and info["point1"] == "Venus" and info["aspect_type"] == "三分相")
                 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
         1.0, "typical_strengthening"),
        ("saturn_capricorn_aquarius_10th", "土星在摩羯/水瓶且在10宫",
         lambda: any(p[0] == "Saturn" and extract_sign_name(p[1]) in ["摩羯座", "水瓶座"] and p[2] == "10宫" for p in planet_info),
         1.0, "typical_strengthening"),
        # 6. 补充规则（最高2分）
        ("venus_north_node_conj", "金星与北交点合相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Venus" and info["point2"] == "North_node") or
                         (info["point2"] == "Venus" and info["point1"] == "North_node")) and
                        info["aspect_type"] == "合相"), None, "supplemental"),
        ("pluto_8th_vertex_conj", "冥王在8宫且与宿命点合相",
         lambda: any(p[0] == "Pluto" and p[2] == "8宫" for p in planet_info) and
             any(((info["point1"] == "Pluto" and info["point2"] == "Vertex") or
                  (info["point2"] == "Pluto" and info["point1"] == "Vertex")) and
                 info["aspect_type"] == "合相"
                 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("jupiter_2nd_vertex_conj", "木星在2宫且与宿命点合相",
         lambda: any(p[0] == "Jupiter" and p[2] == "2宫" for p in planet_info) and
             any(((info["point1"] == "Jupiter" and info["point2"] == "Vertex") or
                  (info["point2"] == "Jupiter" and info["point1"] == "Vertex")) and
                 info["aspect_type"] == "合相"
                 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("fortune_2nd_10th", "福点在2/10宫",
         lambda: sum(0.5 for p in asteroid_info if p[0] == "Fortune" and p[2] in ["2宫", "10宫"]), None, "supplemental"),
        ("jupiter_venus_fortune_conj_trine", "木星/金星与福点合相/三分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Jupiter", "Venus"] and info["point2"] == "Fortune") or
                         (info["point2"] in ["Jupiter", "Venus"] and info["point1"] == "Fortune")) and
                        info["aspect_type"] in ["合相", "三分相"]), None, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, score + applied_delta)
            group_scores[group] += applied_delta
            print(f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "富贵"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_lucky(planet_info, asteroid_info, house_table, body_aspects):
    score = 2
    max_scores = {
        "core_signs": 4.0,
        "house_influence": 3.0,
        "aspect_influence": 4.0,
        "pattern_structure": 4.0,
        "typical_strengthening": 3.0,
        "supplemental": 2.0
    }
    group_scores = {group: 0.0 for group in max_scores}

    rules = [
        # 1. 核心星座（最高4分）
        ("jupiter_taurus_cancer_sagittarius_pisces", "木星在金牛/巨蟹/射手/双鱼",
         lambda: sum(1.5 for p in planet_info if p[0] == "Jupiter" and
                     extract_sign_name(p[1]) in ["金牛座", "巨蟹座", "射手座", "双鱼座"]), None, "core_signs"),
        ("venus_taurus_libra_pisces", "金星在金牛/天秤/双鱼",
         lambda: sum(1.0 for p in planet_info if p[0] == "Venus" and
                     extract_sign_name(p[1]) in ["金牛座", "天秤座", "双鱼座"]), None, "core_signs"),
        ("moon_taurus_cancer_pisces", "月亮在金牛/巨蟹/双鱼",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and
                     extract_sign_name(p[1]) in ["金牛座", "巨蟹座", "双鱼座"]), None, "core_signs"),
        ("moon_virgo", "月亮在处女",
         lambda: sum(1.5 for p in planet_info if p[0] == "Moon" and
                     extract_sign_name(p[1]) == ["处女座"]), None, "core_signs"),
        ("sun_asc_sagittarius_taurus_cancer_libra_pisces", "太阳/上升在射手/金牛/巨蟹/天秤/双鱼",
         lambda: sum(0.5 for p in planet_info if p[0] in ["Sun", "Asc"] and
                     extract_sign_name(p[1]) in ["射手座", "金牛座", "巨蟹座", "天秤座", "双鱼座"]), None, "core_signs"),
        ("sun_asc_mars_scorpio_capricorn", "太阳/上升/火星在天蝎/摩羯",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Sun", "Asc", "Mars"] and
                     extract_sign_name(p[1]) in ["天蝎座", "摩羯座"]), None, "core_signs"),
        ("saturn_capricorn_aquarius", "土星在摩羯/水瓶",
         lambda: sum(0.5 for p in planet_info if p[0] == "Saturn" and
                     extract_sign_name(p[1]) in ["摩羯座", "水瓶座"]), None, "core_signs"),
        ("jupiter_capricorn_aquarius", "木星在摩羯/水瓶",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Jupiter" and
                     extract_sign_name(p[1]) in ["摩羯座", "水瓶座"]), None, "core_signs"),
        ("moon_scorpio_capricorn", "月亮在天蝎/摩羯",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Moon" and
                     extract_sign_name(p[1]) in ["天蝎座", "摩羯座"]), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("jupiter_2nd_4th_5th_9th_11th", "木星在2/4/5/9/11宫",
         lambda: sum(1.5 for p in planet_info if p[0] == "Jupiter" and p[2] in ["2宫", "4宫", "5宫", "9宫", "11宫"]), None, "house_influence"),
        ("venus_2nd_5th_9th_11th", "金星在2/5/9/11宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Venus" and p[2] in ["2宫", "5宫", "9宫", "11宫"]), None, "house_influence"),
        ("moon_4th_5th_11th", "月亮在4/5/11宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["4宫", "5宫", "11宫"]), None, "house_influence"),
        ("sun_9th_11th", "太阳在9/11宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Sun" and p[2] in ["9宫", "11宫"]), None, "house_influence"),
        ("saturn_2nd", "土星在2宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Saturn" and p[2] == ["2宫"]), None, "house_influence"),
        ("jupiter_6th_12th", "木星在6/12宫",
         lambda: sum(-1.5 for p in planet_info if p[0] == "Jupiter" and p[2] in ["6宫", "12宫"]), None, "house_influence"),
        ("sun_asc_moon_6th_8th_12th", "太阳/上升/月亮在6/8/12",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Sun", "Asc", "Moon"] and p[2] in ["6宫", "8宫", "12宫"]), None, "house_influence"),
        ("saturn_6th_12th", "土星在6/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Saturn" and p[2] in ["6宫", "12宫"]), None, "house_influence"),
        ("venus_8th_12th", "金星在8/12宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Venus" and p[2] in ["8宫", "12宫"]), None, "house_influence"),
        # 3. 相位影响（最高3分）
        ("jupiter_sun_conj_trine_sextile", "木星与太阳合相/三分/六合",
        lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Jupiter" and info["point2"] == "Sun") or
                        (info["point2"] == "Jupiter" and info["point1"] == "Sun")) and
                    info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("jupiter_venus_conj_trine_sextile", "木星与金星合相/三分/六合",
        lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Jupiter" and info["point2"] == "Venus") or
                        (info["point2"] == "Jupiter" and info["point1"] == "Venus")) and
                    info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("jupiter_moon_conj_trine_sextile", "木星与月亮合相/三分/六合",
        lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Jupiter" and info["point2"] == "Moon") or
                        (info["point2"] == "Jupiter" and info["point1"] == "Moon")) and
                    info["aspect_type"] in ["合相", "三分相", "六分相"]), None, "aspect_influence"),
        ("jupiter_mc_conj_trine", "木星与中天合相/三分",
        lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Jupiter" and info["point2"] == "Mc") or
                        (info["point2"] == "Jupiter" and info["point1"] == "Mc")) and
                    info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("jupiter_asc_conj_trine", "木星与上升合相/三分",
        lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Jupiter" and info["point2"] == "Asc") or
                        (info["point2"] == "Jupiter" and info["point1"] == "Asc")) and
                    info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("moon_sun_venus_trine_sextile", "月亮/太阳与金星三分/六合",
        lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] in ["Moon", "Sun"] and info["point2"] == "Venus") or
                        (info["point2"] in ["Moon", "Sun"] and info["point1"] == "Venus")) and
                    info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("moon_jupiter_trine_sextile", "月亮与木星三分/六合",
        lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == "Moon" and info["point2"] == "Jupiter") or
                        (info["point2"] == "Moon" and info["point1"] == "Jupiter")) and
                    info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("sun_moon_venus_jupiter_saturn_trine_sextile", "太阳/月亮/金星/木星与土星三分相/六分相",
        lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] in ["Sun", "Moon", "Venus", "Jupiter"] and info["point2"] == "Saturn") or
                        (info["point2"] in ["Sun", "Moon", "Venus", "Jupiter"] and info["point1"] == "Saturn")) and
                    info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("jupiter_uranus_trine_sextile", "木星与天王三分相/六分相",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Jupiter" and info["point2"] == "Uranus") or
                         (info["point2"] == "Jupiter" and info["point1"] == "Uranus")) and
                     info["aspect_type"] in ["三分相", "六分相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "火星/土星与天王四分相/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Mars", "Saturn"] and info["point2"] == "Uranus") or
                         (info["point2"] == ["Mars", "Saturn"] and info["point1"] == "Uranus")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "木星与天王四分相/冲相",
         lambda: sum(-1 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Jupiter"] and info["point2"] == "Uranus") or
                         (info["point2"] == ["Jupiter"] and info["point1"] == "Uranus")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "金星与天王四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Venus"] and info["point2"] == "Uranus") or
                         (info["point2"] == ["Venus"] and info["point1"] == "Uranus")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("jupiter_venus_neptune_square_opposition", "木星/金星/火星与海王四分相/冲相",
        lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] in ["Jupiter", "Venus", "Mars"] and info["point2"] == "Neptune") or
                        (info["point2"] in ["Jupiter", "Venus", "Mars"] and info["point1"] == "Neptune")) and
                    info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("jupiter_venus_neptune_square_opposition", "水星与海王四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Mercury"] and info["point2"] == "Neptune") or
                         (info["point2"] in ["Mercury"] and info["point1"] == "Neptune")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("jupiter_venus_neptune_square_opposition", "土星与海王四分相/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Saturn"] and info["point2"] == "Neptune") or
                         (info["point2"] in ["Saturn"] and info["point1"] == "Neptune")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("moon_sun_saturn_square_opposition", "金星/木星与土星四分相/冲相",
        lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] in [ "Jupiter", "Venus"] and info["point2"] == "Saturn") or
                        (info["point2"] in [ "Jupiter", "Venus"] and info["point1"] == "Saturn")) and
                    info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("moon_sun_saturn_square_opposition", "月亮/太阳与土星四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Moon", "Sun"] and info["point2"] == "Saturn") or
                         (info["point2"] in ["Moon", "Sun"] and info["point1"] == "Saturn")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "火星与土星四分相/冲相",
        lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] == ["Mars"] and info["point2"] == "Saturn") or
                        (info["point2"] == ["Mars"] and info["point1"] == "Saturn")) and
                    info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "水星/金星/月亮/太阳与木星四分相/冲相",
         lambda: sum(-1 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Mercury", "Venus", "Sun", "Moon"] and info["point2"] == "Jupiter") or
                         (info["point2"] == ["Mercury", "Venus", "Sun", "Moon"] and info["point1"] == "Jupiter")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mercury_sun_pluto_square_opposition", "水星/金星/木星/火星/土星与冥王四分相/冲相",
        lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                    if ((info["point1"] in ["Mercury", "Jupiter", "Venus", "Mars", "Saturn"] and info["point2"] == "Pluto") or
                        (info["point2"] in ["Mercury", "Jupiter", "Venus", "Mars", "Saturn"] and info["point1"] == "Pluto")) and
                    info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mercury_sun_pluto_square_opposition", "太阳/月亮与冥王四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] in ["Sun", "Moon"] and info["point2"] == "Pluto") or
                         (info["point2"] in ["Sun", "Moon"] and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "金星与火星四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Venus" and info["point2"] == "Mars") or
                         (info["point2"] == "Venus" and info["point1"] == "Mars")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "太阳与月亮四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Sun" and info["point2"] == "Moon") or
                         (info["point2"] == "Sun" and info["point1"] == "Moon")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "木星/月亮/太阳与火星四分相/冲相",
         lambda: sum(-1 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Jupiter", "Sun", "Moon"]and info["point2"] == "Mars") or
                         (info["point2"] == ["Jupiter", "Sun", "Moon"]and info["point1"] == "Mars")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "水星与火星四分相/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Venus"] and info["point2"] == "Mars") or
                         (info["point2"] == ["Venus"] and info["point1"] == "Mars")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "火星与上升四分相/冲相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Mars"] and info["point2"] == "Asc") or
                         (info["point2"] == ["Mars"] and info["point1"] == "Asc")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "木星/土星/天王/海王与上升四分相/冲相",
         lambda: sum(-1 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Jupiter", "Neptune", "Uranus"] and info["point2"] == "Asc") or
                         (info["point2"] == ["Jupiter", "Neptune", "Uranus"] and info["point1"] == "Asc")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        ("mars_saturn_square_opposition", "冥王与上升四分相/冲相",
         lambda: sum(-1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == ["Pluto"] and info["point2"] == "Asc") or
                         (info["point2"] == ["Pluto"] and info["point1"] == "Asc")) and
                     info["aspect_type"] in ["四分相", "冲相"]), None, "aspect_influence"),
        # 4. 格局结构（最高4分）
        ("grand_trine", "大三角成立",
        lambda: check_grand_trine(planet_info, body_aspects), 1.0, "pattern_structure"),
        ("grand_trine_venus_jupiter_moon", "大三角（含金星/木星/月亮）成立",
        lambda: check_grand_trine(planet_info, body_aspects,
                                  required_bodies=["Venus", "Jupiter", "Moon"]), 1.5, "pattern_structure"),
        ("earth_grand_trine", "土象大三角成立",
        lambda: check_grand_trine(planet_info, body_aspects, element="土"), 1.5, "pattern_structure"),
        ("air_grand_trine", "风象大三角成立",
        lambda: check_grand_trine(planet_info, body_aspects, element="风"), 1.0, "pattern_structure"),
        ("water_grand_trine", "水象大三角成立",
        lambda: check_grand_trine(planet_info, body_aspects, element="水"), 1.5, "pattern_structure"),
        ("minor_trine", "小三角成立",
        lambda: check_minor_trine(planet_info, body_aspects,
                                  required_bodies=["Sun", "Moon", "Venus", "Jupiter", "Mars", "Mercury", "Saturn", "Uranus",
                                                   "Neptune", "Pluto", "Asc", "Mc"]), 0.5, "pattern_structure"),
        ("minor_trine_venus_jupiter_sun_moon", "小三角（含金星/木星/太阳/月亮）成立",
        lambda: check_minor_trine(planet_info, body_aspects,
                                  required_bodies=["Venus", "Jupiter", "Sun", "Moon"]), 1.0, "pattern_structure"),
        # 5. 典型强化（最高3分）
        ("sun_cancer_4th", "太阳在巨蟹且在4宫",
        lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "巨蟹座" and p[2] == "4宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("moon_taurus_2nd", "月亮在金牛且在2宫",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "金牛座" and p[2] == "2宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("venus_libra_7th", "金星在天秤且在7宫",
        lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "天秤座" and p[2] == "7宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("mercury_pisces_5th", "水星在双鱼且在5宫",
        lambda: any(p[0] == "Mercury" and extract_sign_name(p[1]) == "双鱼座" and p[2] == "5宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("mars_scorpio_8th", "火星在天蝎且在8宫",
        lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天蝎座" and p[2] == "8宫" for p in planet_info),
        -1.5, "typical_strengthening"),
        ("moon_capricorn_6th", "月亮在摩羯且在6宫",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "摩羯座" and p[2] == "6宫" for p in planet_info),
        -1.5, "typical_strengthening"),
        ("sun_aries_12th", "太阳在白羊且在12宫",
        lambda: any(p[0] == "Sun" and extract_sign_name(p[1]) == "白羊座" and p[2] == "12宫" for p in planet_info),
        -1.5, "typical_strengthening"),
        ("venus_taurus_libra_jupiter_2nd_5th", "金星在金牛/天秤 + 木星在2/5宫",
        lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) in ["金牛座", "天秤座"] for p in planet_info) and
        any(p[0] == "Jupiter" and p[2] in ["2宫", "5宫"] for p in planet_info),
        1.5, "typical_strengthening"),
        ("moon_taurus_cancer_venus_jupiter_trine", "月亮在金牛/巨蟹 + 金星与木星三分相",
        lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) in ["金牛座", "巨蟹座"] for p in planet_info) and
        any((info["point1"] == "Venus" and info["point2"] == "Jupiter" and info["aspect_type"] == "三分相") or
            (info["point2"] == "Venus" and info["point1"] == "Jupiter" and info["aspect_type"] == "三分相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.5, "typical_strengthening"),
        ("jupiter_cancer_sun_jupiter_conj", "木星在巨蟹 + 太阳与木星合相",
        lambda: any(p[0] == "Jupiter" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
        any((info["point1"] == "Sun" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
            (info["point2"] == "Sun" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.5, "typical_strengthening"),
        ("jupiter_cancer_venus_jupiter_conj", "木星在巨蟹 + 金星与木星合相",
        lambda: any(p[0] == "Jupiter" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
        any((info["point1"] == "Venus" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
            (info["point2"] == "Venus" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.5, "typical_strengthening"),
        ("jupiter_11th_mc_conj", "木星在11宫且与中天合相",
        lambda: any(p[0] == "Jupiter" and p[2] == "11宫" for p in planet_info) and
        any((info["point1"] == "Jupiter" and info["point2"] == "Mc" and info["aspect_type"] == "合相") or
            (info["point2"] == "Jupiter" and info["point1"] == "Mc" and info["aspect_type"] == "合相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.0, "typical_strengthening"),
        ("jupiter_5th_sun_9th", "木星在5宫 + 太阳在9宫",
        lambda: any(p[0] == "Jupiter" and p[2] == "5宫" for p in planet_info) and
        any(p[0] == "Sun" and p[2] == "9宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("venus_5th_sun_9th", "金星在5宫 + 太阳在9宫",
        lambda: any(p[0] == "Venus" and p[2] == "5宫" for p in planet_info) and
        any(p[0] == "Sun" and p[2] == "9宫" for p in planet_info),
        1.0, "typical_strengthening"),
        ("jupiter_capricorn_saturn_trine", "木星在摩羯且与土星三分相",
        lambda: any(p[0] == "Jupiter" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
        any((info["point1"] == "Jupiter" and info["point2"] == "Saturn" and info["aspect_type"] == "三分相") or
            (info["point2"] == "Jupiter" and info["point1"] == "Saturn" and info["aspect_type"] == "三分相")
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        -0.5, "typical_strengthening"),
        ("venus_neptune_square_opposition_jupiter_12th", "金星与海王四分相/冲相 + 木星在12宫",
        lambda: any(p[0] == "Jupiter" and p[2] == "12宫" for p in planet_info) and
        any((info["point1"] == "Venus" and info["point2"] == "Neptune" and info["aspect_type"] in ["四分相", "冲相"]) or
            (info["point2"] == "Venus" and info["point1"] == "Neptune" and info["aspect_type"] in ["四分相", "冲相"])
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        -1.0, "typical_strengthening"),
        # 6. 补充规则（最高2分）
        ("fortune_1st_4th_7th_10th_conj_sun_moon_mercury_venus_mars_saturn_jupiter",
         "福点在1/4/7/10宫且与太阳/水/金/火/土/木合相",
        lambda: any(p[0] == "Fortune" and p[2] in ["1宫", "4宫", "7宫", "10宫"] for p in asteroid_info) and
        any(((info["point1"] == "Fortune" and info["point2"] in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Saturn",
                                                                 "Jupiter"]) or
             (info["point2"] == "Fortune" and info["point1"] in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Saturn",
                                                                 "Jupiter"])) and
            info["aspect_type"] == "合相"
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.0, "supplemental"),
        ("fortune_1st_4th_7th_10th_trine_sextile_sun_moon_venus_jupiter", "福点在1/4/7/10宫且与太阳/金/木三分相/六分相",
        lambda: any(p[0] == "Fortune" and p[2] in ["1宫", "4宫", "7宫", "10宫"] for p in asteroid_info) and
        any(((info["point1"] == "Fortune" and info["point2"] in ["Sun", "Moon", "Venus", "Jupiter"]) or
             (info["point2"] == "Fortune" and info["point1"] in ["Sun", "Moon", "Venus", "Jupiter"])) and
            info["aspect_type"] in ["三分相", "六分相"]
            for a in body_aspects for info in [extract_aspect_info(a["aspect"])]),
        1.0, "supplemental"),
    ]

    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, score + applied_delta)
            group_scores[group] += applied_delta
            print( f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "幸运"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def score_dark(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.5  # 基础分
    max_scores = {
        "core_signs": 4.0,  # 核心星座
        "house_activity": 3.0,  # 宫位活跃
        "aspect_influence": 3.0,  # 相位影响
        "typical_strengthening": 2.0,  # 典型强化
        "supplemental": 2.0  # 补充规则
    }
    group_scores = {group: 0.0 for group in max_scores}
    rules = [
        # 1. 核心星座（最高4分）
        ("mars_pluto_moon_scorpio", "火星/冥王/月亮在天蝎",
         lambda: sum(2.0 for p in planet_info if p[0] in ["Mars", "Pluto", "Moon"] and
                     extract_sign_name(p[1]) == "天蝎座"), None, "core_signs"),
        ("mars_pluto_capricorn", "火星/冥王在摩羯",
         lambda: sum(1.5 for p in planet_info if p[0] in ["Mars", "Pluto"] and
                     extract_sign_name(p[1]) == "摩羯座"), None, "core_signs"),
        ("mars_pluto_aries", "火星/冥王在白羊",
         lambda: sum(1.0 for p in planet_info if p[0] in ["Mars", "Pluto"] and
                     extract_sign_name(p[1]) == "白羊座"), None, "core_signs"),
        ("mars_leo", "火星在狮子",
         lambda: any(extract_sign_name(p[1]) == "狮子座" for p in planet_info if p[0] == "Mars"), 0.5, "core_signs"),
        ("moon_pisces_cancer", "月亮在双鱼/巨蟹",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Moon" and
                     extract_sign_name(p[1]) in ["双鱼座", "巨蟹座"]), None, "core_signs"),
        ("mars_pluto_pisces", "火星/冥王在双鱼",
         lambda: sum(-1.0 for p in planet_info if p[0] in ["Mars", "Pluto"] and
                     extract_sign_name(p[1]) == "双鱼座"), None, "core_signs"),
        # 2. 宫位活跃（最高3分）
        ("mars_8th", "火星在8宫",
         lambda: sum(2.0 for p in planet_info if p[0] == "Mars" and p[2] == "8宫"), None, "house_activity"),
        ("pluto_1st_8th", "冥王在1/8宫",
         lambda: sum(1.5 for p in planet_info if p[0] == "Pluto" and p[2] in ["1宫", "8宫"]), None, "house_activity"),
        ("moon_8th_12th", "月亮在8/12宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Moon" and p[2] in ["8宫", "12宫"]), None, "house_activity"),
        ("mars_12th", "火星在12宫",
         lambda: sum(1.0 for p in planet_info if p[0] == "Mars" and p[2] == "12宫"), None, "house_activity"),
        ("mercury_12th", "水星在12宫",
         lambda: sum(0.5 for p in planet_info if p[0] == "Mercury" and p[2] == "12宫"), None, "house_activity"),
        ("venus_7th_11th", "金星在7/11宫",
         lambda: sum(-1.0 for p in planet_info if p[0] == "Venus" and p[2] in ["7宫", "11宫"]), None,
         "house_activity"),
        ("mars_9th", "火星在9宫",
         lambda: sum(-0.5 for p in planet_info if p[0] == "Mars" and p[2] == "9宫"), None, "house_activity"),
        # 3. 相位影响（最高3分）
        ("mars_pluto_conj_square_opposition", "火星与冥王合相/四分/冲相",
         lambda: sum(2.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mars" and info["point2"] == "Pluto") or
                         (info["point2"] == "Mars" and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["合相", "四分相", "冲相"]), None, "aspect_influence"),
        ("moon_pluto_conj_opposition", "月亮与冥王合相/冲相",
         lambda: sum(1.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Moon" and info["point2"] == "Pluto") or
                         (info["point2"] == "Moon" and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["合相", "冲相"]), None, "aspect_influence"),
        ("mercury_pluto_conj_square", "水星与冥王合相/四分相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mercury" and info["point2"] == "Pluto") or
                         (info["point2"] == "Mercury" and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["合相", "四分相"]), None, "aspect_influence"),
        ("mars_uranus_square_conj", "火星与天王四分/合相",
         lambda: sum(1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mars" and info["point2"] == "Uranus") or
                         (info["point2"] == "Mars" and info["point1"] == "Uranus")) and
                     info["aspect_type"] in ["四分相", "合相"]), None, "aspect_influence"),
        ("mars_neptune_conj_square", "火星与海王合相/四分",
         lambda: sum(0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mars" and info["point2"] == "Neptune") or
                         (info["point2"] == "Mars" and info["point1"] == "Neptune")) and
                     info["aspect_type"] in ["合相", "四分相"]), None, "aspect_influence"),
        ("mars_saturn_conj_trine", "火星与土星合/三分相",
         lambda: sum(-1.0 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mars" and info["point2"] == "Saturn") or
                         (info["point2"] == "Mars" and info["point1"] == "Saturn")) and
                     info["aspect_type"] in ["合相", "三分相"]), None, "aspect_influence"),
        ("mercury_jupiter_trine", "水星与木星三分相",
         lambda: sum(-0.5 for a in body_aspects for info in [extract_aspect_info(a["aspect"])]
                     if ((info["point1"] == "Mercury" and info["point2"] == "Jupiter") or
                         (info["point2"] == "Mercury" and info["point1"] == "Jupiter")) and
                     info["aspect_type"] == "三分相"), None, "aspect_influence"),
        # 4. 典型强化（最高3分）
        ("mars_scorpio_pluto_conj_pluto_8th", "火星在天蝎且与冥王合相+冥王在8宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Pluto" and p[2] == "8宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5,
         "typical_strengthening"),
        ("pluto_capricorn_mars_12th_pluto_opposition", "冥王在摩羯+火星在12宫且与冥王冲相",
         lambda: any(p[0] == "Pluto" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any(p[0] == "Mars" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5,
         "typical_strengthening"),
        ("moon_scorpio_8th_pluto_conj", "月亮在天蝎且在8宫且与冥合相",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "天蝎座" and p[2] == "8宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5,
         "typical_strengthening"),
        ("mars_aries_pluto_square_pluto_aries", "火星在白羊且与冥王四分相+冥王在白羊",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any(p[0] == "Pluto" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("mars_8th_uranus_conj_mercury_12th", "火星在8宫且与天王合相+水星在12宫",
         lambda: any(p[0] == "Mars" and p[2] == "8宫" for p in planet_info) and
                 any(p[0] == "Mercury" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("pluto_1st_mars_12th_moon_8th", "冥王在1宫+火星在12宫+月亮在8宫",
         lambda: any(p[0] == "Pluto" and p[2] == "1宫" for p in planet_info) and
                 any(p[0] == "Mars" and p[2] == "12宫" for p in planet_info) and
                 any(p[0] == "Moon" and p[2] == "8宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mars_scorpio_mercury_12th_pluto_conj", "火星在天蝎+水星在12宫且与冥王合相",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Mercury" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Mercury" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mercury" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("pluto_scorpio_moon_scorpio_mars_12th", "冥王在天蝎+月亮在天蝎+火星在12宫",
         lambda: any(p[0] == "Pluto" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Moon" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Mars" and p[2] == "12宫" for p in planet_info), 1.0, "typical_strengthening"),
        ("mars_capricorn_pluto_square_pluto_8th", "火星在摩羯且与冥王四分相+冥王在8宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "摩羯座" for p in planet_info) and
                 any(p[0] == "Pluto" and p[2] == "8宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.5,
         "typical_strengthening"),
        ("mars_scorpio_uranus_square_mercury_12th", "火星在天蝎且与天王四分相+水星在12宫",
         lambda: any(p[0] == "Mars" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Mercury" and p[2] == "12宫" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Uranus" and info["aspect_type"] == "四分相") or
                     (info["point2"] == "Mars" and info["point1"] == "Uranus" and info["aspect_type"] == "四分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("pluto_aries_mars_aries_pluto_conj", "冥王在白羊+火星在白羊且与冥王合相",
         lambda: any(p[0] == "Pluto" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any(p[0] == "Mars" and extract_sign_name(p[1]) == "白羊座" for p in planet_info) and
                 any((info["point1"] == "Mars" and info["point2"] == "Pluto" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Mars" and info["point1"] == "Pluto" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("moon_scorpio_pluto_opposition_mars_8th", "月亮在天蝎且与冥王冲相+火星在8宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "天蝎座" for p in planet_info) and
                 any(p[0] == "Mars" and p[2] == "8宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Pluto" and info["aspect_type"] == "冲相") or
                     (info["point2"] == "Moon" and info["point1"] == "Pluto" and info["aspect_type"] == "冲相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0,
         "typical_strengthening"),
        ("jupiter_1st_sun_trine_mercury_9th", "木星在1宫且与太阳三分相+水星在9宫",
         lambda: any(p[0] == "Jupiter" and p[2] == "1宫" for p in planet_info) and
                 any(p[0] == "Mercury" and p[2] == "9宫" for p in planet_info) and
                 any((info["point1"] == "Jupiter" and info["point2"] == "Sun" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Jupiter" and info["point1"] == "Sun" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("moon_pisces_venus_trine_venus_cancer", "月亮在双鱼且与金星三分相+金星在巨蟹",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "双鱼座" for p in planet_info) and
                 any(p[0] == "Venus" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Venus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Venus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("moon_aquarius_jupiter_conj_jupiter_11th", "月亮在水瓶且与木星合相+木星在11宫",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "水瓶座" for p in planet_info) and
                 any(p[0] == "Jupiter" and p[2] == "11宫" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Jupiter" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Jupiter" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("moon_cancer_venus_conj_venus_libra", "月亮在巨蟹且与金星合相+金星在天秤",
         lambda: any(p[0] == "Moon" and extract_sign_name(p[1]) == "巨蟹座" for p in planet_info) and
                 any(p[0] == "Venus" and extract_sign_name(p[1]) == "天秤座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Venus" and info["aspect_type"] == "合相") or
                     (info["point2"] == "Moon" and info["point1"] == "Venus" and info["aspect_type"] == "合相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        ("venus_taurus_moon_taurus_venus_trine", "金星在金牛+月亮在金牛且与金星三分相",
         lambda: any(p[0] == "Venus" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any(p[0] == "Moon" and extract_sign_name(p[1]) == "金牛座" for p in planet_info) and
                 any((info["point1"] == "Moon" and info["point2"] == "Venus" and info["aspect_type"] == "三分相") or
                     (info["point2"] == "Moon" and info["point1"] == "Venus" and info["aspect_type"] == "三分相")
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), -1.0,
         "typical_strengthening"),
        # 5. 补充规则（最高2分）
        ("lilith_8th_12th_mars_pluto_conj_square_opposition", "莉莉丝在8/12宫且与火星/冥王合相/冲相/四分相",
         lambda: any(p[0] == "Lilith" and p[2] in ["8宫", "12宫"] for p in asteroid_info) and
                 any(((info["point1"] == "Lilith" and info["point2"] in ["Mars", "Pluto"]) or
                      (info["point2"] == "Lilith" and info["point1"] in ["Mars", "Pluto"])) and
                     info["aspect_type"] in ["合相", "冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 2.0, "supplemental"),
        ("lilith_8th_12th_saturn_square_opposition", "莉莉丝在8/12宫且与土星冲相/四分相",
         lambda: any(p[0] == "Lilith" and p[2] in ["8宫", "12宫"] for p in asteroid_info) and
                 any(((info["point1"] == "Lilith" and info["point2"] == "Saturn") or
                      (info["point2"] == "Lilith" and info["point1"] == "Saturn")) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 2.0, "supplemental"),
        ("chiron_8th_12th_pluto_conj_square_opposition", "凯龙星在8/12宫且与冥王合相/冲相/四分相",
         lambda: any(p[0] == "Chiron" and p[2] in ["8宫", "12宫"] for p in asteroid_info) and
                 any(((info["point1"] == "Chiron" and info["point2"] == "Pluto") or
                      (info["point2"] == "Chiron" and info["point1"] == "Pluto")) and
                     info["aspect_type"] in ["合相", "冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 2.0, "supplemental"),
        ("chiron_8th_12th_mars_square_opposition", "凯龙星在8/12宫且与火星冲相/四分相",
         lambda: any(p[0] == "Chiron" and p[2] in ["8宫", "12宫"] for p in asteroid_info) and
                 any(((info["point1"] == "Chiron" and info["point2"] == "Mars") or
                      (info["point2"] == "Chiron" and info["point1"] == "Mars")) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 2.0, "supplemental"),
        ("chiron_4th_saturn_square_opposition", "凯龙星在4宫且与土星冲相/四分相",
         lambda: any(p[0] == "Chiron" and p[2] == "4宫" for p in asteroid_info) and
                 any(((info["point1"] == "Chiron" and info["point2"] == "Saturn") or
                      (info["point2"] == "Chiron" and info["point1"] == "Saturn")) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("south_node_scorpio_pluto_mars_conj", "南交点在天蝎且与冥王/火星合相",
         lambda: any(p[0] == "South_node" and extract_sign_name(p[1]) == "天蝎座" for p in asteroid_info) and
                 any(((info["point1"] == "South_node" and info["point2"] in ["Pluto", "Mars"]) or
                      (info["point2"] == "South_node" and info["point1"] in ["Pluto", "Mars"])) and
                     info["aspect_type"] == "合相"
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("south_node_8th_pluto_mars_conj", "南交点在8宫且与冥王/火星合相",
         lambda: any(p[0] == "South_node" and p[2] == "8宫" for p in asteroid_info) and
                 any(((info["point1"] == "South_node" and info["point2"] in ["Pluto", "Mars"]) or
                      (info["point2"] == "South_node" and info["point1"] in ["Pluto", "Mars"])) and
                     info["aspect_type"] == "合相"
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("south_node_12th_neptune_conj", "南交点在12宫且与海王星合相",
         lambda: any(p[0] == "South_node" and p[2] == "12宫" for p in asteroid_info) and
                 any(((info["point1"] == "South_node" and info["point2"] == "Neptune") or
                      (info["point2"] == "South_node" and info["point1"] == "Neptune")) and
                     info["aspect_type"] == "合相"
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("north_node_lilith_conj_saturn_pluto_square_opposition", "北交点与莉莉丝合相且与土星/冥王冲相/四分相",
         lambda: any(((info["point1"] == "North_node" and info["point2"] == "Lilith") or
                      (info["point2"] == "North_node" and info["point1"] == "Lilith")) and
                     info["aspect_type"] == "合相"
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]) and
                 any(((info["point1"] == "North_node" and info["point2"] in ["Saturn", "Pluto"]) or
                      (info["point2"] == "North_node" and info["point1"] in ["Saturn", "Pluto"])) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("fortune_scorpio_mars_square_opposition", "福点在天蝎且与火星冲相/四分相",
         lambda: any(p[0] == "Fortune" and extract_sign_name(p[1]) == "天蝎座" for p in asteroid_info) and
                 any(((info["point1"] == "Fortune" and info["point2"] == "Mars") or
                      (info["point2"] == "Fortune" and info["point1"] == "Mars")) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("fortune_8th_mars_square_opposition", "福点在8宫且与火星冲相/四分相",
         lambda: any(p[0] == "Fortune" and p[2] == "8宫" for p in asteroid_info) and
                 any(((info["point1"] == "Fortune" and info["point2"] == "Mars") or
                      (info["point2"] == "Fortune" and info["point1"] == "Mars")) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("fortune_12th_neptune_square_opposition", "宿命点在12宫且与海王星四分相/冲相",
         lambda: any(p[0] == "Vertex" and p[2] == "12宫" for p in asteroid_info) and
                 any(((info["point1"] == "Fortune" and info["point2"] == "Neptune") or
                      (info["point2"] == "Fortune" and info["point1"] == "Neptune")) and
                     info["aspect_type"] in ["冲相", "四分相"]
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
        ("fortune_8th_pluto_mars_conj", "宿命点在8宫且与冥王/火星合相",
         lambda: any(p[0] == "Vertex" and p[2] == "8宫" for p in asteroid_info) and
                 any(((info["point1"] == "Fortune" and info["point2"] in ["Pluto", "Mars"]) or
                      (info["point2"] == "Fortune" and info["point1"] in ["Pluto", "Mars"])) and
                     info["aspect_type"] == "合相"
                     for a in body_aspects for info in [extract_aspect_info(a["aspect"])]), 1.0, "supplemental"),
    ]
    for name, description, condition, delta, group in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            if group_scores[group] + applied_delta > max_scores[group]:
                applied_delta = max_scores[group] - group_scores[group]
            if group_scores[group] + applied_delta < -max_scores[group]:
                applied_delta = -(max_scores[group] + group_scores[group])
            score = max(0, score + applied_delta)
            group_scores[group] += applied_delta
            print(
                f"规则触发: {description} ({name})，得分变化: {applied_delta:+.2f}，当前总分: {score:.2f}，{group} 组得分: {group_scores[group]:+.2f}")

    label = "阴暗"
    print(f"最终得分: {score:.2f}，性格标签: {label}")
    return score

def calculate_personality(planet_info, asteroid_info, house_table, body_aspects):
    """主函数，计算所有性格得分"""
    relative_traits = {
        "extrovert_introvert": score_extrovert_introvert(planet_info, asteroid_info, house_table, body_aspects),
        "passionate_calm": score_passionate_calm(planet_info, asteroid_info, house_table, body_aspects),
        "empathetic_self": score_empathetic_self(planet_info, asteroid_info, house_table, body_aspects),
        "ambitious_indifferent": score_ambitious_indifferent(planet_info, asteroid_info, house_table, body_aspects),
        "proactive_laidback": score_proactive_laidback(planet_info, asteroid_info, house_table, body_aspects),
        "inclusive_rigid": score_inclusive_rigid(planet_info, asteroid_info, house_table, body_aspects),
        "intuitive_rational": score_intuitive_rational(planet_info, asteroid_info, house_table, body_aspects),
        "steady_restless": score_steady_restless(planet_info, asteroid_info, house_table, body_aspects),
        "adventurous_cautious": score_adventurous_cautious(planet_info, asteroid_info, house_table, body_aspects),
        "idealistic_practical": score_idealistic_practical(planet_info, asteroid_info, house_table, body_aspects),
        "resilient_fragile": score_resilient_fragile(planet_info, asteroid_info, house_table, body_aspects),
        "innovative_conservative": score_innovative_conservative(planet_info, asteroid_info, house_table, body_aspects),
        "disciplined_spontaneous": score_disciplined_spontaneous(planet_info, asteroid_info, house_table, body_aspects),
        "detailed_bigpicture": score_detailed_bigpicture(planet_info, asteroid_info, house_table, body_aspects),
        "independent_dependent": score_independent_dependent(planet_info, asteroid_info, house_table, body_aspects),
        "versatile_focused": score_versatile_focused(planet_info, asteroid_info, house_table, body_aspects),
    }
    extra_traits = {
        "幽默": score_humor(planet_info, asteroid_info, house_table, body_aspects),
        "负责": score_responsibility(planet_info, asteroid_info, house_table, body_aspects),
        "好奇": score_curiosity(planet_info, asteroid_info, house_table, body_aspects),
        "坚持": score_perseverance(planet_info, asteroid_info, house_table, body_aspects),
        "坦率": score_frankness(planet_info, asteroid_info, house_table, body_aspects),
        "果断": score_decisiveness(planet_info, asteroid_info, house_table, body_aspects),
        "适应": score_adaptability(planet_info, asteroid_info, house_table, body_aspects),
        "表达": score_expression(planet_info, asteroid_info, house_table, body_aspects),
        "信赖": score_trust(planet_info, asteroid_info, house_table, body_aspects),
        "创意": score_creativity(planet_info, asteroid_info, house_table, body_aspects),
        "忠义": score_loyalty(planet_info, asteroid_info, house_table, body_aspects),
        "富贵": score_rich(planet_info, asteroid_info, house_table, body_aspects),
        "幸运": score_lucky(planet_info, asteroid_info, house_table, body_aspects),
        "阴暗": score_dark(planet_info, asteroid_info, house_table, body_aspects),
        "加1": score_one(planet_info, asteroid_info, house_table, body_aspects),
    }

    # 调试输出
    print("Personality Results:")
    print("Relative Traits:", {k: f"{v['score']:.2f} ({v['label']})" for k, v in relative_traits.items()})
    print("Extra Traits:", {k: f"{v:.2f}" for k, v in extra_traits.items()})

    return {
        "relative_traits": relative_traits,
        "extra_traits": extra_traits
    }