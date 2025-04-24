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