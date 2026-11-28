import io
import contextlib
import unittest
from app import app
from personality import calculate_personality
from personality_v2 import ChartContext, score_lucky


def _make_chart(
    signs=None,
    houses=None,
    retro=None,
    aspects=None,
    house_rulers=None,
):
    signs = signs or {}
    houses = houses or {}
    retro = set(retro or [])
    aspects = aspects or []
    house_rulers = house_rulers or {}

    default_sign = "白羊座"
    default_house = "1宫"

    main = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]
    planet_info = [
        [b, f"{signs.get(b, default_sign)}♈10º00′", houses.get(b, default_house), "Px逆行" if b in retro else ""]
        for b in main
    ]
    for ax, ax_h in [("Asc", "1宫"), ("Des", "7宫"), ("Mc", "10宫"), ("Ic", "4宫")]:
        planet_info.append([ax, f"{signs.get(ax, signs.get('Ascendant', default_sign))}♈05º00′", houses.get(ax, ax_h), ""])

    asteroids = ["Ceres", "Pallas", "Juno", "Vesta", "Chiron", "North_node", "South_node", "Lilith", "Fortune", "Vertex", "East_point"]
    asteroid_info = [
        [b, f"{signs.get(b, default_sign)}♈15º00′", houses.get(b, default_house), ""]
        for b in asteroids
    ]

    house_table = []
    for i in range(1, 13):
        h_name = f"{i}宫"
        r_cn = house_rulers.get(h_name, ("火星", f"{signs.get('Mars', default_sign)} {houses.get('Mars', '1宫')}"))
        house_table.append({
            "house": h_name,
            "cusp": f"{signs.get(f'H{i}', signs.get('Ascendant', default_sign) if i == 1 else default_sign)}♈00º00′",
            "ruler": r_cn[0],
            "fly_to": r_cn[1],
        })

    return planet_info, asteroid_info, house_table, aspects


