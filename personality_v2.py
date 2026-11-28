"""
星盘性格分析模块 2.0（升级版）
特性：
1. ChartContext 预解析层：一次性解析行星、小行星、宫位/宫主星飞星、相位容许度(orb)与入出相(direction)
2. 占星学建模升级：天体分层权重、Orb 衰减、入出相系数、行星尊贵度(庙旺陷落)、逆行修正、四元素/三模式平衡、星群与格局
3. 16 组相对性格统一以 5.0 为基准，主锚点正交化以消除共线性
4. 精确语义重构：冷静(情感淡漠)、坦率(说实话不骗人)、信赖(轻信好骗)、阴暗(心理畸形/极端越界倾向)
5. 新增/激活 7 个高区分度额外标签：幽默、表达、创意、好奇、魅力、灵性、先知（保留“加1”占位）
6. 完整保留规则触发调试日志，杜绝黑箱得分
"""

import re
from itertools import combinations

# 基础星座分类
FIRE_SIGNS = ["白羊座", "狮子座", "射手座"]
AIR_SIGNS = ["双子座", "天秤座", "水瓶座"]
EARTH_SIGNS = ["金牛座", "处女座", "摩羯座"]
WATER_SIGNS = ["巨蟹座", "天蝎座", "双鱼座"]

CARDINAL_SIGNS = ["白羊座", "巨蟹座", "天秤座", "摩羯座"]
FIXED_SIGNS = ["金牛座", "狮子座", "天蝎座", "水瓶座"]
MUTABLE_SIGNS = ["双子座", "处女座", "射手座", "双鱼座"]

SIGN_ELEMENT = {
    **{s: "火" for s in FIRE_SIGNS},
    **{s: "风" for s in AIR_SIGNS},
    **{s: "土" for s in EARTH_SIGNS},
    **{s: "水" for s in WATER_SIGNS},
}

SIGN_MODALITY = {
    **{s: "基本" for s in CARDINAL_SIGNS},
    **{s: "固定" for s in FIXED_SIGNS},
    **{s: "变动" for s in MUTABLE_SIGNS},
}

# 行星尊贵度表（现代与古典结合）
DIGNITIES = {
    "Sun": {"domicile": ["狮子座"], "exaltation": ["白羊座"], "detriment": ["水瓶座"], "fall": ["天秤座"]},
    "Moon": {"domicile": ["巨蟹座"], "exaltation": ["金牛座"], "detriment": ["摩羯座"], "fall": ["天蝎座"]},
    "Mercury": {"domicile": ["双子座", "处女座"], "exaltation": ["处女座"], "detriment": ["射手座", "双鱼座"], "fall": ["双鱼座"]},
    "Venus": {"domicile": ["金牛座", "天秤座"], "exaltation": ["双鱼座"], "detriment": ["白羊座", "天蝎座"], "fall": ["处女座"]},
    "Mars": {"domicile": ["白羊座", "天蝎座"], "exaltation": ["摩羯座"], "detriment": ["天秤座", "金牛座"], "fall": ["巨蟹座"]},
    "Jupiter": {"domicile": ["射手座", "双鱼座"], "exaltation": ["巨蟹座"], "detriment": ["双子座", "处女座"], "fall": ["摩羯座"]},
    "Saturn": {"domicile": ["摩羯座", "水瓶座"], "exaltation": ["天秤座"], "detriment": ["巨蟹座", "狮子座"], "fall": ["白羊座"]},
    "Uranus": {"domicile": ["水瓶座"], "exaltation": ["天蝎座"], "detriment": ["狮子座"], "fall": ["金牛座"]},
    "Neptune": {"domicile": ["双鱼座"], "exaltation": ["巨蟹座"], "detriment": ["处女座"], "fall": ["摩羯座"]},
    "Pluto": {"domicile": ["天蝎座"], "exaltation": ["狮子座"], "detriment": ["金牛座"], "fall": ["水瓶座"]},
}

RULER_CN_TO_EN = {
    "太阳": "Sun", "月亮": "Moon", "水星": "Mercury", "金星": "Venus",
    "火星": "Mars", "木星": "Jupiter", "土星": "Saturn", "天王星": "Uranus", "海王星": "Neptune",
}

POINT_ALIASES = {
    "Asc": "Ascendant",
    "Des": "Descendant",
    "asc": "Ascendant",
    "des": "Descendant",
    "mc": "Mc",
    "ic": "Ic",
}

MAIN_PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]
PERSONAL_PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars"]

# 与 app.py 一致的容许度上限，用于 orb 衰减归一化
POINT_TYPE_MAP = {
    "Sun": "sun_moon", "Moon": "sun_moon",
    "Mercury": "personal", "Venus": "personal", "Mars": "personal",
    "Jupiter": "social", "Saturn": "social",
    "Uranus": "outer", "Neptune": "outer", "Pluto": "outer",
    "Ceres": "asteroid", "Pallas": "asteroid", "Juno": "asteroid", "Vesta": "asteroid", "Chiron": "asteroid",
    "North_node": "virtual", "South_node": "virtual", "Lilith": "virtual", "Fortune": "virtual",
    "Vertex": "virtual", "East_point": "virtual",
    "Ascendant": "axis", "Descendant": "axis", "Mc": "axis", "Ic": "axis",
}
TYPE_PRIORITY = ["sun_moon", "personal", "social", "outer", "asteroid", "virtual", "axis"]
ORB_TABLE = {
    "sun_moon": {"合相": 10.0, "冲相": 8.0, "三分相": 7.0, "四分相": 7.0, "六分相": 5.0},
    "personal": {"合相": 8.0, "冲相": 7.0, "三分相": 6.0, "四分相": 6.0, "六分相": 4.0},
    "social": {"合相": 7.0, "冲相": 6.0, "三分相": 5.0, "四分相": 5.0, "六分相": 3.0},
    "outer": {"合相": 6.0, "冲相": 5.0, "三分相": 4.0, "四分相": 4.0, "六分相": 2.0},
    "asteroid": {"合相": 5.0, "冲相": 4.0, "三分相": 3.0, "四分相": 3.0, "六分相": 2.0},
    "virtual": {"合相": 4.0, "冲相": 3.0, "三分相": 2.0, "四分相": 2.0, "六分相": 1.0},
    "axis": {"合相": 3.0, "冲相": 2.0, "三分相": 1.0, "四分相": 1.0, "六分相": 1.0},
}


def extract_sign_name(sign_string):
    """从 format_degree 输出（如'白羊座♈0º30′'）提取星座名称"""
    if not sign_string or not isinstance(sign_string, str):
        return ""
    match = re.search(r"([\u4e00-\u9fff]+)", sign_string)
    return match.group(1) if match else sign_string.strip()


def normalize_point_name(name):
    """统一别名，修复 Asc/Ascendant 不匹配问题"""
    if not name:
        return ""
    return POINT_ALIASES.get(name, name)


def extract_aspect_info(aspect_string):
    """解析相位字符串，返回规范化后的 {point1, point2, aspect_type}"""
    if not aspect_string or not isinstance(aspect_string, str):
        return {"point1": "", "point2": "", "aspect_type": ""}
    parts = aspect_string.strip().split()
    if len(parts) != 3:
        return {"point1": "", "point2": "", "aspect_type": ""}
    return {
        "point1": normalize_point_name(parts[0]),
        "point2": normalize_point_name(parts[2]),
        "aspect_type": parts[1],
    }


def _get_dignity(body, sign):
    table = DIGNITIES.get(body)
    if not table or not sign:
        return "neutral"
    for status in ("domicile", "exaltation", "detriment", "fall"):
        if sign in table[status]:
            return status
    return "neutral"


def _compute_aspect_weight(p1, p2, aspect_type, orb, direction):
    t1 = POINT_TYPE_MAP.get(p1, "virtual")
    t2 = POINT_TYPE_MAP.get(p2, "virtual")
    selected_type = TYPE_PRIORITY[min(TYPE_PRIORITY.index(t1), TYPE_PRIORITY.index(t2))]
    max_orb = ORB_TABLE.get(selected_type, ORB_TABLE["virtual"]).get(aspect_type, 5.0)
    orb_val = float(orb) if orb is not None else max_orb * 0.4
    orb_factor = max(0.35, 1.0 - (min(orb_val, max_orb) / max_orb) * 0.65)
    if direction == "入相":
        dir_factor = 1.10
    elif direction == "出相":
        dir_factor = 0.95
    else:
        dir_factor = 1.00
    # 紧合轴点（ASC/MC，orb <= 3°）主旋律放大
    angular_boost = 1.35 if ({"Ascendant", "Mc"} & {p1, p2}) and orb_val <= 3.0 else 1.00
    return round(orb_factor * dir_factor * angular_boost, 4)


SIGN_TRAD_RULER = {
    "白羊座": "Mars", "金牛座": "Venus", "双子座": "Mercury", "巨蟹座": "Moon",
    "狮子座": "Sun", "处女座": "Mercury", "天秤座": "Venus", "天蝎座": "Mars",
    "射手座": "Jupiter", "摩羯座": "Saturn", "水瓶座": "Saturn", "双鱼座": "Jupiter",
}


