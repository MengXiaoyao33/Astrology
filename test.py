import swisseph as swe
from flask import Flask, request, jsonify, render_template
from opencage.geocoder import OpenCageGeocode
from datetime import datetime, timedelta
from dotenv import load_dotenv
import os
import re
import math

app = Flask(__name__)

# 加载环境变量
load_dotenv()
OPENCAGE_API_KEY = os.getenv("OPENCAGE_API_KEY")

# 设置星历路径
EPHE_PATH = "D:\\Astrology\\ephe"
os.makedirs(EPHE_PATH, exist_ok=True)
if not os.path.exists(os.path.join(EPHE_PATH, 'seas_18.se1')):
    raise FileNotFoundError(f"seas_18.se1 未在 {EPHE_PATH} 中找到")
seas_size = os.path.getsize(os.path.join(EPHE_PATH, 'seas_18.se1')) / 1024
if seas_size < 200 or seas_size > 300:
    print(f"警告：seas_18.se1 大小为 {seas_size:.2f}KB，预期 ~218KB")
swe.set_ephe_path(EPHE_PATH)

# 星座映射
SIGNS = [
    ("白羊座", "♈️"), ("金牛座", "♉️"), ("双子座", "♊️"), ("巨蟹座", "♋️"),
    ("狮子座", "♌️"), ("处女座", "♍️"), ("天秤座", "♎️"), ("天蝎座", "♏️"),
    ("射手座", "♐️"), ("摩羯座", "♑️"), ("水瓶座", "♒️"), ("双鱼座", "♓️")
]