class TestPersonalityUpgrade(unittest.TestCase):
    def test_v2_bounds_and_structure(self):
        p, a, h, asp = _make_chart()
        with contextlib.redirect_stdout(io.StringIO()):
            res_v2 = calculate_personality(p, a, h, asp, version="2.0")
            res_v1 = calculate_personality(p, a, h, asp, version="1.0")

        self.assertEqual(len(res_v2["relative_traits"]), 16)
        self.assertEqual(set(res_v1["relative_traits"].keys()), set(res_v2["relative_traits"].keys()))
        for k, v in res_v2["relative_traits"].items():
            self.assertGreaterEqual(v["score"], 0.0, k)
            self.assertLessEqual(v["score"], 10.0, k)
            self.assertIn(v["label"], ["外向", "内向", "热情", "冷静", "共情", "自我", "进取", "淡泊",
                                        "主动", "随和", "包容", "刚性", "直觉", "理性", "沉稳", "躁动",
                                        "冒险", "稳健", "理想", "实用", "坚韧", "脆弱", "创新", "守旧",
                                        "自律", "随性", "细致", "宏观", "独立", "依赖", "多变", "专注"])

        for k in ["幽默", "表达", "创意", "好奇", "魅力", "灵性", "先知", "坦率", "信赖", "忠义", "富贵", "幸运", "阴暗", "加1"]:
            self.assertIn(k, res_v2["extra_traits"])
            self.assertGreaterEqual(res_v2["extra_traits"][k], 0.0)
            self.assertLessEqual(res_v2["extra_traits"][k], 10.0)

        self.assertEqual(res_v2["extra_traits"]["加1"], 0.0)
        for dormant in ("坚持", "适应", "果断", "负责"):
            self.assertEqual(res_v2["extra_traits"][dormant], 3.0)

    def test_orb_and_ascendant_aspect_sensitivity(self):
        # 紧合上升(0.2度, 入相) vs 宽合上升(2.8度, 出相)
        p1, a1, h1, _ = _make_chart(
            aspects=[{"aspect": "Jupiter 合相 Ascendant", "direction": "入相", "orb": 0.2}]
        )
        p2, a2, h2, _ = _make_chart(
            aspects=[{"aspect": "Jupiter 合相 Ascendant", "direction": "出相", "orb": 2.8}]
        )
        with contextlib.redirect_stdout(io.StringIO()):
            s_tight = score_lucky(ChartContext(p1, a1, h1, [{"aspect": "Jupiter 合相 Ascendant", "direction": "入相", "orb": 0.2}]))
            s_wide = score_lucky(ChartContext(p2, a2, h2, [{"aspect": "Jupiter 合相 Ascendant", "direction": "出相", "orb": 2.8}]))
        self.assertGreater(s_tight, s_wide)

    def test_semantic_contrasts(self):
        # 1. 热情 vs 冷静(情感淡漠)
        warm_chart = _make_chart(
            signs={"Moon": "狮子座", "Venus": "白羊座", "Ascendant": "狮子座"},
            houses={"Moon": "5宫", "Venus": "1宫"},
            aspects=[{"aspect": "Venus 合相 Mars", "direction": "入相", "orb": 0.5}],
        )
        cold_chart = _make_chart(
            signs={"Moon": "水瓶座", "Venus": "摩羯座", "Ascendant": "摩羯座"},
            houses={"Moon": "12宫", "Venus": "6宫"},
            aspects=[
                {"aspect": "Moon 合相 Saturn", "direction": "入相", "orb": 0.5},
                {"aspect": "Venus 四分相 Uranus", "direction": "入相", "orb": 0.8},
            ],
        )
        with contextlib.redirect_stdout(io.StringIO()):
            r_warm = calculate_personality(*warm_chart, version="2.0")
            r_cold = calculate_personality(*cold_chart, version="2.0")
        self.assertGreater(r_warm["relative_traits"]["passionate_calm"]["score"], 7.0)
        self.assertEqual(r_warm["relative_traits"]["passionate_calm"]["label"], "热情")
        self.assertLess(r_cold["relative_traits"]["passionate_calm"]["score"], 3.0)
        self.assertEqual(r_cold["relative_traits"]["passionate_calm"]["label"], "冷静")

        # 2. 信赖(轻信好骗) vs 多疑防备
        gullible = _make_chart(
            signs={"Moon": "双鱼座", "Mercury": "双鱼座", "Venus": "巨蟹座", "Sun": "双鱼座"},
            houses={"Moon": "7宫", "Mercury": "12宫"},
            aspects=[
                {"aspect": "Mercury 合相 Neptune", "direction": "入相", "orb": 0.4},
                {"aspect": "Moon 合相 Neptune", "direction": "入相", "orb": 0.6},
            ],
        )
        skeptic = _make_chart(
            signs={"Moon": "天蝎座", "Mercury": "摩羯座", "Sun": "天蝎座"},
            houses={"Saturn": "1宫", "Pluto": "3宫"},
            aspects=[
                {"aspect": "Mercury 合相 Saturn", "direction": "入相", "orb": 0.5},
                {"aspect": "Moon 四分相 Pluto", "direction": "入相", "orb": 0.5},
            ],
        )
        with contextlib.redirect_stdout(io.StringIO()):
            r_gul = calculate_personality(*gullible, version="2.0")
            r_skp = calculate_personality(*skeptic, version="2.0")
        self.assertGreaterEqual(r_gul["extra_traits"]["信赖"], 7.5)
        self.assertLess(r_skp["extra_traits"]["信赖"], 3.5)

        # 3. 灵性 vs 先知
        spiritual = _make_chart(
            signs={"Sun": "双鱼座", "Moon": "双鱼座", "Mercury": "双鱼座", "Neptune": "双鱼座"},
            houses={"Sun": "12宫", "Moon": "12宫", "Neptune": "12宫", "North_node": "12宫"},
            aspects=[
                {"aspect": "Mercury 合相 Neptune", "direction": "入相", "orb": 0.4},
                {"aspect": "Moon 三分相 Neptune", "direction": "入相", "orb": 0.5},
                {"aspect": "Jupiter 合相 Neptune", "direction": "入相", "orb": 0.7},
            ],
        )
        prophet = _make_chart(
            signs={"Mercury": "处女座", "Sun": "水瓶座", "Moon": "水瓶座"},
            houses={"Mercury": "9宫", "Sun": "11宫", "Uranus": "9宫"},
            aspects=[
                {"aspect": "Mercury 三分相 Uranus", "direction": "入相", "orb": 0.3},
                {"aspect": "Mercury 合相 Saturn", "direction": "入相", "orb": 0.5},
                {"aspect": "Mercury 六分相 Pluto", "direction": "入相", "orb": 0.6},
            ],
            house_rulers={"9宫": ("水星", "处女座 9宫")},
        )
        with contextlib.redirect_stdout(io.StringIO()):
            r_sp = calculate_personality(*spiritual, version="2.0")
            r_pr = calculate_personality(*prophet, version="2.0")
        self.assertGreaterEqual(r_sp["extra_traits"]["灵性"], 7.5)
        self.assertGreaterEqual(r_pr["extra_traits"]["先知"], 7.5)

    def test_fortune_day_vs_night(self):
        import swisseph as swe
        from app import calculate_fortune
        lat, lng = 36.0994, 114.3289
        # 正午 12:35 (UTC 04:35) -> 白天公式: asc + moon - sun
        jd_day = swe.julday(2002, 6, 5, 4 + 35 / 60.0)
        # 午夜 00:35 (UTC 前一日 16:35) -> 夜晚公式: asc + sun - moon
        jd_night = swe.julday(2002, 6, 4, 16 + 35 / 60.0)
        with contextlib.redirect_stdout(io.StringIO()):
            f_day = calculate_fortune(74.36, 10.0, 100.0, jd_day, lat, lng, 8)
            f_night = calculate_fortune(73.88, 10.0, 100.0, jd_night, lat, lng, 8)
        self.assertAlmostEqual(f_day, (100.0 + 10.0 - 74.36) % 360, places=4)
        self.assertAlmostEqual(f_night, (100.0 + 73.88 - 10.0) % 360, places=4)

    def test_flask_endpoints_v1_and_v2(self):
        client = app.test_client()
        for ver in ("1.0", "2.0"):
            with contextlib.redirect_stdout(io.StringIO()):
                resp = client.post("/generate_chart", json={
                    "birthday": "2002-06-05",
                    "birthtime": "00:35",
                    "location": "Anyang, China",
                    "house_system": "P",
                    "personality_version": ver,
                })
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertEqual(data["personality_version"], ver)
            self.assertIn("relative_traits", data["personality"])
            self.assertIn("extra_traits", data["personality"])


if __name__ == "__main__":
    unittest.main()