class ChartContext:
    """星盘预解析上下文：供所有维度规则快速、一致地查询占星特征"""

    def __init__(self, planet_info, asteroid_info, house_table, body_aspects, is_day=None):
        self.bodies = {}
        for row in (planet_info or []) + (asteroid_info or []):
            if len(row) < 3:
                continue
            name = normalize_point_name(row[0])
            sign = extract_sign_name(row[1])
            house = row[2]
            retro = len(row) > 3 and bool(row[3])
            dignity = _get_dignity(name, sign)
            self.bodies[name] = {
                "sign": sign,
                "house": house,
                "element": SIGN_ELEMENT.get(sign, ""),
                "modality": SIGN_MODALITY.get(sign, ""),
                "retrograde": retro,
                "dignity": dignity,
            }

        # 解析宫位与宫主星飞星
        self.house_cusps = {}
        self.house_rulers = {}
        self.house_fly_to = {}
        for h in (house_table or []):
            h_name = h.get("house", "")
            self.house_cusps[h_name] = extract_sign_name(h.get("cusp", ""))
            ruler_en = RULER_CN_TO_EN.get(h.get("ruler", ""), "")
            self.house_rulers[h_name] = ruler_en
            fly_parts = str(h.get("fly_to", "")).strip().split()
            if len(fly_parts) == 2:
                self.house_fly_to[h_name] = (fly_parts[0], fly_parts[1])
            elif ruler_en and ruler_en in self.bodies:
                self.house_fly_to[h_name] = (self.bodies[ruler_en]["sign"], self.bodies[ruler_en]["house"])

        # 若 planet_info 中缺少 Ascendant 补充自 1 宫
        if "Ascendant" not in self.bodies and "1宫" in self.house_cusps:
            asc_sign = self.house_cusps["1宫"]
            self.bodies["Ascendant"] = {
                "sign": asc_sign,
                "house": "1宫",
                "element": SIGN_ELEMENT.get(asc_sign, ""),
                "modality": SIGN_MODALITY.get(asc_sign, ""),
                "retrograde": False,
                "dignity": "neutral",
            }

        self.chart_ruler = self.house_rulers.get("1宫", "")

        # 解析相位列表（带 orb 与方向权重）
        self.aspects = []
        for a in (body_aspects or []):
            info = extract_aspect_info(a.get("aspect", ""))
            p1, p2, atype = info["point1"], info["point2"], info["aspect_type"]
            if not p1 or not p2 or not atype:
                continue
            w = _compute_aspect_weight(p1, p2, atype, a.get("orb"), a.get("direction", "无方向"))
            self.aspects.append({
                "p1": p1, "p2": p2, "type": atype,
                "orb": a.get("orb", 0.0), "direction": a.get("direction", "无方向"),
                "weight": w,
            })

        # 计算加权四元素与三模式分布
        tier_weights = {
            "Sun": 2.0, "Moon": 2.0, "Ascendant": 2.0,
            "Mercury": 1.2, "Venus": 1.2, "Mars": 1.2,
            "Jupiter": 0.8, "Saturn": 0.8,
            "Uranus": 0.4, "Neptune": 0.4, "Pluto": 0.4,
        }
        self.element_scores = {"火": 0.0, "土": 0.0, "风": 0.0, "水": 0.0}
        self.modality_scores = {"基本": 0.0, "固定": 0.0, "变动": 0.0}
        total_w = 0.0
        for b, w in tier_weights.items():
            info = self.bodies.get(b)
            if not info:
                continue
            if info["element"]:
                self.element_scores[info["element"]] += w
            if info["modality"]:
                self.modality_scores[info["modality"]] += w
            total_w += w
        self.total_element_weight = total_w or 1.0

        # 星群（Stellium）：同一星座或同一宫位聚集 >= 3 颗主要行星
        sign_counts = {}
        house_counts = {}
        for b in MAIN_PLANETS:
            info = self.bodies.get(b)
            if not info:
                continue
            sign_counts[info["sign"]] = sign_counts.get(info["sign"], 0) + 1
            house_counts[info["house"]] = house_counts.get(info["house"], 0) + 1
        self.stellium_signs = {s for s, c in sign_counts.items() if c >= 3}
        self.stellium_houses = {h for h, c in house_counts.items() if c >= 3}

        # 日夜盘（Sect）：若未传入，根据太阳宫位推断（7-12宫为白天盘）
        if is_day is None:
            sun_h = self.bodies.get("Sun", {}).get("house", "")
            self.is_day = sun_h in {"7宫", "8宫", "9宫", "10宫", "11宫", "12宫"}
        else:
            self.is_day = bool(is_day)

        # 定位星链与最终定位星（Final Dispositor）+ 互容（Mutual Reception）
        trad_planets = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
        self.dispositor_of = {}
        for p in trad_planets:
            s = self.bodies.get(p, {}).get("sign", "")
            if s in SIGN_TRAD_RULER:
                self.dispositor_of[p] = SIGN_TRAD_RULER[s]

        self.final_dispositors = {
            p for p, d in self.dispositor_of.items() if p == d
        }
        self.mutual_receptions = set()
        for p1 in trad_planets:
            d1 = self.dispositor_of.get(p1)
            if d1 and d1 != p1 and self.dispositor_of.get(d1) == p1:
                self.mutual_receptions.add(tuple(sorted((p1, d1))))

    def has_final_dispositor(self, bodies):
        bset = {bodies} if isinstance(bodies, str) else set(bodies)
        return bool(self.final_dispositors & bset)

    def has_mutual_reception(self, b1, b2):
        return tuple(sorted((b1, b2))) in self.mutual_receptions

    def angular_conj_strength(self, bodies, axes=("Ascendant", "Mc")):
        """紧合轴点（ASC/MC）强度，orb <= 3° 时显著放大"""
        bset = {normalize_point_name(x) for x in ([bodies] if isinstance(bodies, str) else bodies)}
        aset = set(axes)
        total = 0.0
        for a in self.aspects:
            if a["type"] != "合相":
                continue
            if (a["p1"] in bset and a["p2"] in aset) or (a["p2"] in bset and a["p1"] in aset):
                orb = float(a.get("orb", 3.0))
                if orb <= 3.0:
                    total += max(0.4, 1.0 - orb / 3.0 * 0.6)
        return total

    def sign(self, body):
        return self.bodies.get(normalize_point_name(body), {}).get("sign", "")

    def house(self, body):
        return self.bodies.get(normalize_point_name(body), {}).get("house", "")

    def element(self, body):
        return self.bodies.get(normalize_point_name(body), {}).get("element", "")

    def modality(self, body):
        return self.bodies.get(normalize_point_name(body), {}).get("modality", "")

    def is_retro(self, body):
        return self.bodies.get(normalize_point_name(body), {}).get("retrograde", False)

    def dignity(self, body):
        return self.bodies.get(normalize_point_name(body), {}).get("dignity", "neutral")

    def is_dignified(self, body):
        return self.dignity(body) in ("domicile", "exaltation")

    def is_debilitated(self, body):
        return self.dignity(body) in ("detriment", "fall")

    def element_ratio(self, *elements):
        return sum(self.element_scores.get(e, 0.0) for e in elements) / self.total_element_weight

    def modality_ratio(self, *modalities):
        return sum(self.modality_scores.get(m, 0.0) for m in modalities) / self.total_element_weight

    def element_diff(self, pos_elements, neg_elements):
        """零中心化元素差值：按各自元素个数平均，确保随机星盘理论期望为 0"""
        pos = self.element_ratio(*pos_elements) / max(1, len(pos_elements))
        neg = self.element_ratio(*neg_elements) / max(1, len(neg_elements))
        return (pos - neg) * 2.0

    def modality_diff(self, pos_modalities, neg_modalities):
        """零中心化模式差值：按各自模式个数平均，确保随机星盘理论期望为 0"""
        pos = self.modality_ratio(*pos_modalities) / max(1, len(pos_modalities))
        neg = self.modality_ratio(*neg_modalities) / max(1, len(neg_modalities))
        return (pos - neg) * 2.0

    def in_signs(self, body, signs):
        return self.sign(body) in signs

    def in_houses(self, body, houses):
        return self.house(body) in houses

    def count_signs(self, bodies, signs):
        return sum(1 for b in bodies if self.sign(b) in signs)

    def count_houses(self, bodies, houses):
        return sum(1 for b in bodies if self.house(b) in houses)

    def aspect_weight(self, group1, group2, aspect_types):
        """返回匹配相位的 orb+方向 加权总强度"""
        g1 = {normalize_point_name(x) for x in ([group1] if isinstance(group1, str) else group1)}
        g2 = {normalize_point_name(x) for x in ([group2] if isinstance(group2, str) else group2)}
        atypes = set([aspect_types] if isinstance(aspect_types, str) else aspect_types)
        total = 0.0
        for a in self.aspects:
            if a["type"] not in atypes:
                continue
            if (a["p1"] in g1 and a["p2"] in g2) or (a["p2"] in g1 and a["p1"] in g2):
                total += a["weight"]
        return total

    def has_aspect(self, group1, group2, aspect_types):
        return self.aspect_weight(group1, group2, aspect_types) > 0.0

    def ruler_in_houses(self, house_name, target_houses):
        fly = self.house_fly_to.get(house_name)
        return bool(fly and fly[1] in target_houses)

    def ruler_in_signs(self, house_name, target_signs):
        fly = self.house_fly_to.get(house_name)
        return bool(fly and fly[0] in target_signs)

    def has_grand_trine(self, required_bodies=None, element=None):
        """检查大三角（修复 Ascendant 匹配）"""
        candidates = MAIN_PLANETS + ["Ascendant", "Mc"]
        valid = []
        for b in candidates:
            if b not in self.bodies:
                continue
            if element and self.element(b) != element:
                continue
            valid.append(b)
        trines = {(a["p1"], a["p2"]) for a in self.aspects if a["type"] == "三分相"} | \
                 {(a["p2"], a["p1"]) for a in self.aspects if a["type"] == "三分相"}
        for b1, b2, b3 in combinations(valid, 3):
            if not any(b in PERSONAL_PLANETS + ["Ascendant", "Mc"] for b in (b1, b2, b3)):
                continue
            if len({self.element(b1), self.element(b2), self.element(b3)}) != 1:
                continue
            if (b1, b2) in trines and (b2, b3) in trines and (b1, b3) in trines:
                if required_bodies and not any(r in (b1, b2, b3) for r in required_bodies):
                    continue
                return True
        return False

    def has_minor_trine(self, required_bodies=None):
        """检查小三角（1个三分相 + 2个六分相）"""
        candidates = [b for b in MAIN_PLANETS + ["Ascendant", "Mc"] if b in self.bodies]
        trines = {(a["p1"], a["p2"]) for a in self.aspects if a["type"] == "三分相"} | \
                 {(a["p2"], a["p1"]) for a in self.aspects if a["type"] == "三分相"}
        sextiles = {(a["p1"], a["p2"]) for a in self.aspects if a["type"] == "六分相"} | \
                   {(a["p2"], a["p1"]) for a in self.aspects if a["type"] == "六分相"}
        for b1, b2, b3 in combinations(candidates, 3):
            if not any(b in PERSONAL_PLANETS + ["Ascendant", "Mc"] for b in (b1, b2, b3)):
                continue
            is_minor = (
                ((b1, b2) in trines and (b2, b3) in sextiles and (b1, b3) in sextiles) or
                ((b2, b3) in trines and (b1, b2) in sextiles and (b1, b3) in sextiles) or
                ((b1, b3) in trines and (b1, b2) in sextiles and (b2, b3) in sextiles)
            )
            if is_minor:
                if required_bodies and not any(r in (b1, b2, b3) for r in required_bodies):
                    continue
                return True
        return False

    def has_t_square(self, apex_bodies=None):
        """检查 T 三角（1个冲相 + 2个四分相）"""
        candidates = [b for b in MAIN_PLANETS + ["Ascendant", "Mc"] if b in self.bodies]
        opps = {(a["p1"], a["p2"]) for a in self.aspects if a["type"] == "冲相"} | \
               {(a["p2"], a["p1"]) for a in self.aspects if a["type"] == "冲相"}
        squares = {(a["p1"], a["p2"]) for a in self.aspects if a["type"] == "四分相"} | \
                  {(a["p2"], a["p1"]) for a in self.aspects if a["type"] == "四分相"}
        for b1, b2, b3 in combinations(candidates, 3):
            if not any(b in PERSONAL_PLANETS + ["Ascendant", "Mc"] for b in (b1, b2, b3)):
                continue
            for apex, leg1, leg2 in ((b1, b2, b3), (b2, b1, b3), (b3, b1, b2)):
                if (leg1, leg2) in opps and (apex, leg1) in squares and (apex, leg2) in squares:
                    if apex_bodies and apex not in apex_bodies:
                        continue
                    return True
        return False


def evaluate_trait(trait_name, ctx, base_score, max_scores, rules, pos_label=None, neg_label=None, is_relative=True, prior_offset=0.0):
    """统一规则评估引擎：单次求值、分组上下限钳制、人群先验透明记录、总分 [0, 10] 钳制与详细日志输出"""
    score = max(0.0, min(10.0, float(base_score) + float(prior_offset)))
    if abs(prior_offset) > 1e-6:
        print(f"[v2][{trait_name}] 初始基准: {base_score:.2f} | 人群先验修正: {prior_offset:+.2f} -> 起始分: {score:.2f}")
    group_scores = {g: 0.0 for g in max_scores}

    for rule_id, desc, fn, weight, group in rules:
        res = fn(ctx)
        if not res:
            continue
        raw_delta = (float(res) * weight) if weight is not None else float(res)
        if abs(raw_delta) < 1e-6:
            continue
        cap = max_scores[group]
        if group_scores[group] + raw_delta > cap:
            applied = cap - group_scores[group]
        elif group_scores[group] + raw_delta < -cap:
            applied = -cap - group_scores[group]
        else:
            applied = raw_delta

        if abs(applied) < 1e-6:
            continue
        score = max(0.0, min(10.0, score + applied))
        group_scores[group] += applied
        print(
            f"[v2][{trait_name}] 规则触发: {desc} ({rule_id}) | "
            f"变化: {applied:+.2f} (原始: {raw_delta:+.2f}) | "
            f"当前总分: {score:.2f} | {group}: {group_scores[group]:+.2f}"
        )

    score = round(max(0.0, min(10.0, score)), 2)
    if is_relative:
        label = pos_label if score > 5.0 else neg_label
        print(f"[v2][{trait_name}] 最终得分: {score:.2f}，性格标签: {label}")
        return {"score": score, "label": label}
    print(f"[v2][{trait_name}] 最终得分: {score:.2f}")
    return score


# ==============================================================================
# 16 组相对性格（基准统一 5.0，主锚点正交化）
# ==============================================================================

def score_extrovert_introvert(ctx):
    """外向 vs 内向：精力投射方向（外部社交场 vs 独处内省）"""
    max_scores = {"core": 2.8, "houses": 2.0, "aspects": 1.6, "balance": 1.5}
    rules = [
        ("asc_fire", "上升在火象", lambda c: c.in_signs("Ascendant", FIRE_SIGNS), 1.4, "core"),
        ("asc_air", "上升在风象", lambda c: c.in_signs("Ascendant", AIR_SIGNS), 0.9, "core"),
        ("asc_water", "上升在水象", lambda c: c.in_signs("Ascendant", WATER_SIGNS), -0.9, "core"),
        ("asc_earth", "上升在土象", lambda c: c.in_signs("Ascendant", EARTH_SIGNS), -1.3, "core"),
        ("sun_fire_air", "太阳在火/风象", lambda c: c.in_signs("Sun", FIRE_SIGNS + AIR_SIGNS), 0.8, "core"),
        ("sun_earth_water", "太阳在土/水象", lambda c: c.in_signs("Sun", EARTH_SIGNS + WATER_SIGNS), -0.8, "core"),
        ("moon_fire_air", "月亮在火/风象", lambda c: c.in_signs("Moon", FIRE_SIGNS + AIR_SIGNS), 0.5, "core"),
        ("moon_earth_water", "月亮在土/水象", lambda c: c.in_signs("Moon", EARTH_SIGNS + WATER_SIGNS), -0.5, "core"),
        ("merc_retro", "水星逆行内省", lambda c: c.is_retro("Mercury"), -0.4, "core"),

        ("personal_social_houses", "个人行星落1/3/5/7/11宫", lambda c: c.count_houses(PERSONAL_PLANETS, ["1宫", "5宫", "11宫", "7宫"]), 0.45, "houses"),
        ("personal_private_houses", "个人行星落4/8/12宫", lambda c: c.count_houses(PERSONAL_PLANETS, ["4宫", "8宫", "12宫"]), -0.5, "houses"),
        ("ruler_extro_house", "命主星飞入1/5/7/11宫", lambda c: c.ruler_in_houses("1宫", ["1宫", "5宫", "7宫", "11宫"]), 0.6, "houses"),
        ("ruler_intro_house", "命主星飞入4/8/12宫", lambda c: c.ruler_in_houses("1宫", ["4宫", "8宫", "12宫"]), -0.6, "houses"),

        ("personal_jup_ura_pos", "个人行星/上升与木星/天王星合/拱/六合", lambda c: c.aspect_weight(PERSONAL_PLANETS + ["Ascendant"], ["Jupiter", "Uranus"], ["合相", "三分相", "六分相"]), 0.45, "aspects"),
        ("personal_sat_plu_nep_hard", "个人行星/上升与土/海/冥合/刑/冲", lambda c: c.aspect_weight(PERSONAL_PLANETS + ["Ascendant"], ["Saturn", "Neptune", "Pluto"], ["合相", "四分相", "冲相"]), -0.45, "aspects"),
        ("asc_angular_extro", "日/木/火紧合上升(ASC<=3°)", lambda c: c.angular_conj_strength(["Sun", "Jupiter", "Mars"], ("Ascendant",)), 0.65, "aspects"),
        ("asc_angular_intro", "土/海/冥紧合上升(ASC<=3°)", lambda c: c.angular_conj_strength(["Saturn", "Neptune", "Pluto"], ("Ascendant",)), -0.65, "aspects"),

        ("elem_polarity", "全盘火风元素占比优势", lambda c: c.element_ratio("火", "风") - c.element_ratio("土", "水"), 2.2, "balance"),
    ]
    return evaluate_trait("外向/内向", ctx, 5.0, max_scores, rules, "外向", "内向")


