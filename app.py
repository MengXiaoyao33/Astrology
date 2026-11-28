# 导入所需的Python库
import swisseph as swe  # 导入Swiss Ephemeris库，用于天文计算（如行星位置、宫位等）
from flask import Flask, request, jsonify, render_template  # 导入Flask相关模块，用于创建Web应用
from opencage.geocoder import OpenCageGeocode  # 导入OpenCage Geocoder库，用于地理位置转换
from datetime import datetime, timedelta  # 导入日期时间模块，用于处理时间相关操作
from dotenv import load_dotenv  # 导入dotenv模块，用于加载环境变量
import os  # 导入os模块，用于文件和路径操作
import re  # 导入正则表达式模块，用于验证输入格式
import math  # 导入math模块，用于数学计算（如三角函数）
import json
from personality import calculate_personality  # 导入性格分析模块


# 创建Flask应用实例
app = Flask(__name__, static_folder='static')

# 加载环境变量
load_dotenv()  # 从.env文件加载环境变量
OPENCAGE_API_KEY = os.getenv("OPENCAGE_API_KEY")  # 获取OpenCage API密钥，用于地理编码
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY")
CLOUDFLARE_AUTH_TOKEN = os.getenv("CLOUDFLARE_AUTH_TOKEN")
CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")


# 设置星历路径
EPHE_PATH = "ephe"  # 定义星历文件存放路径
os.makedirs(EPHE_PATH, exist_ok=True)  # 如果路径不存在，创建目录，exist_ok=True避免重复创建报错
# 检查星历文件是否存在
if not os.path.exists(os.path.join(EPHE_PATH, 'seas_18.se1')):
    raise FileNotFoundError(f"seas_18.se1 未在 {EPHE_PATH} 中找到")  # 如果星历文件缺失，抛出异常
# 检查星历文件大小
seas_size = os.path.getsize(os.path.join(EPHE_PATH, 'seas_18.se1')) / 1024  # 计算文件大小（单位：KB）
if seas_size < 200 or seas_size > 300:  # 如果文件大小不在预期范围内（约218KB）
    print(f"警告：seas_18.se1 大小为 {seas_size:.2f}KB，预期 ~218KB")  # 打印警告信息
swe.set_ephe_path(EPHE_PATH)  # 设置Swiss Ephemeris的星历路径

# 定义星座映射列表
SIGNS = [
    ("白羊座", "♈️"), ("金牛座", "♉️"), ("双子座", "♊️"), ("巨蟹座", "♋️"),
    ("狮子座", "♌️"), ("处女座", "♍️"), ("天秤座", "♎️"), ("天蝎座", "♏️"),
    ("射手座", "♐️"), ("摩羯座", "♑️"), ("水瓶座", "♒️"), ("双鱼座", "♓️")
]

