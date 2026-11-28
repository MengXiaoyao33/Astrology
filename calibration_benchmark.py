"""
名人/经典星盘金标准校准集（Ground-Truth Benchmark，32 位历史与现代人物 / 120+ 条核心特征）
使用公开出生记录与公认性格特征，降低单一误传出生信息带来的偏差，评估 1.0 与 2.0 的个体准确度。
"""

import io
import contextlib
from app import app

BENCHMARK_CASES = [
    {
        "name": "阿尔伯特·爱因斯坦 (Einstein)",
        "birthday": "1879-03-14", "birthtime": "11:30",
        "lat": 48.4011, "lng": 9.9876, "utc_offset_hours": 1.0,
        "expected_rel": {
            "intuitive_rational": (">", 5.0, "直觉洞察"),
            "idealistic_practical": (">", 5.0, "理想主义"),
            "innovative_conservative": (">", 5.0, "创新颠覆"),
            "independent_dependent": (">", 5.0, "高度独立"),
            "detailed_bigpicture": ("<", 5.0, "宏观理论视野"),
        },
        "expected_extra_high": ["好奇", "先知", "灵性"],
    },
    {
        "name": "史蒂夫·乔布斯 (Steve Jobs)",
        "birthday": "1955-02-24", "birthtime": "19:15",
        "lat": 37.7749, "lng": -122.4194, "utc_offset_hours": -8.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "极强进取心"),
            "innovative_conservative": (">", 5.0, "极致创新"),
            "proactive_laidback": (">", 5.0, "强主导主动"),
            "independent_dependent": (">", 5.0, "极度独立"),
            "inclusive_rigid": ("<", 5.0, "偏执刚性完美主义"),
        },
        "expected_extra_high": ["创意", "坦率"],
    },
    {
        "name": "玛丽莲·梦露 (Marilyn Monroe)",
        "birthday": "1926-06-01", "birthtime": "09:30",
        "lat": 34.0522, "lng": -118.2437, "utc_offset_hours": -8.0,
        "expected_rel": {
            "empathetic_self": (">", 5.0, "高共情敏感"),
            "idealistic_practical": (">", 5.0, "浪漫理想"),
            "resilient_fragile": ("<", 5.0, "内心敏感脆弱"),
        },
        "expected_extra_high": ["魅力", "表达"],
    },
    {
        "name": "尼古拉·特斯拉 (Nikola Tesla)",
        "birthday": "1856-07-10", "birthtime": "00:00",
        "lat": 44.5667, "lng": 15.3167, "utc_offset_hours": 1.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "孤僻内向"),
            "innovative_conservative": (">", 5.0, "超越时代的创新"),
            "independent_dependent": (">", 5.0, "极度独立"),
            "idealistic_practical": (">", 5.0, "理想主义"),
        },
        "expected_extra_high": ["先知", "好奇", "创意"],
    },
    {
        "name": "拿破仑·波拿巴 (Napoleon)",
        "birthday": "1769-08-15", "birthtime": "11:30",
        "lat": 41.9192, "lng": 8.7386, "utc_offset_hours": 1.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "极强野心进取"),
            "proactive_laidback": (">", 5.0, "铁腕主动"),
            "resilient_fragile": (">", 5.0, "强韧抗压"),
            "detailed_bigpicture": ("<", 5.0, "宏观战略"),
        },
        "expected_extra_high": ["富贵"],
    },
    {
        "name": "卡尔·荣格 (Carl Jung)",
        "birthday": "1875-07-26", "birthtime": "19:32",
        "lat": 47.5956, "lng": 9.3211, "utc_offset_hours": 1.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "深度内向"),
            "intuitive_rational": (">", 5.0, "原型直觉洞察"),
            "independent_dependent": (">", 5.0, "独立思想体系"),
        },
        "expected_extra_high": ["灵性", "先知"],
    },
    {
        "name": "泰勒·斯威夫特 (Taylor Swift)",
        "birthday": "1989-12-13", "birthtime": "05:17",
        "lat": 40.3356, "lng": -75.9269, "utc_offset_hours": -5.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "极强事业进取"),
            "empathetic_self": (">", 5.0, "共情抒情"),
            "passionate_calm": (">", 5.0, "情感热烈"),
        },
        "expected_extra_high": ["表达", "创意", "魅力"],
    },
    {
        "name": "埃隆·马斯克 (Elon Musk)",
        "birthday": "1971-06-28", "birthtime": "07:30",
        "lat": -25.7479, "lng": 28.2293, "utc_offset_hours": 2.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "宏大进取"),
            "innovative_conservative": (">", 5.0, "激进创新"),
            "independent_dependent": (">", 5.0, "高度独立"),
            "resilient_fragile": (">", 5.0, "极高抗压"),
        },
        "expected_extra_high": ["先知", "好奇"],
    },
    {
        "name": "列奥纳多·达·芬奇 (Da Vinci)",
        "birthday": "1452-04-15", "birthtime": "21:40",
        "lat": 43.7833, "lng": 10.9250, "utc_offset_hours": 1.0,
        "expected_rel": {
            "detailed_bigpicture": ("<", 5.0, "跨学科宏观"),
            "idealistic_practical": (">", 5.0, "理想与艺术"),
            "versatile_focused": (">", 5.0, "多才多变跨界"),
            "independent_dependent": (">", 5.0, "独立思考"),
        },
        "expected_extra_high": ["好奇", "创意"],
    },
    {
        "name": "艾萨克·牛顿 (Isaac Newton)",
        "birthday": "1643-01-04", "birthtime": "01:38",
        "lat": 52.8117, "lng": -0.6300, "utc_offset_hours": 0.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "孤僻内向"),
            "intuitive_rational": ("<", 5.0, "严密数理理性"),
            "independent_dependent": (">", 5.0, "高度独立"),
            "versatile_focused": ("<", 5.0, "深度专注"),
        },
        "expected_extra_high": ["先知"],
    },
    {
        "name": "莫扎特 (Mozart)",
        "birthday": "1756-01-27", "birthtime": "20:00",
        "lat": 47.8095, "lng": 13.0550, "utc_offset_hours": 1.0,
        "expected_rel": {
            "extrovert_introvert": (">", 5.0, "社交活泼外向"),
            "passionate_calm": (">", 5.0, "情感丰富热情"),
            "disciplined_spontaneous": ("<", 5.0, "率性随性"),
        },
        "expected_extra_high": ["创意", "幽默", "表达"],
    },
    {
        "name": "贝多芬 (Beethoven)",
        "birthday": "1770-12-16", "birthtime": "13:00",
        "lat": 50.7374, "lng": 7.0982, "utc_offset_hours": 1.0,
        "expected_rel": {
            "passionate_calm": (">", 5.0, "澎湃热情"),
            "resilient_fragile": (">", 5.0, "极度坚韧抗争"),
            "inclusive_rigid": ("<", 5.0, "倔强刚性"),
            "ambitious_indifferent": (">", 5.0, "强进取"),
        },
        "expected_extra_high": ["创意"],
    },
    {
        "name": "温斯顿·丘吉尔 (Churchill)",
        "birthday": "1874-11-30", "birthtime": "01:30",
        "lat": 51.8458, "lng": -1.3536, "utc_offset_hours": 0.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "政治进取"),
            "proactive_laidback": (">", 5.0, "强硬主动"),
            "resilient_fragile": (">", 5.0, "绝不屈服坚韧"),
            "extrovert_introvert": (">", 5.0, "外向演说"),
        },
        "expected_extra_high": ["幽默", "表达"],
    },
    {
        "name": "巴勃罗·毕加索 (Picasso)",
        "birthday": "1881-10-25", "birthtime": "23:15",
        "lat": 36.7213, "lng": -4.4214, "utc_offset_hours": 0.0,
        "expected_rel": {
            "passionate_calm": (">", 5.0, "炽烈热情"),
            "innovative_conservative": (">", 5.0, "艺术革新"),
            "proactive_laidback": (">", 5.0, "强主导"),
            "empathetic_self": ("<", 5.0, "强自我中心"),
        },
        "expected_extra_high": ["创意"],
    },
    {
        "name": "文森特·梵高 (Van Gogh)",
        "birthday": "1853-03-30", "birthtime": "11:00",
        "lat": 51.4703, "lng": 4.6611, "utc_offset_hours": 0.0,
        "expected_rel": {
            "empathetic_self": (">", 5.0, "深切共情"),
            "idealistic_practical": (">", 5.0, "极度理想主义"),
            "resilient_fragile": ("<", 5.0, "精神脆弱敏感"),
            "steady_restless": ("<", 5.0, "情绪躁动起伏"),
        },
        "expected_extra_high": ["创意"],
    },
    {
        "name": "芙烈达·卡罗 (Frida Kahlo)",
        "birthday": "1907-07-06", "birthtime": "08:30",
        "lat": 19.3500, "lng": -99.1617, "utc_offset_hours": -6.0,
        "expected_rel": {
            "passionate_calm": (">", 5.0, "炽热浓烈"),
            "resilient_fragile": (">", 5.0, "伤痛中极度坚韧"),
            "independent_dependent": (">", 5.0, "独立叛逆"),
        },
        "expected_extra_high": ["创意"],
    },
    {
        "name": "弗朗茨·卡夫卡 (Kafka)",
        "birthday": "1883-07-03", "birthtime": "07:00",
        "lat": 50.0755, "lng": 14.4378, "utc_offset_hours": 1.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "极度内向"),
            "resilient_fragile": ("<", 5.0, "敏感焦虑脆弱"),
            "detailed_bigpicture": (">", 5.0, "幽微细致"),
        },
        "expected_extra_high": ["阴暗", "创意"],
    },
    {
        "name": "奥普拉·温弗瑞 (Oprah)",
        "birthday": "1954-01-29", "birthtime": "04:30",
        "lat": 33.0576, "lng": -89.5876, "utc_offset_hours": -6.0,
        "expected_rel": {
            "extrovert_introvert": (">", 5.0, "外向社交"),
            "empathetic_self": (">", 5.0, "强共情倾听"),
            "ambitious_indifferent": (">", 5.0, "强进取"),
        },
        "expected_extra_high": ["表达", "富贵"],
    },
    {
        "name": "比尔·盖茨 (Bill Gates)",
        "birthday": "1955-10-28", "birthtime": "22:00",
        "lat": 47.6062, "lng": -122.3321, "utc_offset_hours": -8.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "商业进取"),
            "versatile_focused": ("<", 5.0, "高度专注"),
            "detailed_bigpicture": ("<", 5.0, "宏观系统"),
        },
        "expected_extra_high": ["富贵"],
    },
    {
        "name": "沃伦·巴菲特 (Warren Buffett)",
        "birthday": "1930-08-30", "birthtime": "15:00",
        "lat": 41.2565, "lng": -95.9345, "utc_offset_hours": -6.0,
        "expected_rel": {
            "adventurous_cautious": ("<", 5.0, "极度稳健价值投资"),
            "idealistic_practical": ("<", 5.0, "务实实用"),
            "steady_restless": (">", 5.0, "极度沉稳"),
            "disciplined_spontaneous": (">", 5.0, "长期自律"),
        },
        "expected_extra_high": ["富贵"],
    },
    {
        "name": "马克·扎克伯格 (Zuckerberg)",
        "birthday": "1984-05-14", "birthtime": "14:39",
        "lat": 41.0340, "lng": -73.7629, "utc_offset_hours": -5.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "偏内向极客"),
            "ambitious_indifferent": (">", 5.0, "强进取"),
            "intuitive_rational": ("<", 5.0, "理性逻辑"),
        },
        "expected_extra_high": ["富贵"],
    },
    {
        "name": "迈克尔·杰克逊 (Michael Jackson)",
        "birthday": "1958-08-29", "birthtime": "19:33",
        "lat": 41.5934, "lng": -87.3464, "utc_offset_hours": -6.0,
        "expected_rel": {
            "empathetic_self": (">", 5.0, "高度共情"),
            "idealistic_practical": (">", 5.0, "童真理想"),
            "resilient_fragile": ("<", 5.0, "内心敏感脆弱"),
        },
        "expected_extra_high": ["创意", "魅力"],
    },
    {
        "name": "麦当娜 (Madonna)",
        "birthday": "1958-08-16", "birthtime": "07:05",
        "lat": 43.5945, "lng": -83.8889, "utc_offset_hours": -5.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "极强野心"),
            "proactive_laidback": (">", 5.0, "主导掌控"),
            "independent_dependent": (">", 5.0, "极度独立"),
            "resilient_fragile": (">", 5.0, "强韧耐打"),
        },
        "expected_extra_high": ["魅力"],
    },
    {
        "name": "Lady Gaga",
        "birthday": "1986-03-28", "birthtime": "09:53",
        "lat": 40.7128, "lng": -74.0060, "utc_offset_hours": -5.0,
        "expected_rel": {
            "passionate_calm": (">", 5.0, "热烈戏剧感"),
            "innovative_conservative": (">", 5.0, "前卫创新"),
            "extrovert_introvert": (">", 5.0, "外放张扬"),
        },
        "expected_extra_high": ["创意", "表达"],
    },
    {
        "name": "C罗 (Cristiano Ronaldo)",
        "birthday": "1985-02-05", "birthtime": "05:25",
        "lat": 32.6669, "lng": -16.9241, "utc_offset_hours": 0.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "好胜进取"),
            "disciplined_spontaneous": (">", 5.0, "极致自律"),
            "resilient_fragile": (">", 5.0, "强韧抗压"),
            "proactive_laidback": (">", 5.0, "主动出击"),
        },
        "expected_extra_high": ["富贵"],
    },
    {
        "name": "迈克尔·乔丹 (Michael Jordan)",
        "birthday": "1963-02-17", "birthtime": "13:40",
        "lat": 40.6782, "lng": -73.9442, "utc_offset_hours": -5.0,
        "expected_rel": {
            "ambitious_indifferent": (">", 5.0, "极强求胜进取"),
            "proactive_laidback": (">", 5.0, "主导比赛"),
            "resilient_fragile": (">", 5.0, "关键时刻坚韧"),
        },
        "expected_extra_high": ["富贵"],
    },
    {
        "name": "李小龙 (Bruce Lee)",
        "birthday": "1940-11-27", "birthtime": "07:12",
        "lat": 37.7749, "lng": -122.4194, "utc_offset_hours": -8.0,
        "expected_rel": {
            "proactive_laidback": (">", 5.0, "雷厉主动"),
            "ambitious_indifferent": (">", 5.0, "极强进取"),
            "resilient_fragile": (">", 5.0, "意志坚韧"),
            "passionate_calm": (">", 5.0, "武道炽热"),
        },
        "expected_extra_high": ["坦率", "魅力"],
    },
    {
        "name": "圣雄甘地 (Mahatma Gandhi)",
        "birthday": "1869-10-02", "birthtime": "07:12",
        "lat": 21.6417, "lng": 69.6293, "utc_offset_hours": 5.5,
        "expected_rel": {
            "empathetic_self": (">", 5.0, "大爱共情"),
            "idealistic_practical": (">", 5.0, "道德理想"),
            "resilient_fragile": (">", 5.0, "非暴力坚韧"),
            "inclusive_rigid": (">", 5.0, "包容非暴力"),
        },
        "expected_extra_high": ["灵性"],
    },
    {
        "name": "玛丽·居里 (Marie Curie)",
        "birthday": "1867-11-07", "birthtime": "12:00",
        "lat": 52.2297, "lng": 21.0122, "utc_offset_hours": 1.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "沉静内向"),
            "resilient_fragile": (">", 5.0, "科研坚韧"),
            "versatile_focused": ("<", 5.0, "极度专注"),
            "intuitive_rational": ("<", 5.0, "实验理性"),
        },
        "expected_extra_high": ["先知"],
    },
    {
        "name": "阿加莎·克里斯蒂 (Agatha Christie)",
        "birthday": "1890-09-15", "birthtime": "04:00",
        "lat": 50.4619, "lng": -3.5253, "utc_offset_hours": 0.0,
        "expected_rel": {
            "extrovert_introvert": ("<", 5.0, "低调内向"),
            "detailed_bigpicture": (">", 5.0, "推理细节控"),
        },
        "expected_extra_high": ["创意", "表达"],
    },
    {
        "name": "欧内斯特·海明威 (Hemingway)",
        "birthday": "1899-07-21", "birthtime": "08:00",
        "lat": 41.8850, "lng": -87.7845, "utc_offset_hours": -6.0,
        "expected_rel": {
            "proactive_laidback": (">", 5.0, "硬汉主动"),
            "passionate_calm": (">", 5.0, "生命热情"),
            "adventurous_cautious": (">", 5.0, "战地冒险"),
        },
        "expected_extra_high": ["坦率", "表达"],
    },
    {
        "name": "斯蒂芬·霍金 (Stephen Hawking)",
        "birthday": "1942-01-08", "birthtime": "09:00",
        "lat": 51.7520, "lng": -1.2577, "utc_offset_hours": 0.0,
        "expected_rel": {
            "resilient_fragile": (">", 5.0, "超越肉体极限的坚韧"),
            "detailed_bigpicture": ("<", 5.0, "宇宙宏观视野"),
            "intuitive_rational": ("<", 5.0, "理论物理理性"),
        },
        "expected_extra_high": ["幽默", "先知"],
    },
]