def score_passionate_calm(ctx):
    """热情 vs 冷静（情感淡漠）：情绪表达温度与感染力（人群先验：多数人有情感温度，淡漠占约25-35%）"""
    max_scores = {"core": 3.0, "houses": 1.8, "aspects": 2.2, "balance": 1.2}
    rules = [
        ("moon_fire", "月亮在火象（情绪炽热）", lambda c: c.in_signs("Moon", FIRE_SIGNS), 1.2, "core"),
        ("moon_scorpio", "月亮在天蝎/巨蟹（情感浓烈丰沛）", lambda c: c.in_signs("Moon", ["天蝎座", "巨蟹座"]), 0.75, "core"),
        ("moon_detached", "月亮在水瓶/摩羯（情感抽离）", lambda c: c.in_signs("Moon", ["水瓶座", "摩羯座"]), -1.3, "core"),
        ("moon_virgo_reserved", "月亮在处女（内敛克制）", lambda c: c.in_signs("Moon", ["处女座"]), -0.5, "core"),
        ("venus_fire", "金星在火象/天蝎（表达炙热）", lambda c: c.in_signs("Venus", FIRE_SIGNS + ["天蝎座"]), 1.0, "core"),
        ("venus_detached", "金星在摩羯/水瓶（情感克制淡漠）", lambda c: c.in_signs("Venus", ["摩羯座", "水瓶座"]), -1.0, "core"),
        ("venus_virgo_reserved", "金星在处女（情感挑剔克制）", lambda c: c.in_signs("Venus", ["处女座"]), -0.45, "core"),
        ("sun_asc_leo_ari_sag", "太阳/上升在火象（外显热烈生命力）", lambda c: c.count_signs(["Sun", "Ascendant"], FIRE_SIGNS), 0.65, "core"),
        ("asc_cap_aqu", "上升在摩羯/水瓶（外显疏离）", lambda c: c.in_signs("Ascendant", ["摩羯座", "水瓶座"]), -0.6, "core"),

        ("moon_venus_sun_1_5_house", "日/月/金/火在1/5宫（生命热力外放）", lambda c: c.count_houses(["Sun", "Moon", "Venus", "Mars"], ["1宫", "5宫"]), 0.55, "houses"),
        ("moon_venus_12_6_house", "月/金在6/12宫（情感压抑或淡化）", lambda c: c.count_houses(["Moon", "Venus"], ["6宫", "12宫"]), -0.65, "houses"),

        ("venus_mars_moon_mars", "金火/月火相位（情感升温）", lambda c: c.aspect_weight(["Venus", "Moon"], ["Mars"], ["合相", "三分相", "四分相", "冲相"]), 0.8, "aspects"),
        ("moon_venus_jup", "月/金与木星调和/合相（情感丰沛热情）", lambda c: c.aspect_weight(["Moon", "Venus"], ["Jupiter"], ["合相", "三分相", "六分相"]), 0.75, "aspects"),
        ("moon_venus_sat_ura", "月/金与土星/天王星冷感相位", lambda c: c.aspect_weight(["Moon", "Venus"], ["Saturn", "Uranus"], ["合相", "四分相", "冲相"]), -0.85, "aspects"),
        ("night_sect_moon", "夜生盘月亮(火/水象)情感温度加成", lambda c: (not c.is_day) and c.in_signs("Moon", FIRE_SIGNS + WATER_SIGNS), 0.35, "core"),
        ("night_sect_saturn_chill", "夜生盘月/金受土星硬克（冷感加重）", lambda c: (not c.is_day) and c.has_aspect(["Moon", "Venus"], ["Saturn"], ["合相", "四分相"]), -0.35, "aspects"),

        ("fire_vs_earth_air", "火象热情 vs 土风冷感", lambda c: c.element_diff(["火"], ["土", "风"]), 1.2, "balance"),
    ]
    return evaluate_trait("热情/冷静", ctx, 5.0, max_scores, rules, "热情", "冷静", prior_offset=0.15)


def score_empathetic_self(ctx):
    """共情 vs 自我：情感边界与他人视角卷入度"""
    max_scores = {"core": 2.6, "houses": 1.8, "aspects": 2.4, "balance": 1.2}
    rules = [
        ("moon_water", "月亮在水象（天然共鸣）", lambda c: c.in_signs("Moon", WATER_SIGNS), 1.4, "core"),
        ("venus_empathy", "金星在双鱼/巨蟹/天秤", lambda c: c.in_signs("Venus", ["双鱼座", "巨蟹座", "天秤座"]), 1.0, "core"),
        ("moon_ego", "月亮在白羊/狮子/摩羯（自我边界强）", lambda c: c.in_signs("Moon", ["白羊座", "狮子座", "摩羯座"]), -1.2, "core"),
        ("sun_asc_ego", "太阳/上升在白羊/狮子/摩羯", lambda c: c.count_signs(["Sun", "Ascendant"], ["白羊座", "狮子座", "摩羯座"]), -0.65, "core"),
        ("merc_water", "水星在水象（感知情绪）", lambda c: c.in_signs("Mercury", WATER_SIGNS), 0.6, "core"),

        ("moon_venus_4_7_12", "月/金在4/7/12宫（关系与消融边界）", lambda c: c.count_houses(["Moon", "Venus"], ["4宫", "7宫", "12宫"]), 0.75, "houses"),
        ("sun_moon_1_10", "日/月/金在1/10宫（自我中心/目标导向）", lambda c: c.count_houses(["Sun", "Moon", "Venus"], ["1宫", "10宫"]), -0.6, "houses"),

        ("moon_ven_nep", "月/金/水与海王星相位（深层共情吸收）", lambda c: c.aspect_weight(["Moon", "Venus", "Mercury"], ["Neptune"], ["合相", "三分相", "六分相", "四分相", "冲相"]), 0.9, "aspects"),
        ("nep_1st_empathy", "海王星落1宫（极强情感渗透与共情力）", lambda c: c.in_houses("Neptune", ["1宫"]), 0.7, "houses"),
        ("moon_ven_jup", "月/金与木星三分/合相（慈悲宽厚）", lambda c: c.aspect_weight(["Moon", "Venus"], ["Jupiter"], ["合相", "三分相"]), 0.6, "aspects"),
        ("moon_ven_sat_plu", "月/金与土/冥合/刑（高防御/自我保护）", lambda c: c.aspect_weight(["Moon", "Venus"], ["Saturn", "Pluto"], ["合相", "四分相"]), -0.85, "aspects"),
        ("sun_mars_conj", "日火合/刑（自我意志凸显）", lambda c: c.aspect_weight(["Sun"], ["Mars"], ["合相", "四分相"]), -0.5, "aspects"),

        ("water_ratio", "水象元素共情底色", lambda c: c.element_ratio("水") - 0.25, 2.0, "balance"),
    ]
    return evaluate_trait("共情/自我", ctx, 5.0, max_scores, rules, "共情", "自我")


def score_ambitious_indifferent(ctx):
    """进取 vs 淡泊：世俗成就动机与目标执念（纳入火星/上升竞技驱动，不再将水瓶误判为淡泊）"""
    max_scores = {"core": 2.6, "houses": 2.4, "aspects": 2.4, "dignity": 1.2}
    rules = [
        ("sun_moon_amb", "日/月/火/升在摩羯/狮子/白羊/天蝎", lambda c: c.count_signs(["Sun", "Moon", "Mars", "Ascendant"], ["摩羯座", "狮子座", "白羊座", "天蝎座"]), 0.6, "core"),
        ("sun_moon_indiff", "日/月/火在双鱼/金牛/天秤/巨蟹", lambda c: c.count_signs(["Sun", "Moon", "Mars"], ["双鱼座", "金牛座", "天秤座", "巨蟹座"]), -0.65, "core"),
        ("mc_amb", "中天(MC)在摩羯/白羊/狮子/天蝎", lambda c: c.in_signs("Mc", ["摩羯座", "白羊座", "狮子座", "天蝎座"]), 0.65, "core"),
        ("mc_indiff", "中天(MC)在双鱼/天秤/巨蟹/金牛", lambda c: c.in_signs("Mc", ["双鱼座", "天秤座", "巨蟹座", "金牛座"]), -0.65, "core"),

        ("sun_mars_sat_10_1_6", "日/火/土落10/1/6/11宫", lambda c: c.count_houses(["Sun", "Mars", "Saturn"], ["10宫", "1宫", "6宫", "11宫"]), 0.55, "houses"),
        ("sun_mars_12_4", "日/火/月/金落4/12/9宫（内敛淡泊）", lambda c: c.count_houses(["Sun", "Mars", "Moon", "Venus"], ["4宫", "12宫", "9宫"]), -0.65, "houses"),
        ("mc_ruler_strong", "10宫主飞入1/10/11宫", lambda c: c.ruler_in_houses("10宫", ["1宫", "10宫", "11宫"]), 0.8, "houses"),
        ("mc_ruler_retreat", "10宫主飞入4/9/12宫", lambda c: c.ruler_in_houses("10宫", ["4宫", "9宫", "12宫"]), -0.7, "houses"),

        ("sun_mars_sat_plu_pos", "日/火与土/冥/木/月合/拱/六合", lambda c: c.aspect_weight(["Sun", "Mars"], ["Saturn", "Pluto", "Jupiter"], ["合相", "三分相", "六分相"]), 0.6, "aspects"),
        ("sun_mars_mc", "日/火/冥合冲中天(MC)", lambda c: c.aspect_weight(["Sun", "Mars", "Pluto"], ["Mc"], ["合相", "冲相"]), 0.7, "aspects"),
        ("mc_angular_amb", "日/火/土/冥紧合中天(MC<=3°)", lambda c: c.angular_conj_strength(["Sun", "Mars", "Saturn", "Pluto"], ("Mc",)), 0.75, "aspects"),
        ("sun_moon_nep", "日/月/火与海王星合/刑/冲（消解功利心）", lambda c: c.aspect_weight(["Sun", "Moon", "Mars"], ["Neptune"], ["合相", "四分相", "冲相"]), -0.85, "aspects"),

        ("sun_sat_dignity", "太阳/火星/土星入庙/旺（减落陷）", lambda c: sum(1 for b in ("Sun", "Mars", "Saturn") if c.is_dignified(b)) - 0.8 * sum(1 for b in ("Sun", "Mars", "Saturn") if c.is_debilitated(b)), 0.45, "dignity"),
        ("final_disp_amb", "日/火/土成为全盘最终定位星", lambda c: c.has_final_dispositor(["Sun", "Mars", "Saturn"]), 0.45, "dignity"),
    ]
    return evaluate_trait("进取/淡泊", ctx, 5.0, max_scores, rules, "进取", "淡泊", prior_offset=-0.2)


def score_proactive_laidback(ctx):
    """主动 vs 随和：人际与行动中的发起权与主导性"""
    max_scores = {"core": 2.4, "houses": 1.6, "aspects": 2.2, "modality": 1.8}
    rules = [
        ("mars_cardinal_fire", "火星在基本/火象星座（行动力强）", lambda c: c.in_signs("Mars", ["白羊座", "摩羯座", "狮子座", "天蝎座"]), 1.1, "core"),
        ("mars_passive", "火星在双鱼/天秤/金牛/巨蟹（行动柔和）", lambda c: c.in_signs("Mars", ["双鱼座", "天秤座", "金牛座", "巨蟹座"]), -1.0, "core"),
        ("asc_cardinal", "上升在白羊/摩羯/狮子", lambda c: c.in_signs("Ascendant", ["白羊座", "摩羯座", "狮子座"]), 0.8, "core"),
        ("asc_laidback", "上升在天秤/双鱼/金牛", lambda c: c.in_signs("Ascendant", ["天秤座", "双鱼座", "金牛座"]), -0.8, "core"),

        ("mars_1_10_house", "日/火落1/10宫（抢占主导）", lambda c: c.count_houses(["Sun", "Mars"], ["1宫", "10宫"]), 0.65, "houses"),
        ("mars_7_12_house", "火星落7/12宫（配合或隐忍）", lambda c: c.in_houses("Mars", ["7宫", "12宫"]), -0.65, "houses"),
        ("venus_1_7_house", "金星落1/7宫（随和亲善）", lambda c: c.in_houses("Venus", ["1宫", "7宫"]), -0.45, "houses"),

        ("mars_sun_plu_jup", "火与日/冥/木/上升相位（强发起力）", lambda c: c.aspect_weight(["Mars"], ["Sun", "Pluto", "Jupiter", "Ascendant"], ["合相", "三分相", "四分相", "冲相"]), 0.7, "aspects"),
        ("sun_plu_sat_dom", "太阳与冥王/火星紧相位（掌控主导感）", lambda c: c.aspect_weight(["Sun"], ["Pluto", "Mars"], ["合相", "四分相", "冲相"]), 0.6, "aspects"),
        ("venus_nep_jup_moon", "金星与海/木/月调和（顺应随和）", lambda c: c.aspect_weight(["Venus"], ["Neptune", "Jupiter", "Moon"], ["合相", "三分相", "六分相"]), -0.65, "aspects"),
        ("mars_retro", "火星逆行（行动力内收）", lambda c: c.is_retro("Mars"), -0.5, "aspects"),

        ("cardinal_vs_mutable", "基本宫主导力 vs 变动宫随和度", lambda c: c.modality_diff(["基本"], ["变动"]), 1.3, "modality"),
    ]
    return evaluate_trait("主动/随和", ctx, 5.0, max_scores, rules, "主动", "随和", prior_offset=-0.15)


