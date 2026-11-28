// 文档加载完成后执行
$(document).ready(function() {
    // 定义全局变量，用于存储雷达图实例
    let socialEmotionalChart, cognitiveBehavioralChart;

    // 监听星盘生成表单提交事件
    $("#chartForm").on("submit", function(e) {
        e.preventDefault(); // 防止表单默认刷新页面

        // 获取用户输入的星盘参数
        const birthday = $("#birthday").val(); // 生日，例如 "1990-01-01"
        const birthtime = $("#birthtime").val(); // 出生时间，例如 "12:00"
        const location = $("#location").val(); // 出生地点，例如 "北京"
        const house_system = $("#house_system").val() || "Placidus"; // 宫位系统，默认 Placidus
        const personality_version = $("#personality_version").val() || "2.0"; // 性格分析版本，默认 2.0
        const china_dst = $("#china_dst").is(":checked"); // 中国夏令时开关

        // 发送 AJAX 请求到后端 /generate_chart 路由
        $.ajax({
            url: "/generate_chart",
            type: "POST",
            contentType: "application/json", // 设置请求头为 JSON
            data: JSON.stringify({ birthday, birthtime, location, house_system, personality_version, china_dst }), // 序列化为 JSON 数据
            success: function(data) {
                // 检查后端是否返回错误
                if (data.error) {
                    alert(data.error);
                    return;
                }
            // 显示结果区域
            $("#results").show();

                // 名称映射，用于将英文星体名称转换为中文
                const nameMap = {
                    "Sun": "太阳", "Moon": "月亮", "Mercury": "水星", "Venus": "金星", "Mars": "火星",
                    "Jupiter": "木星", "Saturn": "土星", "Uranus": "天王星", "Neptune": "海王星", "Pluto": "冥王星",
                    "North_node": "北交点", "South_node": "南交点", "Lilith": "莉莉丝",
                    "Ceres": "谷神星", "Pallas": "智神星", "Juno": "婚神星", "Vesta": "灶神星", "Chiron": "凯龙星",
                    "Fortune": "福点", "Vertex": "宿命点", "East_point": "东方点",
                    "Asc": "上升点", "Des": "下降点", "Mc": "中天", "Ic": "下中天",
                    "sun": "太阳", "moon": "月亮", "mercury": "水星", "venus": "金星", "mars": "火星",
                    "jupiter": "木星", "saturn": "土星", "uranus": "天王星", "neptune": "海王星", "pluto": "冥王星",
                    "north_node": "北交点", "south_node": "南交点", "lilith": "莉莉丝",
                    "ceres": "谷神星", "pallas": "智神星", "juno": "婚神星", "vesta": "灶神星", "chiron": "凯龙星",
                    "fortune": "福点", "vertex": "宿命点", "east_point": "东方点",
                    "ascendant": "上升点", "descendant": "下降点", "mc": "中天", "ic": "下中天"
                };

                // 相位符号和颜色类映射，用于渲染相位表格
                const aspectMap = {
                    "合相": { symbol: "☌", class: "aspect-conjunction" },
                    "六分相": { symbol: "⚹", class: "aspect-sextile" },
                    "四分相": { symbol: "□", class: "aspect-square" },
                    "三分相": { symbol: "△", class: "aspect-trine" },
                    "冲相": { symbol: "☍", class: "aspect-opposition" }
                };

                // 清空所有表格，确保重新渲染
                $("#planetTable").empty();
                $("#asteroidTable").empty();
                $("#aspectGridHead").empty();
                $("#aspectGrid").empty();
                $("#bodyAspectsTable").empty();
                $("#houseTable").empty();

                // 渲染行星表，显示星体名称、度数、宫位、逆行状态
                data.planet_info.forEach(([body, degree, house, retrograde]) => {
                    const row = `
                        <tr>
                            <td>${nameMap[body] || body}</td>
                            <td>${degree}</td>
                            <td>${house}</td>
                            <td>${retrograde}</td>
                        </tr>
                    `;
                    $("#planetTable").append(row);
                });

                // 渲染小行星/虚点表，显示名称、度数、宫位、逆行状态
                data.asteroid_info.forEach(([body, degree, house, retrograde]) => {
                    const row = `
                        <tr>
                            <td>${nameMap[body] || body}</td>
                            <td>${degree}</td>
                            <td>${house}</td>
                            <td>${retrograde}</td>
                        </tr>
                    `;
                    $("#asteroidTable").append(row);
                });

                // 渲染相位表（直角三角形），显示星体间的相位关系
                if (data.aspect_grid) {
                    const points = data.aspect_grid.map(row => {
                        const pointKey = row.point.toLowerCase();
                        return nameMap[pointKey] || row.point;
                    });

                    // 渲染表头：太阳, 月亮, 水星, ...
                    let headerRow = '<tr>';
                    points.forEach(point => {
                        headerRow += `<th>${point}</th>`;
                    });
                    headerRow += '</tr>';
                    $("#aspectGridHead").append(headerRow);

                    // 渲染表格内容：直角三角形
                    data.aspect_grid.forEach((row, i) => {
                        const pointKey = row.point.toLowerCase();
                        let rowHtml = `<tr><td class="aspect-label">${nameMap[pointKey] || row.point}</td>`;
                        for (let j = 0; j < i; j++) {
                            rowHtml += '<td></td>';
                        }
                        row.aspects.forEach(aspect => {
                            const cleanedAspect = aspect.aspect.trim();
                            const aspectClass = aspectMap[cleanedAspect]?.class || '';
                            const symbol = aspectMap[cleanedAspect]?.symbol || '';
                            rowHtml += `<td class="${aspectClass}" data-aspect="${cleanedAspect}">${symbol}</td>`;
                        });
                        rowHtml += '</tr>';
                        $("#aspectGrid").append(rowHtml);
                    });
                }

                // 渲染星体相位表，显示相位类型、方向和容许度
                data.body_aspects.forEach(aspect => {
                    const row = `
                        <tr>
                            <td>${aspect.aspect.replace(/(Sun|Moon|Mercury|Venus|Mars|Jupiter|Saturn|Uranus|Neptune|Pluto|North_node|South_node|Lilith|Ceres|Pallas|Juno|Vesta|Chiron|Fortune|Vertex|East_point|Asc|Des|Mc|Ic)/g, match => nameMap[match] || match)}</td>
                            <td>${aspect.direction}</td>
                            <td>${aspect.orb.toFixed(2)}</td>
                        </tr>
                    `;
                    $("#bodyAspectsTable").append(row);
                });

                // 渲染宫位表，显示宫位、宫头、宫主星、飞星
                data.house_table.forEach(house => {
                    const row = `
                        <tr>
                            <td>${house.house}</td>
                            <td>${house.cusp}</td>
                            <td>${house.ruler}</td>
                            <td>${house.fly_to}</td>
                        </tr>
                    `;
                    $("#houseTable").append(row);
                });

                // 渲染性格分析（雷达图和标签）
                if (data.personality) {
                    renderPersonality(data.personality);
                }
            },
            error: function() {
                alert("生成星盘失败，请稍后重试");
            }
        });
    });

    // 监听调整性格得分表单提交事件
    $("#adjustTrait").on("submit", function(e) {
        e.preventDefault();
        const trait = $("#trait").val(); // 性格名称
        const score = parseFloat($("#score").val()); // 得分
        if (isNaN(score) || score < 0 || score > 10) {
            alert('得分必须在 0-10 之间');
            return;
        }
        updateCharts(trait, score); // 更新雷达图
    });

    // 渲染性格分析，包括社交与情绪风格、认知与行为模式雷达图及额外性格标签
    function renderPersonality(personality) {
        // 性格标签映射，包含正向和反向标签
        const traitLabels = {
            'extrovert_introvert': { positive: '外向', negative: '内向' },
            'passionate_calm': { positive: '热情', negative: '冷静' },
            'empathetic_self': { positive: '共情', negative: '自我' },
            'ambitious_indifferent': { positive: '进取', negative: '淡泊' },
            'proactive_laidback': { positive: '主动', negative: '随和' },
            'inclusive_rigid': { positive: '包容', negative: '刚性' },
            'intuitive_rational': { positive: '直觉', negative: '理性' },
            'steady_restless': { positive: '沉稳', negative: '躁动' },
            'adventurous_cautious': { positive: '冒险', negative: '稳健' },
            'idealistic_practical': { positive: '理想', negative: '实用' },
            'resilient_fragile': { positive: '坚韧', negative: '脆弱' },
            'innovative_conservative': { positive: '创新', negative: '守旧' },
            'disciplined_spontaneous': { positive: '自律', negative: '随性' },
            'detailed_bigpicture': { positive: '细致', negative: '宏观' },
            'independent_dependent': { positive: '独立', negative: '依赖' },
            'versatile_focused': { positive: '多变', negative: '专注' },
            '幽默': '幽默',
            '负责': '负责',
            '好奇': '好奇',
            '坚持': '坚持',
            '坦率': '坦率',
            '果断': '果断',
            '适应': '适应',
            '表达': '表达',
            '信赖': '信赖',
            '创意': '创意',
            '忠义': '忠义',
            '魅力': '魅力',
            '灵性': '灵性',
            '先知': '先知',
            '加1': '加1',

            '富贵': '富贵',
            '幸运': '幸运',
            '阴暗': '阴暗'
        };

        // 社交与情绪风格雷达图（方案B：聚焦人际相处与情绪底座）
        const socialEmotionalTraits = [
            'extrovert_introvert', 'passionate_calm', 'empathetic_self',
            'proactive_laidback', 'inclusive_rigid', 'independent_dependent',
            'steady_restless', 'resilient_fragile'
        ];
        const socialEmotionalCanvas = document.getElementById('socialEmotionalChart');
        if (!socialEmotionalCanvas) {
            alert('未找到社交与情绪风格画布');
            return;
        }
        const socialEmotionalData = {
            labels: socialEmotionalTraits.map(key => {
                const score = personality.relative_traits[key]?.score || 0;
                return score > 5 ? personality.relative_traits[key].label : traitLabels[key].negative;
            }),
            datasets: [{
                label: '社交与情绪风格',
                data: socialEmotionalTraits.map(key => {
                    const score = personality.relative_traits[key]?.score || 0;
                    return score <= 5 ? 10 - score : score;
                }),
                backgroundColor: 'rgba(255, 182, 193, 0.6)', // 浅粉色填充
                borderColor: 'rgba(255, 182, 193, 1)', // 浅粉色边框
                borderWidth: 1
            }]
        };
        if (socialEmotionalChart) socialEmotionalChart.destroy();
        try {
            socialEmotionalChart = new Chart(socialEmotionalCanvas, {
                type: 'radar',
                data: socialEmotionalData,
                options: {
                    scales: {
                        r: {
                            min: 0,
                            max: 10,
                            ticks: { stepSize: 2 },
                            pointLabels: { font: { size: 12 } }
                        }
                    },
                    plugins: {
                        legend: { labels: { font: { size: 14 } } }
                    }
                }
            });
        } catch (error) {
            alert('渲染社交与情绪风格雷达图失败');
        }

        // 渲染社交与情绪风格标签框（沉稳归属浅蓝、躁动归属粉色）
        const socialBluePositiveKeys = new Set(['steady_restless']);
        const socialEmotionalLabelsDiv = $('#socialEmotionalLabels');
        const socialEmotionalLabelHtml = socialEmotionalTraits.map(key => {
            const score = personality.relative_traits[key]?.score || 0;
            const label = score > 5 ? personality.relative_traits[key].label : traitLabels[key].negative;
            const isPink = socialBluePositiveKeys.has(key) ? (score <= 5) : (score > 5);
            const colorClass = isPink ? 'radar-label-positive-social' : 'radar-label-negative-social';
            return `<span class="radar-label ${colorClass}">${label}</span>`;
        }).join('');
        socialEmotionalLabelsDiv.html(socialEmotionalLabelHtml);

        // 认知与行为模式雷达图（方案B：聚焦思维认知与行为驱动）
        const cognitiveBehavioralTraits = [
            'intuitive_rational', 'detailed_bigpicture', 'idealistic_practical',
            'innovative_conservative', 'ambitious_indifferent', 'adventurous_cautious',
            'disciplined_spontaneous', 'versatile_focused'
        ];
        const cognitiveBehavioralCanvas = document.getElementById('cognitiveBehavioralChart');
        if (!cognitiveBehavioralCanvas) {
            alert('未找到认知与行为模式画布');
            return;
        }
        const cognitiveBehavioralData = {
            labels: cognitiveBehavioralTraits.map(key => {
                const score = personality.relative_traits[key]?.score || 0;
                return score > 5 ? personality.relative_traits[key].label : traitLabels[key].negative;
            }),
            datasets: [{
                label: '认知与行为模式',
                data: cognitiveBehavioralTraits.map(key => {
                    const score = personality.relative_traits[key]?.score || 0;
                    return score <= 5 ? 10 - score : score;
                }),
                backgroundColor: 'rgba(173, 216, 230, 0.6)', // 浅蓝色填充
                borderColor: 'rgba(173, 216, 230, 1)', // 浅蓝色边框
                borderWidth: 1
            }]
        };
        if (cognitiveBehavioralChart) cognitiveBehavioralChart.destroy();
        try {
            cognitiveBehavioralChart = new Chart(cognitiveBehavioralCanvas, {
                type: 'radar',
                data: cognitiveBehavioralData,
                options: {
                    scales: {
                        r: {
                            min: 0,
                            max: 10,
                            ticks: { stepSize: 2 },
                            pointLabels: { font: { size: 12 } }
                        }
                    },
                    plugins: {
                        legend: { labels: { font: { size: 14 } } }
                    }
                }
            });
        } catch (error) {
            alert('渲染认知与行为模式雷达图失败');
        }

        // 渲染认知与行为模式标签框（理性/细致/实用/守旧/淡泊/稳健/自律/专注 归属浅蓝，直觉/宏观/理想/创新/进取/冒险/随性/多变 归属粉色）
        const cognitivePinkPositiveKeys = new Set([
            'intuitive_rational', 'adventurous_cautious', 'idealistic_practical',
            'versatile_focused', 'innovative_conservative', 'ambitious_indifferent'
        ]);
        const cognitiveBehavioralLabelsDiv = $('#cognitiveBehavioralLabels');
        const cognitiveBehavioralLabelHtml = cognitiveBehavioralTraits.map(key => {
            const score = personality.relative_traits[key]?.score || 0;
            const label = score > 5 ? personality.relative_traits[key].label : traitLabels[key].negative;
            const isBlue = cognitivePinkPositiveKeys.has(key) ? (score <= 5) : (score > 5);
            const colorClass = isBlue ? 'radar-label-positive-cognitive' : 'radar-label-negative-cognitive';
            return `<span class="radar-label ${colorClass}">${label}</span>`;
        }).join('');
        cognitiveBehavioralLabelsDiv.html(cognitiveBehavioralLabelHtml);

        // 额外性格标签（彩色轮换）
        const extraTraits = Object.entries(personality.extra_traits);
        const colors = ['bg-red', 'bg-orange', 'bg-yellow', 'bg-green', 'bg-blue', 'bg-purple'];
        // 定义高级标签及其对应的样式类（其余使用普通轮换颜色）
        const specialTraits = {
            '幸运': 'sp-bg-color',   // 高级标签：幸运
            '富贵': 'sp-bg-gold',    // 高级标签：富贵
            '阴暗': 'sp-bg-dark',    // 高级标签：阴暗
            '魅力': 'sp-bg-charm',   // 高级标签：魅力
            '灵性': 'sp-bg-spirit',  // 高级标签：灵性
            '先知': 'sp-bg-prophet'  // 高级标签：先知
        };
        let labels = extraTraits
            .filter(([_, score]) => score >= 7.5)
            .map(([trait, score], index) => {
                const colorClass = specialTraits[trait] || colors[index % colors.length];
                return `<span class="badge trait-label ${colorClass}">${traitLabels[trait]}</span>`;
            });
        const traitLabelsDiv = $('#traitLabels');
        if (labels.length === 0) {
            traitLabelsDiv.html('<span>无符合条件的额外特征标签</span>');
        } else {
            traitLabelsDiv.html(labels.join(''));
        }
    }

    // 更新雷达图，根据用户调整的性格得分刷新
    function updateCharts(trait, score) {
        const socialEmotionalTraits = [
            'extrovert_introvert', 'passionate_calm', 'empathetic_self',
            'ambitious_indifferent', 'proactive_laidback', 'inclusive_rigid',
            'intuitive_rational', 'steady_restless'
        ];
        const cognitiveBehavioralTraits = [
            'adventurous_cautious', 'idealistic_practical', 'resilient_fragile',
            'innovative_conservative', 'disciplined_spontaneous', 'detailed_bigpicture',
            'independent_dependent', 'versatile_focused'
        ];
        const traitLabels = {
            'extrovert_introvert': { positive: '外向', negative: '内向' },
            'passionate_calm': { positive: '热情', negative: '冷静' },
            'empathetic_self': { positive: '共情', negative: '自我' },
            'ambitious_indifferent': { positive: '进取', negative: '淡泊' },
            'proactive_laidback': { positive: '主动', negative: '随和' },
            'inclusive_rigid': { positive: '包容', negative: '刚性' },
            'intuitive_rational': { positive: '直觉', negative: '理性' },
            'steady_restless': { positive: '沉稳', negative: '躁动' },
            'adventurous_cautious': { positive: '冒险', negative: '稳健' },
            'idealistic_practical': { positive: '理想', negative: '实用' },
            'resilient_fragile': { positive: '坚韧', negative: '脆弱' },
            'innovative_conservative': { positive: '创新', negative: '守旧' },
            'disciplined_spontaneous': { positive: '自律', negative: '随性' },
            'detailed_bigpicture': { positive: '细致', negative: '宏观' },
            'independent_dependent': { positive: '独立', negative: '依赖' },
            'versatile_focused': { positive: '多变', negative: '专注' }
        };
        if (socialEmotionalTraits.includes(trait) && socialEmotionalChart) {
            const index = socialEmotionalTraits.indexOf(trait);
            socialEmotionalChart.data.datasets[0].data[index] = score <= 5 ? 10 - score : score;
            socialEmotionalChart.data.labels[index] = score > 5 ? traitLabels[trait].positive : traitLabels[trait].negative;
            socialEmotionalChart.update();
            // 更新标签框
            const socialEmotionalLabelsDiv = $('#socialEmotionalLabels');
            const labels = socialEmotionalTraits.map((t, i) => {
                const s = t === trait ? score : socialEmotionalChart.data.datasets[0].data[i];
                const label = t === trait ? (score > 5 ? traitLabels[t].positive : traitLabels[t].negative) :
                    socialEmotionalChart.data.labels[i];
                const colorClass = s > 5 ? 'radar-label-positive-social' : 'radar-label-negative-social';
                return `<span class="radar-label ${colorClass}">${label}</span>`;
            });
            socialEmotionalLabelsDiv.html(labels.join(''));
        } else if (cognitiveBehavioralTraits.includes(trait) && cognitiveBehavioralChart) {
            const index = cognitiveBehavioralTraits.indexOf(trait);
            cognitiveBehavioralChart.data.datasets[0].data[index] = score <= 5 ? 10 - score : score;
            cognitiveBehavioralChart.data.labels[index] = score > 5 ? traitLabels[trait].positive : traitLabels[trait].negative;
            cognitiveBehavioralChart.update();
            // 更新标签框
            const cognitiveBehavioralLabelsDiv = $('#cognitiveBehavioralLabels');
            const labels = cognitiveBehavioralTraits.map((t, i) => {
                const s = t === trait ? score : cognitiveBehavioralChart.data.datasets[0].data[i];
                const label = t === trait ? (score > 5 ? traitLabels[t].positive : traitLabels[t].negative) :
                    cognitiveBehavioralChart.data.labels[i];
                const colorClass = s > 5 ? 'radar-label-positive-cognitive' : 'radar-label-negative-cognitive';
                return `<span class="radar-label ${colorClass}">${label}</span>`;
            });
            cognitiveBehavioralLabelsDiv.html(labels.join(''));
        }
    }
});