def run_benchmark(version="2.0", verbose_cases=False):
    client = app.test_client()
    total_rel = 0
    hit_rel = 0
    total_ext = 0
    hit_ext_65 = 0
    hit_ext_75 = 0
    dim_stats = {}
    misses = []

    for case in BENCHMARK_CASES:
        with contextlib.redirect_stdout(io.StringIO()):
            resp = client.post("/generate_chart", json={
                "birthday": case["birthday"],
                "birthtime": case["birthtime"],
                "lat": case["lat"],
                "lng": case["lng"],
                "utc_offset_hours": case["utc_offset_hours"],
                "house_system": "P",
                "personality_version": version,
            })
        data = resp.get_json()
        pers = data["personality"]
        rel = pers["relative_traits"]
        ext = pers["extra_traits"]

        if verbose_cases:
            print(f"\n[{case['name']}] (v{version})")
        for k, (op, thresh, desc) in case["expected_rel"].items():
            total_rel += 1
            val = rel[k]["score"]
            lbl = rel[k]["label"]
            ok = (val > thresh) if op == ">" else (val < thresh)
            dim_stats.setdefault(k, [0, 0])
            dim_stats[k][1] += 1
            if ok:
                hit_rel += 1
                dim_stats[k][0] += 1
            else:
                misses.append((case["name"], k, val, lbl, f"预期{op}{thresh} ({desc})"))
            if verbose_cases:
                mark = "OK" if ok else "MISS"
                print(f"  [{mark:4s}] {k:24s}: {val:5.2f} ({lbl}) | 预期: {desc}")

        for ek in case["expected_extra_high"]:
            total_ext += 1
            val = ext.get(ek, 0.0)
            if val >= 6.5:
                hit_ext_65 += 1
            if val >= 7.5:
                hit_ext_75 += 1
            if verbose_cases:
                mark = "HIGH" if val >= 7.5 else ("NEAR" if val >= 6.5 else "LOW")
                print(f"  [{mark:4s}] 额外-{ek:4s}: {val:5.2f}")

    print("\n" + "=" * 64)
    print(f"版本 v{version} 大样本总结 ({len(BENCHMARK_CASES)} 位人物, {total_rel} 条相对维 + {total_ext} 条额外标签):")
    print(f"  16维方向准确率: {hit_rel}/{total_rel} ({hit_rel/total_rel*100:.1f}%)")
    print(f"  预期高分额外标签 >=6.5 召回率: {hit_ext_65}/{total_ext} ({hit_ext_65/total_ext*100:.1f}%)")
    print(f"  预期高分额外标签 >=7.5 召回率: {hit_ext_75}/{total_ext} ({hit_ext_75/total_ext*100:.1f}%)")
    print("\n各维度命中率明细:")
    for k in sorted(dim_stats.keys()):
        h, t = dim_stats[k]
        print(f"  {k:24s}: {h:2d}/{t:2d} ({h/t*100:5.1f}%)")
    return hit_rel / total_rel, hit_ext_75 / total_ext


if __name__ == "__main__":
    run_benchmark("1.0", verbose_cases=False)
    run_benchmark("2.0", verbose_cases=False)