def score_inclusive_rigid(ctx):
    """包容 vs 刚性：对异见、失序与差异的弹性接纳度"""
    max_scores = {"core": 2.4, "houses": 1.6, "aspects": 2.4, "pattern": 1.6}
    rules = [
        ("moon_ven_incl", "日/月/金/升在双鱼/射手/天秤/水瓶", lambda c: c.count_signs(["Sun", "Moon", "Venus", "Ascendant"], ["双鱼座", "射手座", "天秤座", "水瓶座"]), 0.65, "core"),
        ("moon_merc_rigid", "月/水在摩羯/处女/天蝎/金牛", lambda c: c.count_signs(["Moon", "Mercury"], ["摩羯座", "处女座", "天蝎座", "金牛座"]), -0.75, "core"),

        ("jup_nep_9_11_12", "木/海落9/11/12宫", lambda c: c.count_houses(["Jupiter", "Neptune"], ["9宫", "11宫", "12宫"]), 0.65, "houses"),
        ("sat_plu_1_3_6", "土/冥落1/3/6宫（原则苛刻）", lambda c: c.count_houses(["Saturn", "Pluto"], ["1宫", "3宫", "6宫"]), -0.7, "houses"),

        ("personal_jup_nep_soft", "个人行星与木/海合/拱/六合", lambda c: c.aspect_weight(PERSONAL_PLANETS, ["Jupiter", "Neptune"], ["合相", "三分相", "六分相"]), 0.75, "aspects"),
        ("personal_sat_plu_hard", "个人行星与土/冥合/刑/冲（固执底线）", lambda c: c.aspect_weight(["Sun", "Moon", "Mercury", "Mars"], ["Saturn", "Pluto"], ["合相", "四分相", "冲相"]), -0.8, "aspects"),

        ("mutable_vs_fixed", "变动宫弹性 vs 固定宫执拗", lambda c: c.modality_ratio("变动") - c.modality_ratio("固定"), 2.2, "pattern"),
        ("t_square_rigid", "T三角硬格局（内在刚性张力）", lambda c: c.has_t_square(), -0.7, "pattern"),
    ]
    return evaluate_trait("包容/刚性", ctx, 5.0, max_scores, rules, "包容", "刚性")


def score_intuitive_rational(ctx):
    """直觉 vs 理性：信息获取与判断依据（灵感感知 vs 逻辑实证）"""
    max_scores = {"core": 2.6, "houses": 1.8, "aspects": 2.4, "balance": 1.2}
    rules = [
        ("merc_water", "水星在水象（双鱼/巨蟹/天蝎直觉思维）", lambda c: c.in_signs("Mercury", WATER_SIGNS), 1.3, "core"),
        ("merc_rational", "水星在处女/水瓶/摩羯/双子（逻辑与抽离分析）", lambda c: c.in_signs("Mercury", ["处女座", "水瓶座", "摩羯座", "双子座"]), -1.2, "core"),
        ("moon_water_pis", "月亮在双鱼/天蝎/巨蟹", lambda c: c.in_signs("Moon", WATER_SIGNS), 0.75, "core"),
        ("sun_asc_earth", "日/升在土象（实证理性）", lambda c: c.count_signs(["Sun", "Ascendant"], EARTH_SIGNS), -0.6, "core"),
        ("merc_retro_intuit", "水星逆行（非线性内省跳跃）", lambda c: c.is_retro("Mercury"), 0.45, "core"),

        ("merc_moon_8_12", "水/月/海落8/12宫（潜意识感应）", lambda c: c.count_houses(["Mercury", "Moon", "Neptune"], ["8宫", "12宫"]), 0.65, "houses"),
        ("merc_sat_3_6", "水/土落3/6宫（条理实证）", lambda c: c.count_houses(["Mercury", "Saturn"], ["3宫", "6宫"]), -0.65, "houses"),

        ("merc_moon_nep", "水/月/日与海王星相位（灵感直觉）", lambda c: c.aspect_weight(["Mercury", "Moon", "Sun"], ["Neptune"], ["合相", "三分相", "四分相", "冲相"]), 0.9, "aspects"),
        ("merc_sat", "水星与土星合/拱/六合/刑（严谨逻辑校验）", lambda c: c.aspect_weight(["Mercury"], ["Saturn"], ["合相", "三分相", "六分相", "四分相"]), -1.0, "aspects"),
        ("merc_ura_logic", "水星与天王星调和（跳跃洞察/系统抽象）", lambda c: c.aspect_weight(["Mercury"], ["Uranus"], ["三分相", "六分相"]), -0.35, "aspects"),
        ("angular_nep_moon_intuit", "海王/月亮紧合轴点(ASC/MC<=3°)", lambda c: c.angular_conj_strength(["Neptune", "Moon"]), 0.6, "aspects"),
        ("final_disp_merc_rational", "水星为全盘最终定位星（强逻辑主导）", lambda c: c.has_final_dispositor(["Mercury"]), -0.55, "core"),

        ("water_vs_earth_air", "水象灵感 vs 土风理性", lambda c: c.element_ratio("水") - (c.element_ratio("土") + 0.5 * c.element_ratio("风")), 1.8, "balance"),
    ]
    return evaluate_trait("直觉/理性", ctx, 5.0, max_scores, rules, "直觉", "理性")


def score_steady_restless(ctx):
    """沉稳 vs 躁动：情绪底座稳定性与神经张力"""
    max_scores = {"core": 2.6, "houses": 1.4, "aspects": 2.4, "modality": 1.6}
    rules = [
        ("moon_earth", "月亮在土象/巨蟹（内核稳定）", lambda c: c.in_signs("Moon", EARTH_SIGNS + ["巨蟹座"]), 1.25, "core"),
        ("moon_restless", "月亮在白羊/双子/射手（情绪易起波澜）", lambda c: c.in_signs("Moon", ["白羊座", "双子座", "射手座"]), -1.1, "core"),
        ("sun_asc_taurus_cap", "日/升在金牛/摩羯/天蝎", lambda c: c.count_signs(["Sun", "Ascendant"], ["金牛座", "摩羯座", "天蝎座"]), 0.65, "core"),
        ("mars_aries_gem", "火星在白羊/双子（急躁）", lambda c: c.in_signs("Mars", ["白羊座", "双子座"]), -0.65, "core"),

        ("sat_1_4_house", "土星在1/4/10宫（压舱石）", lambda c: c.in_houses("Saturn", ["1宫", "4宫", "10宫"]), 0.7, "houses"),
        ("ura_mars_1_3_house", "天王/火星在1/3宫（坐不住）", lambda c: c.count_houses(["Uranus", "Mars"], ["1宫", "3宫"]), -0.55, "houses"),

        ("moon_sat_soft", "月亮与土星合/拱/六合（情绪定力）", lambda c: c.aspect_weight(["Moon"], ["Saturn"], ["合相", "三分相", "六分相"]), 1.0, "aspects"),
        ("moon_mars_ura_hard", "月亮与火/天合/刑/冲（神经躁动）", lambda c: c.aspect_weight(["Moon"], ["Mars", "Uranus"], ["合相", "四分相", "冲相"]), -0.95, "aspects"),
        ("mars_ura_hard", "火星与天王星合/刑/冲（冲动易燃）", lambda c: c.aspect_weight(["Mars"], ["Uranus"], ["合相", "四分相", "冲相"]), -0.8, "aspects"),

        ("fixed_earth_vs_fire_mut", "固定+土象定力", lambda c: (c.modality_ratio("固定") + c.element_ratio("土")) - (c.element_ratio("火") + c.modality_ratio("变动")), 1.2, "modality"),
    ]
    return evaluate_trait("沉稳/躁动", ctx, 5.0, max_scores, rules, "沉稳", "躁动")


def score_adventurous_cautious(ctx):
    """冒险 vs 稳健：风险偏好与未知容忍度（人群先验：损失厌恶使稳健占多数，冒险约30-40%）"""
    max_scores = {"core": 2.4, "houses": 1.8, "aspects": 2.4, "balance": 1.4}
    rules = [
        ("sun_mars_jup_ari_sag", "日/火/木在射手/白羊/水瓶", lambda c: c.count_signs(["Sun", "Mars", "Jupiter"], ["射手座", "白羊座", "水瓶座"]), 0.8, "core"),
        ("sun_mars_sat_earth", "日/火/土在金牛/摩羯/处女/巨蟹", lambda c: c.count_signs(["Sun", "Mars", "Saturn"], ["金牛座", "摩羯座", "处女座", "巨蟹座"]), -0.8, "core"),

        ("jup_ura_mars_9_5_1", "木/天/火落9/5/1宫（拓荒试错）", lambda c: c.count_houses(["Jupiter", "Uranus", "Mars"], ["9宫", "5宫", "1宫"]), 0.55, "houses"),
        ("sat_earth_2_6_4", "土星或日/月/金落2/6/4宫（风控守成）", lambda c: c.count_houses(["Saturn", "Sun", "Moon", "Venus"], ["2宫", "6宫", "4宫"]), -0.55, "houses"),

        ("mars_sun_jup_ura", "火/日与木/天合/拱/刑/冲（高风险偏好）", lambda c: c.aspect_weight(["Mars", "Sun"], ["Jupiter", "Uranus"], ["合相", "三分相", "四分相", "冲相"]), 0.65, "aspects"),
        ("mars_sun_sat", "火/日/木/月与土星合/拱/六合/刑（风控刹车）", lambda c: c.aspect_weight(["Mars", "Sun", "Jupiter", "Moon"], ["Saturn"], ["合相", "三分相", "六分相", "四分相"]), -0.8, "aspects"),

        ("fire_vs_earth", "火象胆识 vs 土象风控", lambda c: c.element_diff(["火"], ["土"]), 1.3, "balance"),
    ]
    return evaluate_trait("冒险/稳健", ctx, 5.0, max_scores, rules, "冒险", "稳健", prior_offset=-0.45)


def score_idealistic_practical(ctx):
    """理想 vs 实用：价值准绳（人群先验：现实落地考量略多于纯理想，理想约40-45%）"""
    max_scores = {"core": 2.6, "houses": 1.8, "aspects": 2.2, "balance": 1.4}
    rules = [
        ("sun_moon_ven_ideal", "日/月/金/水在双鱼/射手/水瓶", lambda c: c.count_signs(["Sun", "Moon", "Venus", "Mercury"], ["双鱼座", "射手座", "水瓶座"]), 0.8, "core"),
        ("sun_moon_ven_pract", "日/月/金/水在金牛/处女/摩羯", lambda c: c.count_signs(["Sun", "Moon", "Venus", "Mercury"], ["金牛座", "处女座", "摩羯座"]), -0.85, "core"),

        ("personal_9_11_12", "个人行星落9/11/12宫（精神与愿景）", lambda c: c.count_houses(PERSONAL_PLANETS, ["9宫", "11宫", "12宫"]), 0.6, "houses"),
        ("personal_2_6_10", "个人行星落2/6/10宫（现实效用）", lambda c: c.count_houses(PERSONAL_PLANETS, ["2宫", "6宫", "10宫"]), -0.65, "houses"),

        ("personal_nep_jup", "日/月/水/金与海/木合/拱/六合", lambda c: c.aspect_weight(["Sun", "Moon", "Mercury", "Venus"], ["Neptune", "Jupiter"], ["合相", "三分相", "六分相"]), 0.65, "aspects"),
        ("personal_sat", "日/月/水/金与土星合/拱/六合/刑", lambda c: c.aspect_weight(["Sun", "Moon", "Mercury", "Venus"], ["Saturn"], ["合相", "三分相", "六分相", "四分相"]), -0.75, "aspects"),

        ("water_vs_earth", "水象理想 vs 土象实用", lambda c: c.element_diff(["水"], ["土"]), 1.4, "balance"),
    ]
    return evaluate_trait("理想/实用", ctx, 5.0, max_scores, rules, "理想", "实用", prior_offset=-0.35)