# 定义格式化黄经的函数
def format_degree(longitude):
    """将黄经格式化为星座+度+分的字符串"""
    longitude = longitude % 360  # 规范化黄经到0-360度
    if longitude < 0:  # 如果黄经为负数
        longitude += 360  # 转换为正数
    sign_index = int(longitude // 30)  # 计算星座索引（每30度一个星座）
    degree = int(longitude % 30)  # 计算度数
    minute = int((longitude % 1) * 60)  # 计算分（小数部分转换为分钟）
    sign_name, sign_symbol = SIGNS[sign_index]  # 获取星座名称和符号
    print(f"星座计算: 黄经={longitude:.4f}, 星座={sign_name}, 度={degree}, 分={minute}")  # 打印计算日志
    return f"{sign_name}{sign_symbol}{degree}º{minute:02d}′"  # 返回格式化字符串，如“白羊座0º30′”

# 定义计算宫位的函数
def get_house(longitude, houses, house_system, ascendant, mc, body_name=None):
    """根据黄经和宫位系统计算天体或点的宫位"""
    longitude = longitude % 360  # 规范化黄经到0-360度
    if house_system == 'W':  # 如果使用整宫制（Whole Sign）
        sign_start = (ascendant // 30) * 30  # 计算上升点所在星座的起点
        lon_adjusted = longitude + 0.04  # 微调黄经（避免边界问题）
        house = int(((lon_adjusted - sign_start + 360) % 360) // 30) + 1  # 计算宫位编号
        if house > 12:  # 确保宫位编号在1-12之间
            house -= 12
        elif house < 1:
            house += 12
        print(f"Whole Sign: 黄经={longitude:.4f}, sign_start={sign_start:.4f}, 宫位={house}, 体={body_name}")  # 打印计算日志
        return f"{house}宫"  # 返回宫位编号
    else:  # 如果使用Placidus或其他宫位制
        for i in range(12):  # 遍历12个宫位
            start = houses[i] % 360  # 宫位起点
            end = houses[(i + 1) % 12] % 360  # 宫位终点
            lon = longitude  # 当前黄经
            # 对南北交点进行微调，避免边界问题
            if body_name in ["north_node", "south_node"]:
                if abs(lon - start) < 0.2 or abs(lon - end) < 0.01:
                    lon += 0.01
            # 检查是否接近关键点（如上升点、下降点等）
            if abs(lon - (ascendant % 360)) < 0.01:
                return "1宫"  # 如果接近上升点，返回1宫
            if abs(lon - ((ascendant + 180) % 360)) < 0.01:
                return "7宫"  # 如果接近下降点，返回7宫
            if abs(lon - (mc % 360)) < 0.01:
                return "10宫"  # 如果接近中天，返回10宫
            if abs(lon - ((mc + 180) % 360)) < 0.01:
                return "4宫"  # 如果接近下中天，返回4宫
            # 调整宫位范围以处理跨360度的情况
            if end < start:
                end += 360
                if lon < start:
                    lon += 360
            if start <= lon <= end or abs(lon - start) < 0.01:  # 如果黄经在宫位范围内
                print(f"Placidus: 黄经={longitude:.4f}, start={start:.4f}, end={end:.4f}, 宫位={i + 1}, 体={body_name}")  # 打印计算日志
                return f"{i + 1}宫"  # 返回宫位编号
        # 如果未能匹配任何宫位
        print(f"警告：Placidus 黄经 {longitude:.4f} 未匹配，houses={houses}, 体={body_name}")  # 打印警告
        return "1宫"  # 默认返回1宫

# 定义计算福点的函数
def calculate_fortune(sun_pos, moon_pos, ascendant, julian_day, lat, lng, utc_offset_hours):
    """根据太阳地平高度严格区分白天盘/夜晚盘，计算福点（Part of Fortune）"""
    print(f"福点输入: 太阳={sun_pos:.4f}, 月亮={moon_pos:.4f}, 上升={ascendant:.4f}, UTC偏移={utc_offset_hours}h")  # 打印输入日志
    try:
        sun_ecl = swe.calc_ut(julian_day, swe.SUN, swe.FLG_SWIEPH)[0]
        sun_alt = swe.azalt(
            julian_day, swe.ECL2HOR, (lng, lat, 0), 0, 0, (sun_ecl[0], sun_ecl[1], 1.0)
        )[1]
        is_day = sun_alt >= 0.0
        print(f"太阳真地平高度={sun_alt:.4f}°, 盘型={'白天盘' if is_day else '夜晚盘'}")
    except Exception as e:
        is_day = ((sun_pos - ascendant) % 360) >= 180.0
        print(f"太阳高度计算回退({e}): 盘型={'白天盘' if is_day else '夜晚盘'}")

    if is_day:  # 白天公式：Asc + Moon - Sun
        fortune = (ascendant + moon_pos - sun_pos) % 360
        print(f"白天公式: 黄经={fortune:.4f}, 星座={format_degree(fortune)}")
    else:  # 夜晚公式：Asc + Sun - Moon
        fortune = (ascendant + sun_pos - moon_pos) % 360
        print(f"夜晚公式: 黄经={fortune:.4f}, 星座={format_degree(fortune)}")
    if fortune < 0:  # 确保福点黄经为正
        fortune += 360
    print(f"福点最终: 黄经={fortune:.4f}, 星座={format_degree(fortune)}")  # 打印最终结果
    return fortune  # 返回福点黄经

# 定义计算东方点的函数
def calculate_east_point(julian_day, lat, lng, ascendant):
    """计算东方点（East Point）的黄经"""
    try:
        print(f"东方点: 儒略日={julian_day:.6f}, 纬度={lat:.6f}, 经度={lng:.6f}, 上升={ascendant:.4f}")  # 打印输入日志
        # 计算格林尼治恒星时
        gst = swe.sidtime0(julian_day, 0, 0)  # 基于儒略日的恒星时
        lst = (gst + lng / 15) % 24  # 转换为本地恒星时（经度每15度为1小时）
        lst_deg = lst * 15  # 将恒星时转换为度数
        # 计算东方点的赤经
        ra = (lst_deg + 90) % 360  # 东方点赤经 = 本地恒星时 + 90度
        # 将赤经投影到黄道
        eps = 23.44  # 黄赤交角（固定值）
        ra_rad = math.radians(ra)  # 将赤经转换为弧度
        sin_lon = math.sin(ra_rad) * math.cos(math.radians(eps))  # 计算黄经正弦
        cos_lon = math.cos(ra_rad)  # 计算黄经余弦
        base_lon = math.degrees(math.atan2(sin_lon, cos_lon))  # 计算基础黄经
        # 应用校正（此处固定为0）
        correction = 0
        east_point = (base_lon + correction) % 360  # 最终东方点黄经
        # 验证东方点与上升点的偏差
        delta = min(abs(east_point - ascendant), 360 - abs(east_point - ascendant))
        if delta > 5.0:  # 如果偏差大于5度
            print(f"警告：偏差过大，上升={ascendant:.4f}, 东方点={east_point:.4f}, 差={delta:.4f}")  # 打印警告
        print(f"东方点计算: 恒星时={lst:.4f}h, 赤经={ra:.4f}°, 黄经={east_point:.4f}°, "
              f"星座={format_degree(east_point)}")  # 打印计算结果
    except Exception as e:
        print(f"东方点失败: {str(e)}")  # 打印错误信息
        east_point = float('nan')  # 返回NaN表示计算失败
        print(f"东方点回退: 黄经=NaN, 星座=未知")  # 打印回退日志
    return east_point  # 返回东方点黄经

def get_ruler(sign_index):
    """根据星座索引返回传统宫主星"""
    rulers = [
        "火星",  # 白羊座
        "金星",  # 金牛座
        "水星",  # 双子座
        "月亮",  # 巨蟹座
        "太阳",  # 狮子座
        "水星",  # 处女座
        "金星",  # 天秤座
        "火星",  # 天蝎座（传统）
        "木星",  # 射手座
        "土星",  # 摩羯座
        "天王星",  # 水瓶座（传统为土星）
        "海王星"  # 双鱼座（传统为木星）
    ]
    return rulers[sign_index]


def calculate_aspects_grid(selected_points):
    """生成相位表（三角形表格，返回中文相位名称）"""
    aspect_types = [
        ("合相", 0),
        ("冲相", 180),
        ("三分相", 120),
        ("四分相", 90),
        ("六分相", 60)
    ]
    # 容许度表（单位：度）
    orb_table = {
        "sun_moon": [10, 8, 7, 7, 5],  # 日月
        "personal": [8, 7, 6, 6, 4],  # 水星、金星、火星
        "social": [7, 6, 5, 5, 3],  # 木星、土星
        "outer": [6, 5, 4, 4, 2],  # 天王星、海王星、冥王星
        "asteroid": [5, 4, 3, 3, 2],  # 谷神星、智神星等
        "virtual": [4, 3, 2, 2, 1],  # 北交点、福点等
        "axis": [3, 2, 1, 1, 1]  # 上升点、中天等
    }
    aspect_grid = []

    point_names = list(selected_points.keys())
    for i in range(len(point_names)):
        row = {"point": point_names[i].lower(), "aspects": []}
        for j in range(i + 1, len(point_names)):
            name1, name2 = point_names[i], point_names[j]
            lon1 = selected_points[name1]["longitude"]
            lon2 = selected_points[name2]["longitude"]
            diff = min(abs(lon1 - lon2), 360 - abs(lon1 - lon2))

            # 确定星体类型
            def get_point_type(name):
                if name in ["sun", "moon"]:
                    return "sun_moon"
                elif name in ["mercury", "venus", "mars"]:
                    return "personal"
                elif name in ["jupiter", "saturn"]:
                    return "social"
                elif name in ["uranus", "neptune", "pluto"]:
                    return "outer"
                elif name in ["ceres", "pallas", "juno", "vesta", "chiron"]:
                    return "asteroid"
                elif name in ["north_node", "south_node", "lilith", "fortune"]:
                    return "virtual"
                elif name in ["ascendant", "descendant", "mc", "ic"]:
                    return "axis"
                return "virtual"  # 默认

            type1, type2 = get_point_type(name1), get_point_type(name2)
            # 取较大容许度
            type_priority = ["sun_moon", "personal", "social", "outer", "asteroid", "virtual", "axis"]
            type_idx = min(type_priority.index(type1), type_priority.index(type2))
            selected_type = type_priority[type_idx]

            aspect_found = None
            for idx, (aspect_name, aspect_angle) in enumerate(aspect_types):
                applied_orb = orb_table[selected_type][idx]
                if abs(diff - aspect_angle) <= applied_orb:
                    aspect_found = {
                        "aspect": aspect_name,
                        "angle": diff,
                        "orb": abs(diff - aspect_angle)
                    }
                    print(f"相位表: {name1} - {name2}, {aspect_name}, 角度={diff:.2f}, 容许度={applied_orb:.2f}")
                    break
            row["aspects"].append(aspect_found if aspect_found else {"aspect": "", "angle": diff, "orb": 0})
        aspect_grid.append(row)

    print("aspect_grid:", aspect_grid)
    return aspect_grid


def calculate_body_aspects(all_points):
    """生成星体相位表（剔除轴点间相位）"""
    aspect_types = [
        ("合相", 0),
        ("冲相", 180),
        ("三分相", 120),
        ("四分相", 90),
        ("六分相", 60)
    ]
    orb_table = {
        "sun_moon": [10, 8, 7, 7, 5],
        "personal": [8, 7, 6, 6, 4],
        "social": [7, 6, 5, 5, 3],
        "outer": [6, 5, 4, 4, 2],
        "asteroid": [5, 4, 3, 3, 2],
        "virtual": [4, 3, 2, 2, 1],
        "axis": [3, 2, 1, 1, 1]
    }
    aspects = []
    axis_points = ["ascendant", "descendant", "mc", "ic"]

    point_names = list(all_points.keys())
    for i in range(len(point_names)):
        for j in range(i + 1, len(point_names)):
            name1, name2 = point_names[i], point_names[j]
            if name1 in axis_points and name2 in axis_points:
                continue
            lon1 = all_points[name1]["longitude"]
            lon2 = all_points[name2]["longitude"]
            speed1 = all_points[name1]["speed"]
            speed2 = all_points[name2]["speed"]

            diff = min(abs(lon1 - lon2), 360 - abs(lon1 - lon2))

            # 确定星体类型
            def get_point_type(name):
                if name in ["sun", "moon"]:
                    return "sun_moon"
                elif name in ["mercury", "venus", "mars"]:
                    return "personal"
                elif name in ["jupiter", "saturn"]:
                    return "social"
                elif name in ["uranus", "neptune", "pluto"]:
                    return "outer"
                elif name in ["ceres", "pallas", "juno", "vesta", "chiron"]:
                    return "asteroid"
                elif name in ["north_node", "south_node", "lilith", "fortune"]:
                    return "virtual"
                elif name in ["ascendant", "descendant", "mc", "ic"]:
                    return "axis"
                return "virtual"

            type1, type2 = get_point_type(name1), get_point_type(name2)
            type_priority = ["sun_moon", "personal", "social", "outer", "asteroid", "virtual", "axis"]
            type_idx = min(type_priority.index(type1), type_priority.index(type2))
            selected_type = type_priority[type_idx]

            for idx, (aspect_name, aspect_angle) in enumerate(aspect_types):
                applied_orb = orb_table[selected_type][idx]

                if abs(diff - aspect_angle) <= applied_orb:
                    # 判断相位方向
                    direction = "无方向"
                    if speed1 != 0 or speed2 != 0:  # 至少一个点有速度
                        if speed1 > speed2:
                            direction = "出相" if (lon1 - lon2) % 360 < 180 else "入相"
                        elif speed2 > speed1:
                            direction = "出相" if (lon2 - lon1) % 360 < 180 else "入相"

                    aspects.append({
                        "aspect": f"{name1.capitalize()} {aspect_name} {name2.capitalize()}",
                        "direction": direction,
                        "orb": abs(diff - aspect_angle)
                    })
                    print(
                        f"星体相位: {name1} {aspect_name} {name2}, 方向={direction}, 容许度={abs(diff - aspect_angle):.2f}")

    return aspects



# 定义首页路由
@app.route("/")
def index():
    """渲染首页模板"""
    return render_template("index.html")  # 返回index.html页面

# 定义生成星盘的路由
@app.route("/generate_chart", methods=["POST"])
def generate_chart():
    """处理POST请求，生成星盘数据"""
    try:
        swe.set_ephe_path(EPHE_PATH)  # 再次设置星历路径（确保线程安全）
        data = request.json  # 获取JSON格式的请求数据
        birthday = data["birthday"]  # 获取生日
        birthtime = data["birthtime"]  # 获取出生时间
        location = data.get("location", "Anyang, China")  # 获取地点，默认安阳
        house_system = data.get("house_system", "P")  # 获取宫位系统，默认Placidus
        personality_version = data.get("personality_version", "2.0")  # 获取性格分析版本，默认2.0
        china_dst = bool(data.get("china_dst", False))  # 中国夏令时勾选框（默认不勾选）

        # 验证输入格式
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", birthday):  # 检查生日格式
            return jsonify({"error": "生日格式错误，应为 YYYY-MM-DD"}), 400  # 返回错误响应
        if not re.match(r"^\d{2}:\d{2}$", birthtime):  # 检查时间格式
            return jsonify({"error": "时间格式错误，应为 HH:MM"}), 400  # 返回错误响应

        # 默认安阳坐标和时区（支持显式传入 lat/lng/utc_offset_hours 用于离线校准）
        if "lat" in data and "lng" in data:
            lat = float(data["lat"])
            lng = float(data["lng"])
            utc_offset_hours = float(data.get("utc_offset_hours", 9 if china_dst else 8))
        elif location.lower() == "anyang, china":
            lat, lng = 36.0994, 114.3289
            utc_offset_hours = 9.0 if china_dst else 8.0
        else:
            geocoder = OpenCageGeocode(OPENCAGE_API_KEY)
            result = geocoder.geocode(location)
            if not result:
                return jsonify({"error": "无效的地点"}), 400
            lat = result[0]["geometry"]["lat"]
            lng = result[0]["geometry"]["lng"]
            components = result[0].get("components", {})
            country_code = str(components.get("country_code", "")).lower()
            tz_info = result[0].get("annotations", {}).get("timezone", {})
            if country_code in ("cn", "hk", "mo", "tw"):
                utc_offset_hours = 9.0 if china_dst else 8.0
            elif "offset_sec" in tz_info:
                utc_offset_hours = tz_info["offset_sec"] / 3600.0
            else:
                utc_offset_hours = round(lng / 15.0)  # 极端回退按经度估算时区
        print(f"地点坐标: 纬度={lat:.6f}, 经度={lng:.6f}, UTC偏移={utc_offset_hours}h, 中国夏令时={china_dst}")

        # 处理时间
        birth_dt = datetime.strptime(f"{birthday} {birthtime}:00", "%Y-%m-%d %H:%M:%S")  # 解析出生时间
        utc_dt = birth_dt - timedelta(hours=utc_offset_hours)  # 转换为UTC时间
        julian_day = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                                utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0)  # 计算儒略日
        print(f"北京时间: {birth_dt}, UTC: {utc_dt}, 儒略日: {julian_day:.6f}")  # 打印时间日志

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
            houses, angles = swe.houses(julian_day, lat, lng, b'P')  # 计算Placidus宫位
            ascendant = angles[0] % 360  # 上升点
            mc = angles[2] % 360  # 中天
            vertex = angles[7] % 360  # 宿命点
            print(f"宫位计算: 上升={ascendant:.4f}, 中天={mc:.4f}, 宿命点={vertex:.4f}, "
                  f"星座={format_degree(ascendant)}, 宫位={get_house(ascendant, houses, house_system, ascendant, mc, 'ascendant')}")  # 打印宫 dryer位日志
        except Exception as e:
            print(f"警告：swe.houses 失败 ({str(e)})")  # 打印错误信息
            return jsonify({"error": "宫位计算失败"}), 500  # 返回错误响应

        # 如果使用整宫制，重新定义宫位
        if house_system == 'W':
            sign_start = (ascendant // 30) * 30  # 上升点所在星座起点
            houses = [(sign_start + i * 30) % 360 for i in range(12)]  # 每30度一个宫位
        descendant = (ascendant + 180) % 360  # 计算下降点
        ic = (mc + 180) % 360  # 计算下中天
        print(
            f"宫位系统: {house_system}, 宫位: {[f'{h:.4f}' for h in houses]}, 上升: {ascendant:.4f}, 中天: {mc:.4f}, 下中天: {ic:.4f}, 宿命点: {vertex:.4f}")  # 打印宫位系统日志

        # 计算福点和东方点
        fortune = calculate_fortune(
            positions["sun"]["longitude"],
            positions["moon"]["longitude"],
            ascendant,
            julian_day,
            lat,
            lng,
            utc_offset_hours
        )  # 计算福点
        east_point = calculate_east_point(julian_day, lat, lng, ascendant)  # 计算东方点
        positions["fortune"] = {"longitude": fortune, "speed": 0}  # 存储福点
        positions["south_node"] = {"longitude": (positions["north_node"]["longitude"] + 180) % 360,
                                   "speed": positions["north_node"]["speed"]}  # 计算南交点
        positions["vertex"] = {"longitude": vertex, "speed": 0}  # 存储宿命点
        positions["east_point"] = {"longitude": east_point, "speed": 0}  # 存储东方点

        # 准备行星信息
        planet_info = []
        planet_names = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn",
        "uranus", "neptune", "pluto"]  # 主要行星列表
        axis_names = [("Asc", ascendant), ("Des", descendant), ("Mc", mc), ("Ic", ic)]

        for name in planet_names:  # 处理行星
            lon = positions[name]["longitude"]  # 黄经
            speed = positions[name]["speed"]  # 速度
            retrograde = "Px逆行" if speed < 0 else ""  # 判断是否逆行
            planet_info.append([
                name.capitalize(),  # 行星名称（首字母大写）
                format_degree(lon),  # 格式化黄经
                get_house(lon, houses, house_system, ascendant, mc, name),  # 计算宫位
                retrograde  # 逆行状态
            ])

        for name, lon in axis_names:  # 处理轴点
            if house_system == 'P':  # Placidus宫位制
                house = {"Asc": "1宫", "Des": "7宫", "Mc": "10宫", "Ic": "4宫"}[name]  # 固定宫位
            else:  # 整宫制
                house = get_house(lon, houses, house_system, ascendant, mc, name)  # 计算宫位
            planet_info.append([
                name,  # 轴点名称
                format_degree(lon),  # 格式化黄经
                house,  # 宫位
                ""  # 轴点无逆行
            ])

        # 准备小行星和虚点信息
        asteroid_info = []
        asteroid_names = ["ceres", "pallas", "juno", "vesta", "chiron",
                          "north_node", "south_node", "lilith", "fortune", "vertex", "east_point"]  # 小行星和虚点列表
        for name in asteroid_names:
            lon = positions[name]["longitude"]  # 黄经
            speed = positions[name]["speed"]  # 速度
            retrograde = "Px逆行" if speed < 0 else ""  # 判断是否逆行
            asteroid_info.append([
                name.capitalize(),  # 名称（首字母大写）
                format_degree(lon),  # 格式化黄经
                get_house(lon, houses, house_system, ascendant, mc, name),  # 计算宫位
                retrograde  # 逆行状态
            ])

        # 打印最终结果
        for info in planet_info:
            print(f"天体/轴: {info[0]}, 黄经={info[1]}, 宫位={info[2]}")  # 打印行星和轴点信息
        for info in asteroid_info:
            print(f"小行星/虚点: {info[0]}, 黄经={info[1]}, 宫位={info[2]}")  # 打印小行星和虚点信息

            # 定义关键点
            critical_points = {
                "ascendant": {"longitude": ascendant, "speed": 0},
                "descendant": {"longitude": descendant, "speed": 0},
                "mc": {"longitude": mc, "speed": 0},
                "ic": {"longitude": ic, "speed": 0}
            }

        # 相位表：十大行星 + 北交 + 上升点
        selected_points = {
            name: positions[name] for name in ["sun", "moon", "mercury", "venus", "mars",
                                               "jupiter", "saturn", "uranus", "neptune", "pluto", "north_node"]
        }
        selected_points["ascendant"] = critical_points["ascendant"]
        aspect_grid = calculate_aspects_grid(selected_points)

        # 星体相位表：所有星体和点
        all_points = {**positions, **critical_points}
        body_aspects = calculate_body_aspects(all_points)

        house_table = []
        ruler_to_body = {
            "太阳": "sun", "月亮": "moon", "水星": "mercury", "金星": "venus", "火星": "mars",
            "木星": "jupiter", "土星": "saturn", "天王星": "uranus", "海王星": "neptune"
        }
        for i in range(12):
            cusp_lon = houses[i] % 360
            sign_index = int(cusp_lon // 30)
            ruler = get_ruler(sign_index)
            # 计算宫主星的星座和宫位
            ruler_body = ruler_to_body.get(ruler, "neptune")  # 默认海王星
            ruler_lon = all_points[ruler_body]["longitude"]
            ruler_sign_index = int(ruler_lon // 30)
            ruler_sign = SIGNS[ruler_sign_index][0]
            ruler_house = get_house(ruler_lon, houses, house_system, ascendant, mc, ruler_body)
            house_table.append({
                "house": f"{i + 1}宫",
                "cusp": format_degree(cusp_lon),
                "ruler": ruler,
                "fly_to": f"{ruler_sign} {ruler_house}"
            })
            print(f"宫位表: {i + 1}宫, 顶点={format_degree(cusp_lon)}, 宫主星={ruler}, 飞入={ruler_sign} {ruler_house}")

        # 判定日夜盘（太阳真地平高度 >= 0）并计算性格分析
        try:
            sun_ecl = swe.calc_ut(julian_day, swe.SUN, swe.FLG_SWIEPH)[0]
            sun_alt = swe.azalt(
                julian_day, swe.ECL2HOR, (lng, lat, 0), 0, 0, (sun_ecl[0], sun_ecl[1], 1.0)
            )[1]
            is_day = sun_alt >= 0.0
        except Exception:
            is_day = ((positions["sun"]["longitude"] - ascendant) % 360) >= 180.0

        personality = calculate_personality(
            planet_info, asteroid_info, house_table, body_aspects,
            version=personality_version, is_day=is_day
        )

        # 返回JSON响应
        return jsonify({
            "planet_info": planet_info,
            "asteroid_info": asteroid_info,
            "aspect_grid": aspect_grid,
            "body_aspects": body_aspects,
            "house_table": house_table,
            "personality": personality,
            "personality_version": personality_version
        })

     #   print("Generated Result:", json.dumps(result, ensure_ascii=False, indent=2))

    except Exception as e:
        print(f"生成星盘错误: {str(e)}")  # 打印错误信息
        return jsonify({"error": f"生成星盘失败: {str(e)}"}), 500  # 返回错误响应

# 启动Flask应用
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))  # Vercel 提供 PORT，默认 5000
    app.run(host='0.0.0.0', port=port, debug=True)  # 本地调试
