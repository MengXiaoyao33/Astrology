"""
性格分析模块，基于星盘数据计算16组相对性格和10个额外性格得分
输入：planet_info（行星和轴信息），asteroid_info（小行星和虚点信息），
      house_table（宫位信息），body_aspects（相位信息）
输出：{ relative_traits: { trait: { score, label } }, extra_traits: { trait: score } }
"""

# 星座分类
FIRE_SIGNS = ["白羊座", "狮子座", "射手座"]
AIR_SIGNS = ["双子座", "天秤座", "水瓶座"]
EARTH_SIGNS = ["金牛座", "处女座", "摩羯座"]
WATER_SIGNS = ["巨蟹座", "天蝎座", "双鱼座"]
MUTABLE_SIGNS = ["双子座", "处女座", "射手座", "双鱼座"]


def extract_sign(sign_degree):
    """从星座度数提取星座（例如 '双子座15°15' → '双子座'）"""
    return sign_degree.split("°")[0]


def score_extrovert_introvert(planet_info, asteroid_info, house_table, body_aspects):
    """计算外向 vs 内向得分"""
    score = 5.0
    rules = [
        # 1. 核心星座（最高 4 分）
        ("asc_fire",
         lambda: extract_sign(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in FIRE_SIGNS, 2.5),
        (
        "asc_air", lambda: extract_sign(next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in AIR_SIGNS,
        1.0),
        ("asc_earth_water", lambda: extract_sign(
            next((h["cusp"] for h in house_table if h["house"] == "1宫"), "")) in EARTH_SIGNS + WATER_SIGNS, -1.5),
        ("sun_fire", lambda: any(extract_sign(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Sun"), 1.0),
        ("sun_air", lambda: any(extract_sign(p[1]) in AIR_SIGNS for p in planet_info if p[0] == "Sun"), 0.5),
        ("sun_earth_water",
         lambda: any(extract_sign(p[1]) in EARTH_SIGNS + WATER_SIGNS for p in planet_info if p[0] == "Sun"), -0.5),
        ("moon_fire", lambda: any(extract_sign(p[1]) in FIRE_SIGNS for p in planet_info if p[0] == "Moon"), 1.0),
        ("moon_air", lambda: any(extract_sign(p[1]) in AIR_SIGNS for p in planet_info if p[0] == "Moon"), 0.5),
        ("moon_earth_water",
         lambda: any(extract_sign(p[1]) in EARTH_SIGNS + WATER_SIGNS for p in planet_info if p[0] == "Moon"), -0.5),
        # 2. 行星活跃度（最高 3 分）
        ("personal_house", lambda: sum(0.5 for p in planet_info if
                                       p[0] in ["Sun", "Moon", "Mercury", "Venus", "Mars"] and p[2] in ["1宫", "5宫",
                                                                                                        "11宫"]), None),
        ("jupiter_uranus_conj_trine", lambda: sum(0.5 for a in body_aspects if any(
            b in ["Sun", "Moon", "Mercury", "Venus", "Mars"] and o in ["Jupiter", "Uranus"] and t in ["合相", "三分相"]
            for b, o, t in [a["aspect"].split()])), None),
        ("saturn_pluto_conj_square_opp", lambda: sum(-0.5 for a in body_aspects if any(
            b in ["Sun", "Moon", "Mercury", "Venus", "Mars"] and o in ["Saturn", "Pluto"] and t in ["合相", "四分相",
                                                                                                    "冲相"] for b, o, t
            in [a["aspect"].split()])), None),
        # 3. 火星与金星状态（最高 2 分）
        ("mars_fire_mutable",
         lambda: any(extract_sign(p[1]) in FIRE_SIGNS + MUTABLE_SIGNS for p in planet_info if p[0] == "Mars"), 1.0),
        ("mars_earth_water",
         lambda: any(extract_sign(p[1]) in EARTH_SIGNS + WATER_SIGNS for p in planet_info if p[0] == "Mars"), -0.5),
        ("venus_fire_air",
         lambda: any(extract_sign(p[1]) in FIRE_SIGNS + AIR_SIGNS for p in planet_info if p[0] == "Venus"), 1.0),
        ("venus_earth_water",
         lambda: any(extract_sign(p[1]) in EARTH_SIGNS + WATER_SIGNS for p in planet_info if p[0] == "Venus"), -0.5),
        # 4. 相位能量（最高 2 分）
        ("sun_asc_jupiter_uranus", lambda: sum(1.0 for a in body_aspects if any(
            b in ["Sun", "Asc"] and o in ["Jupiter", "Uranus"] and t in ["合相", "三分相", "六分相"] for b, o, t in
            [a["aspect"].split()])), None),
        ("moon_mercury_saturn_neptune", lambda: sum(-0.5 for a in body_aspects if any(
            b in ["Moon", "Mercury"] and o in ["Saturn", "Neptune"] and t in ["合相", "四分相", "冲相"] for b, o, t in
            [a["aspect"].split()])), None),
    ]

    for name, condition, delta in rules:
        if condition():
            applied_delta = delta if delta is not None else condition()
            score = max(0, min(10, score + applied_delta))
            print(f"Rule {name} applied: {applied_delta:+.2f}, score={score:.2f}")

    label = "外向" if score >= 5 else "内向"
    return {"score": score, "label": label}

# 其他相对性格函数框架（固定 4 分）
def score_passionate_calm(planet_info, asteroid_info, house_table, body_aspects):
    """计算热情 vs 冷静得分"""
    score = 4.0
    rules = []  # 待填充规则
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "热情" if score >= 5 else "冷静"
    return {"score": score, "label": label}

def score_empathetic_self(planet_info, asteroid_info, house_table, body_aspects):
    """计算共情 vs 自我得分"""
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "共情" if score >= 5 else "自我"
    return {"score": score, "label": label}

def score_ambitious_indifferent(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "进取" if score >= 5 else "淡泊"
    return {"score": score, "label": label}

def score_proactive_laidback(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "主动" if score >= 5 else "随和"
    return {"score": score, "label": label}

def score_inclusive_rigid(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "包容" if score >= 5 else "刚性"
    return {"score": score, "label": label}

def score_intuitive_rational(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "直觉" if score >= 5 else "理性"
    return {"score": score, "label": label}

def score_steady_restless(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "沉稳" if score >= 5 else "躁动"
    return {"score": score, "label": label}

def score_adventurous_cautious(planet_info, asteroid_info, house_table, body_aspects):
    score = 2.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "冒险" if score >= 5 else "稳健"
    return {"score": score, "label": label}

def score_idealistic_practical(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "理想" if score >= 5 else "实用"
    return {"score": score, "label": label}

def score_resilient_fragile(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "坚韧" if score >= 5 else "脆弱"
    return {"score": score, "label": label}

def score_innovative_conservative(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "创新" if score >= 5 else "守旧"
    return {"score": score, "label": label}

def score_disciplined_spontaneous(planet_info, asteroid_info, house_table, body_aspects):
    score = 6.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "自律" if score >= 5 else "随性"
    return {"score": score, "label": label}

def score_detailed_bigpicture(planet_info, asteroid_info, house_table, body_aspects):
    score = 3.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "细致" if score >= 5 else "宏观"
    return {"score": score, "label": label}

def score_independent_dependent(planet_info, asteroid_info, house_table, body_aspects):
    score = 8.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "独立" if score >= 5 else "依赖"
    return {"score": score, "label": label}

def score_versatile_focused(planet_info, asteroid_info, house_table, body_aspects):
    score = 5.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    label = "多变" if score >= 5 else "专注"
    return {"score": score, "label": label}

# 额外性格函数框架（固定 4 分）
def score_humor(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_responsibility(planet_info, asteroid_info, house_table, body_aspects):
    score = 8.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_curiosity(planet_info, asteroid_info, house_table, body_aspects):
    score = 8.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_perseverance(planet_info, asteroid_info, house_table, body_aspects):
    score = 7.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_frankness(planet_info, asteroid_info, house_table, body_aspects):
    score = 5.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_decisiveness(planet_info, asteroid_info, house_table, body_aspects):
    score = 8.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_adaptability(planet_info, asteroid_info, house_table, body_aspects):
    score = 6.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_expression(planet_info, asteroid_info, house_table, body_aspects):
    score = 7.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_trust(planet_info, asteroid_info, house_table, body_aspects):
    score = 6.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
    return score

def score_creativity(planet_info, asteroid_info, house_table, body_aspects):
    score = 4.0
    rules = []
    for name, condition, delta in rules:
        if condition():
            score = max(0, min(10, score + delta))
            print(f"Rule {name} applied: {delta:+.2f}, score={score:.2f}")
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
    }

    # 调试输出
    print("Personality Results:")
    print("Relative Traits:", {k: f"{v['score']:.2f} ({v['label']})" for k, v in relative_traits.items()})
    print("Extra Traits:", {k: f"{v:.2f}" for k, v in extra_traits.items()})

    return {
        "relative_traits": relative_traits,
        "extra_traits": extra_traits
    }