def score_resilient_fragile(ctx):
    """坚韧 vs 脆弱：逆境抗压与创伤恢复力"""
    max_scores = {"core": 2.2, "houses": 1.8, "aspects": 2.8, "dignity": 1.2}
    rules = [
        ("sun_moon_res", "日/月在摩羯/天蝎/金牛/狮子", lambda c: c.count_signs(["Sun", "Moon"], ["摩羯座", "天蝎座", "金牛座", "狮子座"]), 0.8, "core"),
        ("moon_frag", "月亮在双鱼/巨蟹（敏感易伤）", lambda c: c.in_signs("Moon", ["双鱼座", "巨蟹座"]), -0.9, "core"),
        ("sat_strong_sign", "土星在摩羯/水瓶/天秤/天蝎", lambda c: c.in_signs("Saturn", ["摩羯座", "水瓶座", "天秤座", "天蝎座"]), 0.65, "core"),

        ("sat_plu_1_8_10", "土/冥落1/8/10/6宫（抗压结构）", lambda c: c.count_houses(["Saturn", "Pluto"], ["1宫", "8宫", "10宫", "6宫"]), 0.7, "houses"),
        ("chiron_1_4", "凯龙星落1/4宫（核心痛点脆弱）", lambda c: c.in_houses("Chiron", ["1宫", "4宫"]), -0.75, "houses"),

        ("sun_moon_sat_plu", "日/月与土/冥合/拱/六合（稳固抗压）", lambda c: c.aspect_weight(["Sun", "Moon"], ["Saturn", "Pluto"], ["合相", "三分相", "六分相"]), 0.75, "aspects"),
        ("sun_moon_sat_plu_hard", "日/月与土/冥刑/冲（高压消耗与考验）", lambda c: c.aspect_weight(["Sun", "Moon"], ["Saturn", "Pluto"], ["四分相", "冲相"]), -0.35, "aspects"),
        ("mars_sat_plu", "火星与土/冥合/拱（持久耐力）", lambda c: c.aspect_weight(["Mars"], ["Saturn", "Pluto"], ["合相", "三分相"]), 0.55, "aspects"),
        ("moon_ven_nep_hard", "月/金/日与海王硬相位（敏感易碎）", lambda c: c.aspect_weight(["Moon", "Venus", "Sun"], ["Neptune"], ["合相", "四分相", "冲相"]), -0.75, "aspects"),
        ("moon_chiron_hard", "月亮/太阳/金星与凯龙合/刑/冲", lambda c: c.aspect_weight(["Moon", "Sun", "Venus"], ["Chiron"], ["合相", "四分相", "冲相"]), -0.65, "aspects"),
        ("water_fragile", "月亮/金星在双鱼/巨蟹/天秤（柔和感性）", lambda c: c.count_signs(["Moon", "Venus"], ["双鱼座", "巨蟹座", "天秤座"]), -0.45, "core"),

        ("fixed_ratio", "固定星座承压底力", lambda c: c.modality_ratio("固定") - 0.35, 1.8, "dignity"),
    ]
    return evaluate_trait("坚韧/脆弱", ctx, 5.0, max_scores, rules, "坚韧", "脆弱")


def score_innovative_conservative(ctx):
    """创新 vs 守旧：对规则、变革与传统的态度（聚焦天王/水瓶/11宫 vs 金牛/摩羯/土星，不把巨蟹/处女误判为守旧）"""
    max_scores = {"core": 2.4, "houses": 2.0, "aspects": 2.8, "balance": 1.2}
    rules = [
        ("personal_aqu_sag", "日/月/水/火/升在水瓶/射手/白羊/双子", lambda c: c.count_signs(["Sun", "Moon", "Mercury", "Mars", "Ascendant"], ["水瓶座", "射手座", "白羊座", "双子座"]), 0.6, "core"),
        ("personal_cons", "日/月/水/升在金牛/摩羯（偏好既有经验与传统）", lambda c: c.count_signs(["Sun", "Moon", "Mercury", "Ascendant"], ["金牛座", "摩羯座"]), -0.75, "core"),
        ("final_disp_sat_trad", "土星为全盘最终定位星（传统秩序底色）", lambda c: c.has_final_dispositor(["Saturn"]), -0.45, "core"),

        ("ura_1_3_10_11", "天王星在1/3/10/11宫或11宫星多（非传统与前卫视野）", lambda c: c.count_houses(["Sun", "Mercury", "Venus", "Mars", "Jupiter"], ["11宫"]) + (1.5 if c.in_houses("Uranus", ["1宫", "10宫", "11宫"]) else (1.0 if c.in_houses("Uranus", ["3宫"]) else 0)), 0.75, "houses"),
        ("sat_4_trad", "土星或日/月落4宫（家庭传统依恋）", lambda c: c.count_houses(["Sun", "Moon", "Saturn"], ["4宫"]), -0.55, "houses"),

        ("personal_ura", "日/月/水/金/火/上升与天王星合/拱/刑/冲（变革基因）", lambda c: c.aspect_weight(PERSONAL_PLANETS + ["Ascendant"], ["Uranus"], ["合相", "三分相", "四分相", "冲相"]), 0.85, "aspects"),
        ("angular_ura_innov", "天王星紧合上升/中天(<=3°)", lambda c: c.angular_conj_strength(["Uranus"]), 0.9, "aspects"),
        ("personal_sat_trad", "日/月/水与土星合/拱（尊崇既定秩序）", lambda c: c.aspect_weight(["Sun", "Moon", "Mercury"], ["Saturn"], ["合相", "三分相"]), -0.7, "aspects"),

        ("air_vs_earth", "风象思辨革新 vs 土象守成", lambda c: c.element_diff(["风"], ["土"]), 1.1, "balance"),
    ]
    return evaluate_trait("创新/守旧", ctx, 5.0, max_scores, rules, "创新", "守旧", prior_offset=-0.95)


def score_disciplined_spontaneous(ctx):
    """自律 vs 随性：自我约束与执行规律"""
    max_scores = {"core": 2.4, "houses": 2.0, "aspects": 2.2, "dignity": 1.4}
    rules = [
        ("sun_moon_merc_disc", "日/月/水/火在摩羯/处女/金牛", lambda c: c.count_signs(["Sun", "Moon", "Mercury", "Mars"], ["摩羯座", "处女座", "金牛座"]), 0.75, "core"),
        ("sun_moon_merc_spon", "日/月/水/火在射手/双鱼/双子", lambda c: c.count_signs(["Sun", "Moon", "Mercury", "Mars"], ["射手座", "双鱼座", "双子座"]), -0.75, "core"),

        ("sat_6_10_1", "土星或日/水/火落6/10宫", lambda c: c.count_houses(["Saturn", "Mercury", "Mars"], ["6宫", "10宫"]), 0.75, "houses"),
        ("jup_nep_5_12", "个人行星落5/12宫（即兴散漫）", lambda c: c.count_houses(["Sun", "Moon", "Mars", "Venus"], ["5宫", "12宫"]), -0.65, "houses"),

        ("personal_sat_disc", "日/月/水/火与土星合/拱/六合（高度自律）", lambda c: c.aspect_weight(["Sun", "Moon", "Mercury", "Mars"], ["Saturn"], ["合相", "三分相", "六分相"]), 0.85, "aspects"),
        ("personal_jup_nep_spon", "日/火/月与木/海/天硬相位（随性不羁）", lambda c: c.aspect_weight(["Sun", "Mars", "Moon"], ["Jupiter", "Neptune", "Uranus"], ["合相", "四分相", "冲相"]), -0.65, "aspects"),

        ("sat_dignity", "土星入庙/旺（摩羯/水瓶/天秤）", lambda c: c.is_dignified("Saturn"), 0.8, "dignity"),
        ("sat_debility", "土星落陷（巨蟹/狮子/白羊）", lambda c: c.is_debilitated("Saturn"), -0.6, "dignity"),
        ("final_disp_sat_merc", "土星或水星为最终定位星", lambda c: c.has_final_dispositor(["Saturn", "Mercury"]), 0.45, "dignity"),
        ("day_sect_saturn", "日生盘土星得时（1/6/10宫自律强化）", lambda c: c.is_day and c.in_houses("Saturn", ["1宫", "6宫", "10宫"]), 0.35, "dignity"),
    ]
    return evaluate_trait("自律/随性", ctx, 5.0, max_scores, rules, "自律", "随性")


def score_detailed_bigpicture(ctx):
    """细致 vs 宏观：认知颗粒度（微末细节 vs 战略全局）"""
    max_scores = {"core": 2.6, "houses": 1.8, "aspects": 2.4, "dignity": 1.2}
    rules = [
        ("merc_detail", "水星在处女/摩羯/天蝎/金牛（细节深度）", lambda c: c.in_signs("Mercury", ["处女座", "摩羯座", "天蝎座", "金牛座"]), 1.3, "core"),
        ("merc_big", "水星在射手/水瓶/狮子/白羊（宏观视野）", lambda c: c.in_signs("Mercury", ["射手座", "水瓶座", "狮子座", "白羊座"]), -1.0, "core"),
        ("moon_asc_virgo", "月亮或上升在处女/摩羯", lambda c: c.count_signs(["Moon", "Ascendant"], ["处女座", "摩羯座"]), 0.75, "core"),
        ("sun_asc_sag_aqu", "太阳或上升在射手/水瓶", lambda c: c.count_signs(["Sun", "Ascendant"], ["射手座", "水瓶座"]), -0.55, "core"),
        ("merc_retro_detail", "水星逆行（反复推敲细节）", lambda c: c.is_retro("Mercury"), 0.55, "core"),

        ("merc_3_6", "水星落3/6宫（日常细节流程）", lambda c: c.in_houses("Mercury", ["3宫", "6宫"]), 0.9, "houses"),
        ("merc_sun_9_11", "水/日/木落9/11宫（宏观战略）", lambda c: c.count_houses(["Mercury", "Sun", "Jupiter"], ["9宫", "11宫"]), -0.55, "houses"),

        ("merc_sat_plu", "水星与土星/冥王星相位（精密严苛）", lambda c: c.aspect_weight(["Mercury"], ["Saturn", "Pluto"], ["合相", "三分相", "六分相", "四分相"]), 0.9, "aspects"),
        ("merc_sun_jup_ura", "水/日与木星/天王星相位（跳脱宏观）", lambda c: c.aspect_weight(["Mercury", "Sun"], ["Jupiter", "Uranus"], ["合相", "三分相", "六分相", "冲相"]), -0.65, "aspects"),

        ("merc_virgo_dignity", "水星入庙入旺于处女座", lambda c: c.in_signs("Mercury", ["处女座"]), 0.6, "dignity"),
    ]
    return evaluate_trait("细致/宏观", ctx, 5.0, max_scores, rules, "细致", "宏观")


def score_independent_dependent(ctx):
    """独立 vs 依赖：心理与决策自主性（由月/金/7宫/海王定义依附，不再因日/升巨蟹金牛误判为依赖）"""
    max_scores = {"core": 2.4, "houses": 2.0, "aspects": 2.4, "balance": 1.2}
    rules = [
        ("sun_moon_mars_ind", "日/月/水/火/升在水瓶/白羊/摩羯/射手/天蝎", lambda c: c.count_signs(["Sun", "Moon", "Mercury", "Mars", "Ascendant"], ["水瓶座", "白羊座", "摩羯座", "射手座", "天蝎座"]), 0.65, "core"),
        ("moon_ven_dep", "月亮或金星在巨蟹/双鱼/天秤（情感依附倾向）", lambda c: c.count_signs(["Moon", "Venus"], ["巨蟹座", "双鱼座", "天秤座"]), -0.75, "core"),
        ("venus_aries_aqu", "金星在水瓶/白羊/摩羯（关系独立边界强）", lambda c: c.in_signs("Venus", ["水瓶座", "白羊座", "摩羯座"]), 0.55, "core"),

        ("sun_mars_ura_1_10_11", "日/火/天落1/10/11宫（自主立身）", lambda c: c.count_houses(["Sun", "Mars", "Uranus"], ["1宫", "10宫", "11宫"]) + (1.0 if c.in_houses("Uranus", ["1宫"]) else 0), 0.65, "houses"),
        ("moon_ven_4_7", "月/金落4/7宫（家庭或伴侣依附）", lambda c: c.count_houses(["Moon", "Venus"], ["4宫", "7宫"]), -0.65, "houses"),
        ("ruler_1_in_7", "命主星飞入7宫（以他人为重）", lambda c: c.ruler_in_houses("1宫", ["7宫"]), -0.6, "houses"),

        ("sun_moon_ven_ura", "日/月/金/水与天王星相位（精神独立）", lambda c: c.aspect_weight(["Sun", "Moon", "Venus", "Mercury"], ["Uranus"], ["合相", "三分相", "四分相", "冲相"]), 0.85, "aspects"),
        ("angular_ura_sat_ind", "天王/土星紧合上升(<=3°，高度自我闭环)", lambda c: c.angular_conj_strength(["Uranus", "Saturn"], ("Ascendant",)), 0.75, "aspects"),
        ("moon_ven_nep_soft", "月/金与海王/彼此合/拱/六合（情感黏连）", lambda c: c.aspect_weight(["Moon"], ["Venus", "Neptune"], ["合相", "三分相", "六分相"]), -0.8, "aspects"),

        ("fire_air_vs_water", "自我独立张力", lambda c: c.element_diff(["火", "风"], ["水"]), 0.9, "balance"),
    ]
    return evaluate_trait("独立/依赖", ctx, 5.0, max_scores, rules, "独立", "依赖", prior_offset=-1.15)


def score_versatile_focused(ctx):
    """多变 vs 专注：注意力广度与兴趣持续性（变动宫 vs 固定宫核心）"""
    max_scores = {"core": 2.4, "houses": 1.4, "aspects": 2.0, "modality": 2.2}
    rules = [
        ("merc_moon_mut", "水/月在双子/射手/双鱼", lambda c: c.count_signs(["Mercury", "Moon"], ["双子座", "射手座", "双鱼座"]), 0.9, "core"),
        ("merc_moon_fix", "水/月在天蝎/金牛/摩羯/狮子", lambda c: c.count_signs(["Mercury", "Moon"], ["天蝎座", "金牛座", "摩羯座", "狮子座"]), -0.9, "core"),

        ("personal_3_9_11", "个人行星落3/9/11宫（广度涉猎）", lambda c: c.count_houses(["Mercury", "Moon", "Venus"], ["3宫", "9宫", "11宫"]), 0.55, "houses"),
        ("personal_6_8_10", "个人行星落6/8/10宫（单点深耕）", lambda c: c.count_houses(["Mercury", "Sun", "Mars"], ["6宫", "8宫", "10宫"]), -0.55, "houses"),

        ("merc_moon_ura", "水/月与天王/木星相位（兴趣跳跃）", lambda c: c.aspect_weight(["Mercury", "Moon"], ["Uranus", "Jupiter"], ["合相", "三分相", "四分相", "冲相"]), 0.7, "aspects"),
        ("merc_sun_sat_plu", "水/日/火与土/冥相位（长期专注执着）", lambda c: c.aspect_weight(["Mercury", "Sun", "Mars"], ["Saturn", "Pluto"], ["合相", "三分相", "四分相"]), -0.8, "aspects"),

        ("mutable_vs_fixed_core", "全盘变动宫 vs 固定宫模式占比", lambda c: c.modality_ratio("变动") - c.modality_ratio("固定"), 3.2, "modality"),
    ]
    return evaluate_trait("多变/专注", ctx, 5.0, max_scores, rules, "多变", "专注")