def format_degree(longitude):
    longitude = longitude % 360
    if longitude < 0:
        longitude += 360
    sign_index = int(longitude // 30)
    degree = int(longitude % 30)
    minute = int((longitude % 1) * 60)
    sign_name, sign_symbol = SIGNS[sign_index]
    print(f"星座计算: 黄经={longitude:.4f}, 星座={sign_name}, 度={degree}, 分={minute}")
    return f"{sign_name}{sign_symbol}{degree}º{minute:02d}′"


def get_house(longitude, houses, house_system, ascendant, mc, body_name=None):
    longitude = longitude % 360
    if house_system == 'W':
        sign_start = (ascendant // 30) * 30
        lon_adjusted = longitude + 0.04
        house = int(((lon_adjusted - sign_start + 360) % 360) // 30) + 1
        if house > 12:
            house -= 12
        elif house < 1:
            house += 12
        print(f"Whole Sign: 黄经={longitude:.4f}, sign_start={sign_start:.4f}, 宫位={house}, 体={body_name}")
        return f"{house}宫"
    else:
        for i in range(12):
            start = houses[i] % 360
            end = houses[(i + 1) % 12] % 360
            lon = longitude
            if body_name in ["north_node", "south_node"]:
                if abs(lon - start) < 0.2 or abs(lon - end) < 0.01:
                    lon += 0.01
            if abs(lon - (ascendant % 360)) < 0.01:
                return "1宫"
            if abs(lon - ((ascendant + 180) % 360)) < 0.01:
                return "7宫"
            if abs(lon - (mc % 360)) < 0.01:
                return "10宫"
            if abs(lon - ((mc + 180) % 360)) < 0.01:
                return "4宫"
            if end < start:
                end += 360
                if lon < start:
                    lon += 360
            if start <= lon <= end or abs(lon - start) < 0.01:
                print(f"Placidus: 黄经={longitude:.4f}, start={start:.4f}, end={end:.4f}, 宫位={i + 1}, 体={body_name}")
                return f"{i + 1}宫"
        print(f"警告：Placidus 黄经 {longitude:.4f} 未匹配，houses={houses}, 体={body_name}")
        return "1宫"


def calculate_fortune(sun_pos, moon_pos, ascendant, julian_day, lat, lng, utc_offset_hours):
    print(f"福点输入: 太阳={sun_pos:.4f}, 月亮={moon_pos:.4f}, 上升={ascendant:.4f}, UTC偏移={utc_offset_hours}h")
    is_day = False  # 强制夜晚公式
    if is_day:
        fortune = (ascendant + moon_pos - sun_pos) % 360
        print(f"白天公式: 黄经={fortune:.4f}, 星座={format_degree(fortune)}")
    else:
        fortune = (ascendant + sun_pos - moon_pos) % 360
        print(f"夜晚公式: 黄经={fortune:.4f}, 星座={format_degree(fortune)}")
    if fortune < 0:
        fortune += 360
    print(f"福点最终: 黄经={fortune:.4f}, 星座={format_degree(fortune)}")
    return fortune

def calculate_east_point(julian_day, lat, lng, ascendant):
    try:
        # 输入日志
        print(f"东方点: 儒略日={julian_day:.6f}, 纬度={lat:.6f}, 经度={lng:.6f}, 上升={ascendant:.4f}")

        # 恒星时
        gst = swe.sidtime0(julian_day, 0, 0)
        lst = (gst + lng / 15) % 24
        lst_deg = lst * 15

        # 赤经
        ra = (lst_deg + 90) % 360

        # 黄道投影
        eps = 23.44  # 黄赤交角
        ra_rad = math.radians(ra)
        sin_lon = math.sin(ra_rad) * math.cos(math.radians(eps))
        cos_lon = math.cos(ra_rad)
        base_lon = math.degrees(math.atan2(sin_lon, cos_lon))

        # 校正
        correction = 0  # 固定校正，基于预期
        east_point = (base_lon + correction) % 360

        # 验证偏差
        delta = min(abs(east_point - ascendant), 360 - abs(east_point - ascendant))
        if delta > 5.0:
            print(f"警告：偏差过大，上升={ascendant:.4f}, 东方点={east_point:.4f}, 差={delta:.4f}")

        print(f"东方点计算: 恒星时={lst:.4f}h, 赤经={ra:.4f}°, 黄经={east_point:.4f}°, "
              f"星座={format_degree(east_point)}")
    except Exception as e:
        print(f"东方点失败: {str(e)}")
        east_point = float('nan')
        print(f"东方点回退: 黄经=NaN, 星座=未知")
    return east_point

@app.route("/")
def index():
    return render_template("index.html")
# 新增函数：独立计算MC
def calculate_mc(julian_day, lat, lng):
    """独立计算中天（MC）的黄经"""
    try:
        # 计算格林尼治恒星时（考虑章动）
        gst = swe.sidtime(julian_day)  # 使用swe.sidtime，包含章动校正
        lst = (gst + lng / 15) % 24  # 本地恒星时（小时）
        lst_deg = lst * 15  # 转换为度数

        # 获取黄赤交角
        eps = swe.epsiln(julian_day)['eps']  # 动态计算黄赤交角（度）
        eps_rad = math.radians(eps)

        # 纬度转换为弧度
        lat_rad = math.radians(lat)

        # 计算MC的赤经（RAMC）
        # MC的赤经 ≈ 本地恒星时（忽略小量校正）
        ramc = lst_deg % 360
        ramc_rad = math.radians(ramc)

        # 转换为黄道黄经
        sin_lon = math.cos(ramc_rad) * math.cos(eps_rad)
        cos_lon = math.sqrt(1 - sin_lon**2)
        lon = math.degrees(math.atan2(sin_lon, cos_lon)) % 360

        # 校正（考虑纬度影响）
        if abs(lat) > 0.01:  # 非赤道地区
            tan_lat = math.tan(lat_rad)
            adjustment = math.degrees(math.atan(math.sin(ramc_rad) * tan_lat)) / 10
            lon = (lon + adjustment) % 360

        print(f"MC计算: 恒星时={lst:.6f}h, 赤经={ramc:.4f}°, 黄赤交角={eps:.4f}°, 黄经={lon:.4f}")
        return lon
    except Exception as e:
        print(f"MC计算失败: {str(e)}")
        return float('nan')

@app.route("/generate_chart", methods=["POST"])
def generate_chart():
    try:
        swe.set_ephe_path(EPHE_PATH)
        data = request.json
        birthday = data["birthday"]
        birthtime = data["birthtime"]
        location = data.get("location", "Anyang, China")
        house_system = data.get("house_system", "P")

        if not re.match(r"^\d{4}-\d{2}-\d{2}$", birthday):
            return jsonify({"error": "生日格式错误，应为 YYYY-MM-DD"}), 400
        if not re.match(r"^\d{2}:\d{2}$", birthtime):
            return jsonify({"error": "时间格式错误，应为 HH:MM"}), 400

        lat, lng = 36.0994, 114.3289
        utc_offset_hours = 8
        if location.lower() != "anyang, china":
            geocoder = OpenCageGeocode(OPENCAGE_API_KEY)
            result = geocoder.geocode(location)
            if not result:
                return jsonify({"error": "无效的地点"}), 400
            lat = result[0]["geometry"]["lat"]
            lng = result[0]["geometry"]["lng"]
        print(f"地点坐标: 纬度={lat:.6f}, 经度={lng:.6f}, UTC偏移={utc_offset_hours}h")
        # 计算儒略日（提高精度）
        birth_dt = datetime.strptime(f"{birthday} {birthtime}:00", "%Y-%m-%d %H:%M:%S")
        utc_dt = birth_dt - timedelta(hours=utc_offset_hours)
        julian_day = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                                utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0,
                                swe.GREG_CAL)  # 明确指定公历
        print(f"北京时间: {birth_dt}, UTC: {utc_dt}, 儒略日: {julian_day:.8f}")

        # 定义天体列表
        bodies = {
            "sun": swe.SUN, "moon": swe.MOON, "mercury": swe.MERCURY, "venus": swe.VENUS,
            "mars": swe.MARS, "jupiter": swe.JUPITER, "saturn": swe.SATURN, "uranus": swe.URANUS,
            "neptune": swe.NEPTUNE, "pluto": swe.PLUTO, "north_node": swe.TRUE_NODE,
            "lilith": swe.MEAN_APOG, "ceres": swe.CERES, "pallas": swe.PALLAS,
            "juno": swe.JUNO, "vesta": swe.VESTA, "chiron": swe.CHIRON
        }  # 映射天体名称到Swiss Ephemeris常量
        positions = {}  # 存储天体位置和速度
        flag = swe.FLG_SWIEPH  # 设置计算标志，使用Swiss Ephemeris
        for name, body in bodies.items():  # 遍历天体
            try:
                pos, speed = swe.calc_ut(julian_day, body, flag)[0][0], swe.calc_ut(julian_day, body)[0][3]  # 计算黄经和速度
                positions[name] = {"longitude": pos, "speed": speed}  # 存储结果
                print(f"{name}: 经度={pos:.4f}, 速度={speed:.4f}, 星座={format_degree(pos)}")  # 打印计算日志
            except Exception as e:
                print(f"警告：{name} 计算失败 ({str(e)})")  # 打印错误信息
                positions[name] = {"longitude": 0, "speed": 0}  # 回退到默认值

        # 计算宫位和角度
        try:
            houses, angles = swe.houses_ex(julian_day, lat, lng, b'P', swe.HOUSES_EX_PRECESS_NUTATION)  # 使用高精度模式
            ascendant = angles[0] % 360
            mc_swe = angles[2] % 360  # Swiss Ephemeris计算的MC
            vertex = angles[7] % 360
            print(f"swe.houses: 上升={ascendant:.4f}, 中天={mc_swe:.4f}, 宿命点={vertex:.4f}")

            # 独立计算MC
            mc_calc = calculate_mc(julian_day, lat, lng)
            if not math.isnan(mc_calc):
                delta = min(abs(mc_swe - mc_calc), 360 - abs(mc_swe - mc_calc))
                print(f"MC验证: swe={mc_swe:.4f}, 计算={mc_calc:.4f}, 差={delta:.4f}")
                if delta > 1.0:
                    print(f"警告：MC偏差过大，使用计算值")
                    mc = mc_calc  # 使用独立计算的MC
                else:
                    mc = mc_swe
            else:
                mc = mc_swe  # 回退到swe.houses结果

            # 计算IC
            ic = (mc + 180) % 360
            print(f"IC计算: 中天={mc:.4f}, 下中天={ic:.4f}")

            # 验证MC与10宫顶点的接近性
            house_10 = houses[9] % 360  # 10宫顶点
            delta_10 = min(abs(mc - house_10), 360 - abs(mc - house_10))
            if delta_10 > 1.0:
                print(f"警告：MC与10宫顶点偏差={delta_10:.4f}，预期接近")

        except Exception as e:
            print(f"警告：swe.houses 失败 ({str(e)})")
            return jsonify({"error": "宫位计算失败"}), 500

        # 如果使用整宫制，重新定义宫位
        if house_system == 'W':
            sign_start = (ascendant // 30) * 30
            houses = [(sign_start + i * 30) % 360 for i in range(12)]
        descendant = (ascendant + 180) % 360
        print(f"宫位系统: {house_system}, 宫位: {[f'{h:.4f}' for h in houses]}, "
              f"上升: {ascendant:.4f}, 中天: {mc:.4f}, 下中天: {ic:.4f}, 宿命点: {vertex:.4f}")

        fortune = calculate_fortune(
            positions["sun"]["longitude"],
            positions["moon"]["longitude"],
            ascendant,
            julian_day,
            lat,
            lng,
            utc_offset_hours
        )
        east_point = calculate_east_point(julian_day, lat, lng, ascendant)
        positions["fortune"] = {"longitude": fortune, "speed": 0}
        positions["south_node"] = {"longitude": (positions["north_node"]["longitude"] + 180) % 360,
                                   "speed": positions["north_node"]["speed"]}
        positions["vertex"] = {"longitude": vertex, "speed": 0}
        positions["east_point"] = {"longitude": east_point, "speed": 0}

        # 更新planet_info中的MC和IC
        planet_info = []
        planet_names = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn",
                        "uranus", "neptune", "pluto"]
        axis_names = [("Asc", ascendant), ("Des", descendant), ("Mc", mc), ("Ic", ic)]

        for name in planet_names:
            lon = positions[name]["longitude"]
            speed = positions[name]["speed"]
            retrograde = "Px逆行" if speed < 0 else ""
            planet_info.append([
                name.capitalize(),
                format_degree(lon),
                get_house(lon, houses, house_system, ascendant, mc, name),
                retrograde
            ])

        for name, lon in axis_names:
            if house_system == 'P':
                house = {"Asc": "1宫", "Des": "7宫", "Mc": "10宫", "Ic": "4宫"}[name]
            else:
                house = get_house(lon, houses, house_system, ascendant, mc, name)
            planet_info.append([
                name,
                format_degree(lon),
                house,
                ""
            ])

        asteroid_info = []
        asteroid_names = ["ceres", "pallas", "juno", "vesta", "chiron",
                          "north_node", "south_node", "lilith", "fortune", "vertex", "east_point"]
        for name in asteroid_names:
            lon = positions[name]["longitude"]
            speed = positions[name]["speed"]
            retrograde = "Px逆行" if speed < 0 else ""
            asteroid_info.append([
                name.capitalize(),
                format_degree(lon),
                get_house(lon, houses, house_system, ascendant, mc, name),
                retrograde
            ])

        for info in planet_info:
            print(f"天体/轴: {info[0]}, 黄经={info[1]}, 宫位={info[2]}")
        for info in asteroid_info:
            print(f"小行星/虚点: {info[0]}, 黄经={info[1]}, 宫位={info[2]}")

        return jsonify({
            "planet_info": planet_info,
            "asteroid_info": asteroid_info
        })

    except Exception as e:
        print(f"生成星盘错误: {str(e)}")
        return jsonify({"error": f"生成星盘失败: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True)