# ==============================================================================
# 额外性格标签（18 项：6 校准 + 7 新增启用 + 4 休眠 + 1 占位）
# 目标触发概率：普通标签 ≈ 1/8 (12.5%)，高级标签 ≈ 1/16 (6.25%)
# 引入“典型共振(synergy)”分层，避免单条件拼凑，拉开极值盘与普通盘区分度
# ==============================================================================

def score_frankness(ctx):
    """坦率：喜欢说实话、直白不骗人（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.6, "houses": 1.6, "aspects": 2.6, "synergy": 1.4}
    rules = [
        ("merc_fire", "水星在白羊/射手/狮子（直白敢言）", lambda c: c.in_signs("Mercury", FIRE_SIGNS), 1.4, "core"),
        ("sun_asc_fire", "太阳/上升在白羊/射手/狮子", lambda c: c.count_signs(["Sun", "Ascendant"], FIRE_SIGNS), 0.75, "core"),
        ("merc_hidden", "水星在天蝎/双鱼/巨蟹（委婉或保留）", lambda c: c.in_signs("Mercury", WATER_SIGNS), -0.9, "core"),

        ("merc_1_9_house", "水星在1/9宫（直言不讳）", lambda c: c.in_houses("Mercury", ["1宫", "9宫"]), 0.9, "houses"),
        ("merc_12_8_house", "水星在8/12宫（秘密多/话留三分）", lambda c: c.in_houses("Mercury", ["8宫", "12宫"]), -0.85, "houses"),

        ("merc_sun_mars_jup", "水星与日/火/木合/拱/六合（真性情不伪装）", lambda c: c.aspect_weight(["Mercury"], ["Sun", "Mars", "Jupiter"], ["合相", "三分相", "六分相"]), 0.9, "aspects"),
        ("merc_ura_frank", "水星与天王合/冲（口无遮拦说实话）", lambda c: c.aspect_weight(["Mercury"], ["Uranus"], ["合相", "冲相"]), 0.7, "aspects"),
        ("merc_nep_hard", "水星与海王合/刑/冲（易修饰/含糊）", lambda c: c.aspect_weight(["Mercury"], ["Neptune"], ["合相", "四分相", "冲相"]), -0.95, "aspects"),
        ("merc_plu_hard", "水星与冥王刑/冲（城府/保留底牌）", lambda c: c.aspect_weight(["Mercury"], ["Pluto"], ["四分相", "冲相"]), -0.75, "aspects"),

        ("frank_synergy", "火象水星 + 太阳/木/火正相位共振", lambda c: c.in_signs("Mercury", FIRE_SIGNS) and c.has_aspect(["Mercury"], ["Sun", "Mars", "Jupiter"], ["合相", "三分相"]), 1.0, "synergy"),
    ]
    return evaluate_trait("坦率", ctx, 5.05, max_scores, rules, is_relative=False)


def score_trust(ctx):
    """信赖：容易轻信别人、缺乏防备心、比较好骗（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.6, "houses": 1.6, "aspects": 2.8, "synergy": 1.4}
    rules = [
        ("moon_merc_gullible", "月亮/水星/金星在双鱼/巨蟹/天秤（心软轻信）", lambda c: c.count_signs(["Moon", "Mercury", "Venus"], ["双鱼座", "巨蟹座", "天秤座"]), 0.9, "core"),
        ("sun_asc_pis_lib", "太阳/上升在双鱼/天秤/射手（天真滤镜）", lambda c: c.count_signs(["Sun", "Ascendant"], ["双鱼座", "天秤座", "射手座"]), 0.65, "core"),
        ("skeptic_signs", "水星/月亮在天蝎/摩羯/处女（多疑防备，不易受骗）", lambda c: c.count_signs(["Mercury", "Moon"], ["天蝎座", "摩羯座", "处女座"]), -0.9, "core"),

        ("moon_ven_7_12", "月/金/水在7/12宫（对关系或他人过度理想化）", lambda c: c.count_houses(["Moon", "Venus", "Mercury"], ["7宫", "12宫"]), 0.7, "houses"),
        ("sat_plu_1_3", "土/冥在1/3宫（警惕心强）", lambda c: c.count_houses(["Saturn", "Pluto"], ["1宫", "3宫"]), -0.65, "houses"),

        ("personal_nep_illusion", "水/月/金/日与海王合/刑/冲（滤镜过重、极易轻信受骗）", lambda c: c.aspect_weight(["Mercury", "Moon", "Venus", "Sun"], ["Neptune"], ["合相", "四分相", "冲相"]), 1.15, "aspects"),
        ("merc_jup_naive", "水/月与木星合/拱（盲目乐观信任他人）", lambda c: c.aspect_weight(["Mercury", "Moon"], ["Jupiter"], ["合相", "三分相"]), 0.65, "aspects"),
        ("merc_moon_sat_plu_guard", "水/月与土星/冥王星硬相位（合/刑/冲强防线）", lambda c: c.aspect_weight(["Mercury", "Moon"], ["Saturn", "Pluto"], ["合相", "四分相", "冲相"]), -0.95, "aspects"),

        ("trust_synergy", "海王与水/月相位 + 双鱼/巨蟹/天秤共振", lambda c: c.has_aspect(["Mercury", "Moon"], ["Neptune"], ["合相", "四分相", "冲相"]) and c.count_signs(["Moon", "Mercury", "Venus"], ["双鱼座", "巨蟹座", "天秤座"]) >= 1, 1.0, "synergy"),
    ]
    return evaluate_trait("信赖", ctx, 4.55, max_scores, rules, is_relative=False)


def score_loyalty(ctx):
    """忠义：重情义、护短、有原则底线、危难不背叛（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.4, "houses": 1.6, "aspects": 2.5, "synergy": 1.2}
    rules = [
        ("fixed_loyalty", "日/月/火在狮子/天蝎/金牛/巨蟹（重情护短）", lambda c: c.count_signs(["Sun", "Moon", "Mars"], ["狮子座", "天蝎座", "金牛座", "巨蟹座"]), 0.85, "core"),
        ("mutable_flighty", "日/月/金在双子/射手/水瓶（偏重自由变通）", lambda c: c.count_signs(["Sun", "Moon", "Venus"], ["双子座", "射手座", "水瓶座"]), -0.6, "core"),

        ("planets_11_8_4", "日/月/火/土落11/8/4宫（盟友、生死交与家族感）", lambda c: c.count_houses(["Sun", "Moon", "Mars", "Saturn"], ["11宫", "8宫", "4宫"]), 0.65, "houses"),

        ("sun_mars_sat_plu_loyal", "日/火/月与土星/冥王星合/拱/六合（铁血信义）", lambda c: c.aspect_weight(["Sun", "Mars", "Moon"], ["Saturn", "Pluto"], ["合相", "三分相", "六分相"]), 0.9, "aspects"),
        ("sun_mars_jup", "日/火与木星正相位（侠义慷慨）", lambda c: c.aspect_weight(["Sun", "Mars"], ["Jupiter"], ["合相", "三分相", "六分相"]), 0.65, "aspects"),
        ("venus_ura_detach", "金星/月亮与天王合/刑/冲（抽离易变）", lambda c: c.aspect_weight(["Venus", "Moon"], ["Uranus"], ["合相", "四分相", "冲相"]), -0.7, "aspects"),

        ("loyalty_synergy", "固定/巨蟹重情 + 土冥正相位共振", lambda c: c.count_signs(["Sun", "Moon", "Mars"], ["狮子座", "天蝎座", "金牛座", "巨蟹座"]) >= 2 and c.has_aspect(["Sun", "Mars", "Moon"], ["Saturn", "Pluto"], ["合相", "三分相"]), 0.9, "synergy"),
    ]
    return evaluate_trait("忠义", ctx, 3.95, max_scores, rules, is_relative=False)


def score_rich(ctx):
    """富贵：结构化财富积累、资源掌控与世俗地位潜力（高级标签，目标 ~6.25%）"""
    max_scores = {"core": 2.2, "houses": 2.8, "aspects": 2.8, "pattern": 2.0}
    rules = [
        ("ven_jup_dignity", "金星或木星入庙/旺（资源禀赋极佳）", lambda c: sum(1 for b in ("Venus", "Jupiter") if c.is_dignified(b)), 1.0, "core"),
        ("sun_sat_dignity", "太阳或土星入庙/旺（权柄与结构支撑）", lambda c: sum(1 for b in ("Sun", "Saturn") if c.is_dignified(b)), 0.75, "core"),
        ("ven_jup_debility", "金星或木星落陷", lambda c: sum(1 for b in ("Venus", "Jupiter") if c.is_debilitated(b)), -0.55, "core"),

        ("wealth_houses", "金/木/日/冥落2/8/10/11宫", lambda c: c.count_houses(["Venus", "Jupiter", "Sun", "Pluto"], ["2宫", "8宫", "10宫", "11宫"]), 0.85, "houses"),
        ("ruler_2_10_good", "2宫主或10宫主飞入1/2/8/10/11宫", lambda c: sum(1 for h in ("2宫", "10宫") if c.ruler_in_houses(h, ["1宫", "2宫", "8宫", "10宫", "11宫"])), 0.85, "houses"),
        ("malefic_2_debilitated", "海王星落2/8宫（财务易有迷雾损耗）", lambda c: c.count_houses(["Neptune"], ["2宫", "8宫"]), -0.45, "houses"),

        ("jup_ven_sun_plu", "木星与金/日/冥合/拱/六合（财富资源放大）", lambda c: c.aspect_weight(["Jupiter"], ["Venus", "Sun", "Pluto"], ["合相", "三分相", "六分相"]), 0.95, "aspects"),
        ("jup_sat_structure", "木星与土星合/拱/六合（实业与长期复利）", lambda c: c.aspect_weight(["Jupiter"], ["Saturn"], ["合相", "三分相", "六分相"]), 0.8, "aspects"),
        ("jup_mc_asc", "木/金合中天(MC)或上升(Ascendant)", lambda c: c.aspect_weight(["Jupiter", "Venus"], ["Mc", "Ascendant"], ["合相", "三分相"]), 0.9, "aspects"),
        ("ven_jup_nep_hard", "金/木与海王刑/冲（财务幻觉损耗）", lambda c: c.aspect_weight(["Venus", "Jupiter"], ["Neptune"], ["四分相", "冲相"]), -0.55, "aspects"),

        ("earth_grand_trine", "土象大三角或含金/木大三角", lambda c: c.has_grand_trine(element="土") or c.has_grand_trine(required_bodies=["Venus", "Jupiter"]), 1.2, "pattern"),
        ("rich_mutual_reception", "金木或日木互容（资源强流通）", lambda c: c.has_mutual_reception("Venus", "Jupiter") or c.has_mutual_reception("Sun", "Jupiter"), 0.8, "pattern"),
        ("rich_synergy", "财富宫位(2/8/10)与金木尊贵/吉相共振", lambda c: c.count_houses(["Venus", "Jupiter", "Sun", "Pluto"], ["2宫", "8宫", "10宫", "11宫"]) >= 2 and c.has_aspect(["Jupiter"], ["Venus", "Sun", "Pluto", "Saturn", "Mc"], ["合相", "三分相", "六分相"]), 1.15, "pattern"),
        ("fortune_2_10_jup", "福点落2/8/10宫且合/拱金木", lambda c: c.in_houses("Fortune", ["2宫", "8宫", "10宫"]) and c.has_aspect(["Fortune"], ["Venus", "Jupiter"], ["合相", "三分相"]), 0.9, "pattern"),
    ]
    return evaluate_trait("富贵", ctx, 1.55, max_scores, rules, is_relative=False)


def score_lucky(ctx):
    """幸运：顺遂度、贵人运、逢凶化吉与低阻力机遇（高级标签，目标 ~6.25%）"""
    max_scores = {"core": 2.0, "houses": 2.2, "aspects": 3.0, "pattern": 2.5}
    rules = [
        ("jup_ven_dignified", "木/金入庙旺", lambda c: sum(1 for b in ("Jupiter", "Venus") if c.is_dignified(b)), 0.85, "core"),
        ("moon_taurus_cancer", "月亮在金牛/巨蟹（情绪与生活滋养）", lambda c: c.in_signs("Moon", ["金牛座", "巨蟹座"]), 0.65, "core"),

        ("jup_ven_angles", "木/金落1/4/7/10角宫或5/9/11宫", lambda c: c.count_houses(["Jupiter", "Venus"], ["1宫", "4宫", "7宫", "10宫", "5宫", "9宫", "11宫"]), 0.7, "houses"),
        ("jup_12_guard", "木星在12宫（暗中贵人逢凶化吉）", lambda c: c.in_houses("Jupiter", ["12宫"]), 0.6, "houses"),
        ("sat_1_12_heavy", "土星落1/12宫（阻力感略增）", lambda c: c.in_houses("Saturn", ["1宫", "12宫"]), -0.45, "houses"),

        ("jup_personal_soft", "木星与日/月/水/金/火/上升合/拱/六合", lambda c: c.aspect_weight(["Jupiter"], PERSONAL_PLANETS + ["Ascendant"], ["合相", "三分相", "六分相"]), 0.9, "aspects"),
        ("ven_sun_moon_soft", "金星与日/月/上升合/拱", lambda c: c.aspect_weight(["Venus"], ["Sun", "Moon", "Ascendant"], ["合相", "三分相"]), 0.75, "aspects"),
        ("ura_jup_surprise", "木星与天王星合/拱（意外惊喜机遇）", lambda c: c.aspect_weight(["Jupiter"], ["Uranus"], ["合相", "三分相"]), 0.7, "aspects"),
        ("sat_plu_personal_hard", "土/冥与日/月/金/上升刑/冲（磨难感）", lambda c: c.aspect_weight(["Saturn", "Pluto"], ["Sun", "Moon", "Venus", "Ascendant"], ["四分相", "冲相"]), -0.65, "aspects"),

        ("grand_trine_lucky", "大三角格局（顺遂流动）", lambda c: c.has_grand_trine(), 1.3, "pattern"),
        ("minor_trine_lucky", "小三角格局（贵人助力）", lambda c: c.has_minor_trine(), 0.85, "pattern"),
        ("fortune_angles", "福点落角宫且与木/金/日/月合/拱/六合", lambda c: c.in_houses("Fortune", ["1宫", "4宫", "7宫", "10宫"]) and c.has_aspect(["Fortune"], ["Jupiter", "Venus", "Sun", "Moon"], ["合相", "三分相", "六分相"]), 1.0, "pattern"),
    ]
    return evaluate_trait("幸运", ctx, 3.05, max_scores, rules, is_relative=False)


def score_dark(ctx):
    """阴暗：心理畸形、极端执念与潜在越界/犯罪倾向（高级标签，目标 ~6.25%）"""
    max_scores = {"core": 2.2, "houses": 2.2, "aspects": 3.2, "pattern": 2.0}
    rules = [
        ("scorpio_pluto_heavy", "月亮/火星/水星在天蝎/摩羯（极端执念底色）", lambda c: c.count_signs(["Moon", "Mars", "Mercury"], ["天蝎座", "摩羯座"]), 0.7, "core"),
        ("moon_pis_lib_soft", "月亮在双鱼/天秤/金牛（柔和缓冲）", lambda c: c.in_signs("Moon", ["双鱼座", "天秤座", "金牛座"]), -0.55, "core"),

        ("malefic_8_12", "火/土/冥/莉莉丝落8/12宫（潜意识压抑与暗面）", lambda c: c.count_houses(["Mars", "Saturn", "Pluto", "Lilith"], ["8宫", "12宫"]), 0.7, "houses"),
        ("ruler_1_in_8_12", "命主星飞入8/12宫", lambda c: c.ruler_in_houses("1宫", ["8宫", "12宫"]), 0.7, "houses"),
        ("jup_ven_1_9_11", "木/金落1/9/11宫（道德与社会化缓冲）", lambda c: c.count_houses(["Jupiter", "Venus"], ["1宫", "9宫", "11宫"]), -0.35, "houses"),

        ("mars_plu_hard", "火星与冥王星合/刑/冲（极端暴力/控制执念）", lambda c: c.aspect_weight(["Mars"], ["Pluto"], ["合相", "四分相", "冲相"]), 1.4, "aspects"),
        ("moon_plu_sat_hard", "月亮与冥王/土星合/刑/冲（创伤扭曲/冷酷防御）", lambda c: c.aspect_weight(["Moon"], ["Pluto", "Saturn"], ["合相", "四分相", "冲相"]), 1.05, "aspects"),
        ("mars_sat_ura_hard", "火星与土星/天王星刑/冲（反社会冲动或压抑爆发）", lambda c: c.aspect_weight(["Mars"], ["Saturn", "Uranus"], ["四分相", "冲相"]), 0.95, "aspects"),
        ("merc_plu_hard", "水星与冥王合/刑/冲（阴暗算计或扭曲认知）", lambda c: c.aspect_weight(["Mercury"], ["Pluto"], ["合相", "四分相", "冲相"]), 0.7, "aspects"),
        ("jup_ven_mitigation", "木星与日/月/火三分相（良知显著缓冲）", lambda c: c.aspect_weight(["Jupiter"], ["Sun", "Moon", "Mars"], ["三分相"]), -0.55, "aspects"),

        ("t_square_malefic", "T三角顶点为火/冥/土/月（高压心理畸变风险）", lambda c: c.has_t_square(apex_bodies=["Mars", "Pluto", "Saturn", "Moon"]), 1.15, "pattern"),
        ("lilith_chiron_8_12_hard", "莉莉丝/凯龙在8/12宫且与火/冥/月硬相位", lambda c: c.count_houses(["Lilith", "Chiron"], ["8宫", "12宫"]) > 0 and c.has_aspect(["Lilith", "Chiron"], ["Mars", "Pluto", "Moon"], ["合相", "四分相", "冲相"]), 0.95, "pattern"),
    ]
    return evaluate_trait("阴暗", ctx, 3.9, max_scores, rules, is_relative=False)


# --- 7 个新启用高区分度额外标签 ---

def score_humor(ctx):
    """幽默：机智诙谐、反差感与语言逗趣能力（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.6, "houses": 1.8, "aspects": 3.0, "synergy": 1.6}
    rules = [
        ("merc_ven_wit", "水/金/木在双子/射手/水瓶/狮子", lambda c: c.count_signs(["Mercury", "Venus", "Jupiter"], ["双子座", "射手座", "水瓶座", "狮子座"]), 0.8, "core"),
        ("moon_air_sag", "月亮在双子/射手/水瓶（反应机灵）", lambda c: c.in_signs("Moon", ["双子座", "射手座", "水瓶座"]), 0.65, "core"),
        ("heavy_serious", "水/月在摩羯/天蝎（严肃少谐谑）", lambda c: c.count_signs(["Mercury", "Moon"], ["摩羯座", "天蝎座"]), -0.7, "core"),

        ("merc_jup_ven_3_5_11", "水/金/木落3/5/11/9宫（段子、娱乐与群聊核心）", lambda c: c.count_houses(["Mercury", "Venus", "Jupiter"], ["3宫", "5宫", "11宫", "9宫"]), 0.55, "houses"),

        ("merc_jup_ura", "水星与木星/天王星相位（神转折与喜剧天赋）", lambda c: c.aspect_weight(["Mercury"], ["Jupiter", "Uranus"], ["合相", "三分相", "六分相", "四分相"]), 1.15, "aspects"),
        ("ven_jup_ura", "金星与木星/天王星调和（讨喜幽默感）", lambda c: c.aspect_weight(["Venus"], ["Jupiter", "Uranus"], ["合相", "三分相", "六分相"]), 0.75, "aspects"),
        ("merc_sat_dry", "水星紧合/刑土星（偏一本正经）", lambda c: c.aspect_weight(["Mercury"], ["Saturn"], ["合相", "四分相"]), -0.7, "aspects"),

        ("humor_synergy", "风火水木/天+机智星座共振", lambda c: c.count_signs(["Mercury", "Moon", "Sun"], ["双子座", "射手座", "水瓶座", "狮子座"]) >= 2 and c.has_aspect(["Mercury", "Moon"], ["Jupiter", "Uranus"], ["合相", "三分相", "六分相", "四分相"]), 1.35, "synergy"),
    ]
    return evaluate_trait("幽默", ctx, 3.75, max_scores, rules, is_relative=False)


def score_expression(ctx):
    """表达：语言文字、沟通感染力与舞台/审美呈现力（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.5, "houses": 2.2, "aspects": 2.8, "dignity": 1.0, "synergy": 1.6}
    rules = [
        ("merc_ven_expr", "水/金在双子/狮子/天秤/射手/处女", lambda c: c.count_signs(["Mercury", "Venus"], ["双子座", "狮子座", "天秤座", "射手座", "处女座"]), 0.75, "core"),
        ("sun_leo_gem", "太阳/上升在双子/狮子/天秤", lambda c: c.count_signs(["Sun", "Ascendant"], ["双子座", "狮子座", "天秤座"]), 0.55, "core"),
        ("merc_retro_block", "水星逆行（口头即时表达略卡顿）", lambda c: c.is_retro("Mercury"), -0.45, "core"),

        ("merc_ven_1_3_5_10", "水/金/日落1/3/5/10/2宫（自我展现与声音输出）", lambda c: c.count_houses(["Mercury", "Venus", "Sun"], ["1宫", "3宫", "5宫", "10宫", "2宫"]), 0.55, "houses"),
        ("ruler_3_strong", "3宫主飞入1/3/5/10/11宫", lambda c: c.ruler_in_houses("3宫", ["1宫", "3宫", "5宫", "10宫", "11宫"]), 0.75, "houses"),

        ("merc_ven_sun_jup", "水星与金/日/木/上升合/拱/六合", lambda c: c.aspect_weight(["Mercury"], ["Venus", "Sun", "Jupiter", "Ascendant"], ["合相", "三分相", "六分相"]), 0.95, "aspects"),
        ("moon_jup_ven_expr", "月亮与木星/金星合/拱（情绪感染力）", lambda c: c.aspect_weight(["Moon"], ["Jupiter", "Venus"], ["合相", "三分相"]), 0.65, "aspects"),
        ("ven_nep_art", "金星与海王/水星调和（感染力与文采）", lambda c: c.aspect_weight(["Venus"], ["Neptune"], ["合相", "三分相", "六分相"]), 0.65, "aspects"),
        ("merc_sat_12", "水星在12宫且刑土星（表达受阻）", lambda c: c.in_houses("Mercury", ["12宫"]) and c.has_aspect(["Mercury"], ["Saturn"], ["合相", "四分相"]), -0.8, "aspects"),

        ("merc_dignified", "水星入庙/旺（双子/处女）", lambda c: c.is_dignified("Mercury"), 0.85, "dignity"),
        ("expr_synergy", "表达宫位(1/3/5/10) + 水星吉相/入庙共振", lambda c: c.count_houses(["Mercury", "Venus", "Sun"], ["1宫", "3宫", "5宫", "10宫"]) >= 2 and (c.is_dignified("Mercury") or c.has_aspect(["Mercury"], ["Venus", "Jupiter", "Sun", "Moon"], ["合相", "三分相", "六分相"])), 1.35, "synergy"),
    ]
    return evaluate_trait("表达", ctx, 2.65, max_scores, rules, is_relative=False)


def score_creativity(ctx):
    """创意：灵感、审美与非线性原创力（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.2, "houses": 2.0, "aspects": 2.8, "pattern": 1.6}
    rules = [
        ("pis_aqu_leo", "水/金/月/日在双鱼/水瓶/狮子", lambda c: c.count_signs(["Mercury", "Venus", "Moon", "Sun"], ["双鱼座", "水瓶座", "狮子座"]), 0.7, "core"),
        ("ven_pis_tau_lib", "金星入庙/旺（审美造诣）", lambda c: c.is_dignified("Venus"), 0.7, "core"),

        ("planets_5_12_11", "水/金/日/海/天落5/12/11宫", lambda c: c.count_houses(["Mercury", "Venus", "Sun", "Neptune", "Uranus"], ["5宫", "12宫", "11宫"]), 0.6, "houses"),
        ("ruler_5_strong", "5宫主飞入1/5/9/11/12宫", lambda c: c.ruler_in_houses("5宫", ["1宫", "5宫", "9宫", "11宫", "12宫"]), 0.7, "houses"),

        ("merc_ven_nep_ura", "水/金/日与海王/天王任何主相位（灵感与原创）", lambda c: c.aspect_weight(["Mercury", "Venus", "Sun"], ["Neptune", "Uranus"], ["合相", "三分相", "六分相", "四分相"]), 0.9, "aspects"),
        ("moon_nep_ura", "月亮与海王/天王合/拱（潜意识灵感流）", lambda c: c.aspect_weight(["Moon"], ["Neptune", "Uranus"], ["合相", "三分相"]), 0.75, "aspects"),

        ("water_air_stellium", "5/12宫或双鱼/水瓶星群", lambda c: bool(c.stellium_houses & {"5宫", "12宫"} or c.stellium_signs & {"双鱼座", "水瓶座"}), 1.0, "pattern"),
        ("creativity_synergy", "5/12/11宫 + 海王/天王与个人星强共振", lambda c: c.count_houses(["Mercury", "Venus", "Sun", "Neptune", "Uranus"], ["5宫", "12宫", "11宫"]) >= 2 and c.has_aspect(["Mercury", "Venus", "Sun", "Moon"], ["Neptune", "Uranus"], ["合相", "三分相", "四分相"]), 1.2, "pattern"),
    ]
    return evaluate_trait("创意", ctx, 2.15, max_scores, rules, is_relative=False)


def score_curiosity(ctx):
    """好奇：纯粹的求知欲、探索心与跨界学习欲（普通标签，目标 ~12.5%）"""
    max_scores = {"core": 2.4, "houses": 2.2, "aspects": 2.8, "synergy": 1.6}
    rules = [
        ("merc_gem_sag_aqu", "水星在双子/射手/水瓶/白羊", lambda c: c.in_signs("Mercury", ["双子座", "射手座", "水瓶座", "白羊座"]), 1.2, "core"),
        ("sun_moon_curious", "日/月/上升在双子/射手/水瓶", lambda c: c.count_signs(["Sun", "Moon", "Ascendant"], ["双子座", "射手座", "水瓶座"]), 0.65, "core"),

        ("merc_sun_3_9_11", "水/日/木/天落3/9/11宫（阅读、远行与新知）", lambda c: c.count_houses(["Mercury", "Sun", "Jupiter", "Uranus"], ["3宫", "9宫", "11宫"]), 0.65, "houses"),

        ("merc_ura_jup_all", "水星与天王/木星合/拱/六合/冲", lambda c: c.aspect_weight(["Mercury"], ["Uranus", "Jupiter"], ["合相", "三分相", "六分相", "冲相"]), 1.1, "aspects"),
        ("sun_moon_ura", "日/月与天王星合/拱/六合", lambda c: c.aspect_weight(["Sun", "Moon"], ["Uranus"], ["合相", "三分相", "六分相"]), 0.75, "aspects"),
        ("merc_plu_dig", "水星与冥王合/拱（刨根问底的探究欲）", lambda c: c.aspect_weight(["Mercury"], ["Pluto"], ["合相", "三分相"]), 0.7, "aspects"),

        ("curiosity_synergy", "水星在好奇星座/3·9·11宫 + 天王/木星共振", lambda c: (c.in_signs("Mercury", ["双子座", "射手座", "水瓶座", "白羊座"]) or c.in_houses("Mercury", ["3宫", "9宫", "11宫"])) and c.has_aspect(["Mercury", "Sun", "Moon"], ["Uranus", "Jupiter"], ["合相", "三分相", "六分相"]), 1.3, "synergy"),
    ]
    return evaluate_trait("好奇", ctx, 3.1, max_scores, rules, is_relative=False)


def score_charm(ctx):
    """魅力：人见人爱、自带吸引力与好人缘（高级标签，目标 ~6.25%）"""
    max_scores = {"core": 2.2, "houses": 2.2, "aspects": 3.0, "dignity": 1.0, "synergy": 1.6}
    rules = [
        ("ven_lib_tau_pis_leo", "金星在天秤/金牛/双鱼/狮子/白羊", lambda c: c.in_signs("Venus", ["天秤座", "金牛座", "双鱼座", "狮子座", "白羊座"]), 0.95, "core"),
        ("asc_lib_leo_pis", "上升在天秤/狮子/双鱼/金牛/天蝎", lambda c: c.in_signs("Ascendant", ["天秤座", "狮子座", "双鱼座", "金牛座", "天蝎座"]), 0.8, "core"),

        ("ven_jup_sun_1_5_7_11", "金/木/日/海落1/5/7/11/10宫（舞台与社交耀眼）", lambda c: c.count_houses(["Venus", "Jupiter", "Sun", "Neptune"], ["1宫", "5宫", "7宫", "11宫", "10宫"]), 0.55, "houses"),
        ("ruler_1_in_1_5_7", "命主星飞入1/5/7/11/10宫", lambda c: c.ruler_in_houses("1宫", ["1宫", "5宫", "7宫", "11宫", "10宫"]), 0.6, "houses"),

        ("ven_asc_mc", "金星/木星合/拱上升(Ascendant)或中天(Mc)", lambda c: c.aspect_weight(["Venus", "Jupiter"], ["Ascendant", "Mc"], ["合相", "三分相", "六分相"]), 1.15, "aspects"),
        ("ven_angular_charm", "金星/木星/海王紧合上升/中天(<=3°，舞台与镜头魅力)", lambda c: c.angular_conj_strength(["Venus", "Jupiter", "Neptune"]), 1.0, "aspects"),
        ("ven_jup_nep_plu", "金星/太阳与木星/海王/冥王/火星调和或合相（磁力与亲和力）", lambda c: c.aspect_weight(["Venus", "Sun"], ["Jupiter", "Neptune", "Pluto"], ["合相", "三分相", "六分相"]), 0.8, "aspects"),
        ("sun_ven_moon_ven", "日金合或月金/月木合/拱", lambda c: c.aspect_weight(["Venus", "Jupiter"], ["Sun", "Moon"], ["合相", "三分相"]), 0.75, "aspects"),

        ("ven_dignified", "金星入庙/旺", lambda c: c.is_dignified("Venus"), 0.85, "dignity"),
        ("charm_synergy", "金星/海王/木星在角宫或合轴 + 日月金正相共振", lambda c: (c.angular_conj_strength(["Venus", "Jupiter", "Neptune"]) > 0 or c.count_houses(["Venus", "Neptune"], ["1宫", "10宫", "7宫"]) >= 1) and c.has_aspect(["Venus", "Jupiter"], ["Sun", "Moon", "Ascendant", "Mc"], ["合相", "三分相", "六分相"]), 1.35, "synergy"),
    ]
    return evaluate_trait("魅力", ctx, 1.15, max_scores, rules, is_relative=False)


def score_spirituality(ctx):
    """灵性：偏玄学上的灵性感应、通灵直觉与言出法随显化感（高级标签，目标 ~6.25%）"""
    max_scores = {"core": 2.2, "houses": 2.4, "aspects": 3.2, "nodes": 1.6}
    rules = [
        ("pis_sco_signs", "日/月/水/升在双鱼/天蝎", lambda c: c.count_signs(["Sun", "Moon", "Mercury", "Ascendant"], ["双鱼座", "天蝎座"]), 0.85, "core"),
        ("nep_dignified_personal", "海王星入庙/旺且与个人行星/轴点成紧相位", lambda c: c.is_dignified("Neptune") and c.has_aspect(["Neptune"], PERSONAL_PLANETS + ["Ascendant", "Mc"], ["合相", "三分相", "四分相", "冲相"]), 0.55, "core"),

        ("planets_8_12", "日/月/水/海/木落8/12/9宫（玄学、潜意识与灵界通道）", lambda c: c.count_houses(["Sun", "Moon", "Mercury", "Neptune", "Jupiter"], ["8宫", "12宫", "9宫"]), 0.65, "houses"),
        ("ruler_1_12_8", "命主星飞入8/12/9宫", lambda c: c.ruler_in_houses("1宫", ["8宫", "12宫", "9宫"]), 0.7, "houses"),

        ("merc_nep_plu_word", "水星与海王/冥王合/拱/六合（言语直通潜意识、言出法随感）", lambda c: c.aspect_weight(["Mercury"], ["Neptune", "Pluto"], ["合相", "三分相", "六分相"]), 1.2, "aspects"),
        ("moon_sun_nep", "月亮/太阳与海王星相位（高敏灵性直觉）", lambda c: c.aspect_weight(["Moon", "Sun"], ["Neptune"], ["合相", "三分相", "六分相", "四分相"]), 1.05, "aspects"),
        ("jup_nep_spirit", "木星与海王星合/拱/六合（玄学信仰与宏大灵性）", lambda c: c.aspect_weight(["Jupiter"], ["Neptune"], ["合相", "三分相", "六分相"]), 0.9, "aspects"),
        ("nep_asc_mc", "海王星合上升/中天", lambda c: c.aspect_weight(["Neptune"], ["Ascendant", "Mc"], ["合相"]), 0.95, "aspects"),

        ("nodes_chiron_8_12_nep", "北交/宿命点/凯龙落8/12宫或合海王", lambda c: c.count_houses(["North_node", "Vertex", "Chiron"], ["8宫", "12宫"]) * 0.45 + c.aspect_weight(["North_node", "Vertex", "Chiron"], ["Neptune"], ["合相"]) * 0.7, None, "nodes"),
        ("spirit_synergy", "紧海王相位(orb<=2°) + 8/12/9宫灵性共振", lambda c: any(a["type"] in ("合相", "三分相", "四分相") and float(a.get("orb", 9)) <= 2.0 and ("Neptune" in (a["p1"], a["p2"])) and bool({"Sun", "Moon", "Mercury", "Ascendant"} & {a["p1"], a["p2"]}) for a in c.aspects) and c.count_houses(["Sun", "Moon", "Mercury", "Neptune"], ["8宫", "12宫", "9宫", "3宫"]) >= 1, 1.1, "nodes"),
    ]
    return evaluate_trait("灵性", ctx, 2.6, max_scores, rules, is_relative=False)


def score_prophet(ctx):
    """先知：超越常人的正确认知，判断总能被客观现实印证（高级标签，目标 ~6.25%）"""
    max_scores = {"core": 2.0, "houses": 2.4, "aspects": 3.4, "dignity": 1.6}
    rules = [
        ("merc_insight_signs", "水星在处女/水瓶/天蝎/双子/白羊（锐利洞见）", lambda c: c.in_signs("Mercury", ["处女座", "水瓶座", "天蝎座", "双子座", "白羊座"]), 0.9, "core"),
        ("sun_9_11_aqu_sag", "太阳/月亮在水瓶/射手/处女/双鱼", lambda c: c.count_signs(["Sun", "Moon"], ["水瓶座", "射手座", "处女座", "双鱼座"]), 0.5, "core"),

        ("merc_sun_9_11_8", "水/日/木/天落9/11/8/3宫（远见、未来趋势与敏锐洞察）", lambda c: c.count_houses(["Mercury", "Sun", "Jupiter", "Uranus"], ["9宫", "11宫", "8宫", "3宫"]), 0.6, "houses"),
        ("ruler_9_1", "9宫主飞入1/9/10/11宫", lambda c: c.ruler_in_houses("9宫", ["1宫", "9宫", "10宫", "11宫"]), 0.75, "houses"),

        ("merc_ura_prophecy", "水星与天王星合/拱/六合（超前预判与顿悟）", lambda c: c.aspect_weight(["Mercury"], ["Uranus"], ["合相", "三分相", "六分相"]), 1.3, "aspects"),
        ("merc_sat_verify", "水星与土星合/拱/六合（判断经得起客观现实印证）", lambda c: c.aspect_weight(["Mercury"], ["Saturn"], ["合相", "三分相", "六分相"]), 1.15, "aspects"),
        ("merc_plu_penetrate", "水星与冥王星合/拱/六合（穿透表象直击本质规律）", lambda c: c.aspect_weight(["Mercury"], ["Pluto"], ["合相", "三分相", "六分相"]), 1.05, "aspects"),
        ("sun_jup_ura", "太阳/木星与天王合/拱（宏观先见）", lambda c: c.aspect_weight(["Sun", "Jupiter"], ["Uranus"], ["合相", "三分相"]), 0.75, "aspects"),
        ("merc_nep_illusion_penalty", "水星与海王星刑/冲（主观幻想削弱客观印证准度）", lambda c: c.aspect_weight(["Mercury"], ["Neptune"], ["四分相", "冲相"]), -0.9, "aspects"),

        ("merc_dignified_retro", "水星入庙旺或逆行深度推演", lambda c: (1.0 if c.is_dignified("Mercury") else 0.0) + (0.4 if c.is_retro("Mercury") else 0.0), 0.7, "dignity"),
        ("prophet_synergy", "水星+天王/土星/冥王双星联动（洞察+现实印证共振）", lambda c: sum(1 for p in ("Uranus", "Saturn", "Pluto") if c.has_aspect(["Mercury", "Sun"], [p], ["合相", "三分相", "六分相"])) >= 2, 1.2, "dignity"),
    ]
    return evaluate_trait("先知", ctx, 2.55, max_scores, rules, is_relative=False)


# --- 休眠与占位标签 ---

def _score_dormant(trait_name, val=3.0):
    print(f"[v2][{trait_name}] 休眠标签（与16组相对性格高重合），最终得分: {val:.2f}")
    return val


def calculate_personality(planet_info, asteroid_info, house_table, body_aspects, is_day=None):
    """2.0 性格分析主入口"""
    ctx = ChartContext(planet_info, asteroid_info, house_table, body_aspects, is_day=is_day)

    relative_traits = {
        "extrovert_introvert": score_extrovert_introvert(ctx),
        "passionate_calm": score_passionate_calm(ctx),
        "empathetic_self": score_empathetic_self(ctx),
        "ambitious_indifferent": score_ambitious_indifferent(ctx),
        "proactive_laidback": score_proactive_laidback(ctx),
        "inclusive_rigid": score_inclusive_rigid(ctx),
        "intuitive_rational": score_intuitive_rational(ctx),
        "steady_restless": score_steady_restless(ctx),
        "adventurous_cautious": score_adventurous_cautious(ctx),
        "idealistic_practical": score_idealistic_practical(ctx),
        "resilient_fragile": score_resilient_fragile(ctx),
        "innovative_conservative": score_innovative_conservative(ctx),
        "disciplined_spontaneous": score_disciplined_spontaneous(ctx),
        "detailed_bigpicture": score_detailed_bigpicture(ctx),
        "independent_dependent": score_independent_dependent(ctx),
        "versatile_focused": score_versatile_focused(ctx),
    }

    extra_traits = {
        "幽默": score_humor(ctx),
        "负责": _score_dormant("负责", 3.0),
        "好奇": score_curiosity(ctx),
        "坚持": _score_dormant("坚持", 3.0),
        "坦率": score_frankness(ctx),
        "果断": _score_dormant("果断", 3.0),
        "适应": _score_dormant("适应", 3.0),
        "表达": score_expression(ctx),
        "信赖": score_trust(ctx),
        "创意": score_creativity(ctx),
        "忠义": score_loyalty(ctx),
        "富贵": score_rich(ctx),
        "幸运": score_lucky(ctx),
        "阴暗": score_dark(ctx),
        "魅力": score_charm(ctx),
        "灵性": score_spirituality(ctx),
        "先知": score_prophet(ctx),
        "加1": 0.0,
    }

    print("[v2] Personality Results:")
    print("[v2] Relative Traits:", {k: f"{v['score']:.2f} ({v['label']})" for k, v in relative_traits.items()})
    print("[v2] Extra Traits:", {k: f"{v:.2f}" for k, v in extra_traits.items()})

    return {
        "relative_traits": relative_traits,
        "extra_traits": extra_traits,
    }
