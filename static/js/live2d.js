$(document).ready(async function() {
    try {
        // 检查 DOM
        const canvas = document.getElementById('live2d-canvas');
        if (!canvas) throw new Error('Canvas 未找到');
        let models = [];
        let currentExpressionIndex = 0;
        let currentModelIndex = 0;
        let clickTimer =null;
        const clickDelay = 250;
        let isPressing = false; //长按状态
        let isSwitching = false; // 防止重复切换

            // 初始化 Pixi.js
            const app = new PIXI.Application({
                view: canvas,
                autoStart: true,
                resizeTo: window, /*全窗口*/
                transparent: true
            });
            // 禁用画布交互
            app.stage.interactive = true;

        const modelPaths = [
            "static/assets/lanlanq/lanlanq.model3.json",
            "static/assets/lanlan/lanlan.model3.json"
        ];

        // 加载模型
        async function init() {
            try {
                console.log('init called');
                // 先加载第一个模型（小百合）
                let model = await PIXI.live2d.Live2DModel.from(modelPaths[0]);
                model.scale.set(0.3);
                model.x = window.innerWidth/1.25;
                model.y = window.innerHeight/1.5;

                model.anchor.set(0.5, 0.5);
                model.visible = true;
                model.interactive = true;
                app.stage.addChild(model);
                setupInteractions(model, 0);
                models.push(model);
                console.log(`小百合加载成功: ${modelPaths[0]}`, 'Visible:', model.visible, 'Interactive:', model.interactive, 'Stage children:', app.stage.children);
                //绑定全局模型
                window.live2dModel = model;
                console.log('当前可用模型小百合:', window.live2dModel);

                // 异步加载第二个模型（other_model）
                model = await PIXI.live2d.Live2DModel.from(modelPaths[1]).catch(err => {
                    console.error(`蓝百合加载失败: ${modelPaths[1]}`, err);
                    return null;
                });

                if (model) {
                    model.scale.set(0.1);
                    model.internalModel.position = { x: model.x, y: model.y };
                    model.x = window.innerWidth/1.25;
                    model.y = window.innerHeight/1.5;

                    model.anchor.set(0.5, 0.5);
                    model.visible = false;
                    model.interactive = false;
                    app.stage.addChild(model);
                    setupInteractions(model, 1);
                    models.push(model);
                    console.log(`蓝百合加载成功: ${modelPaths[1]}`, 'Visible:', model.visible, 'Interactive:', model.interactive, 'Stage children:', app.stage.children);
                } else {
                    console.warn('蓝百合未加载，切换将仅使用小百合');
                }
            } catch (err) {
                console.error('小百合加载失败:', err);}
        }
        init();

          // 气泡功能
        let bubbleTimer = null;
        const bubbleTexts = ['戳我', '戳我干嘛', '嘿嘿嘿']; // 可扩展
        let textIndex = 0;
        // 气泡创建
        bubbleElement = document.createElement('div');
        bubbleElement.id = 'live2d-bubble';
        bubbleElement.innerText = bubbleTexts[0];
        document.body.appendChild(bubbleElement);


        // 交互函数（替换为你的实际交互）
        function setupInteractions(model,index) {

            console.log('模型位置：', model.x, model.y);
            console.log('模型尺寸：', model.width, model.height);

             // 模型交互
            model.interactive = true;

            model.buttonMode = true; // 手型光标
            let dragging = false;
            let dragStart = { x: 0, y: 0 };

            // 边界检测
            app.stage.on('pointermove', (event) => {
                const point = event.data.global;
                const modelWidth = model.width;
                const modelHeight = model.height;
                const margin = 5; // 扩展区域
                const isNearModel =
                    point.x >= model.x - modelWidth / 2 - margin &&
                    point.x <= model.x + modelWidth / 2 + margin &&
                    point.y >= model.y - modelHeight / 2 - margin &&
                    point.y <= model.y + modelHeight / 2 + margin;

                if (isNearModel) {
                    canvas.style.pointerEvents = 'auto'; // 靠近模型，不穿透
                } else {
                    canvas.style.pointerEvents = 'auta'; // 远离模型，穿透
                }
            });

            // 拖动
            model.on('mousedown', (event) => {
                console.log('mousedown triggered');
                dragging = true;
                dragDistance = 0;
                startBubbleTicker();
                const pos = event.data.global;
                dragStart.x = pos.x - model.x;
                dragStart.y = pos.y - model.y;
            });
            app.stage.on('mousemove', (event) => {
                if (dragging) {
                    const pos = event.data.global;
                    dragDistance += Math.abs(pos.x - dragStart.x) + Math.abs(pos.y - dragStart.y);
                    if (dragDistance > 5) { // 阈值 5 像素
                        model.x = Math.max(50, Math.min(pos.x - dragStart.x, window.innerWidth - 50));
                        model.y = Math.max(50, Math.min(pos.y - dragStart.y, window.innerHeight - 50));
                        console.log('拖动：', model.x, model.y);

                    }
                }
            });
            app.stage.on('mouseup', () => {
                console.log('mouseup，距离：', dragDistance);
                dragging = false;
                canvas.style.pointerEvents = 'none'; // 拖动结束，恢复穿透

            });

            app.stage.on('mouseupoutside', () => {
                console.log('mouseupoutside triggered');
                dragging = false;
                canvas.style.pointerEvents = 'none';
            });

            //点击切换表情
            const expressions = model.internalModel.settings.expressions || [];
            console.log('可用表情组：', expressions);
            model.on('click', (event) => {
                if (dragDistance <= 5) {
                    textIndex = (textIndex + 1) % bubbleTexts.length; // 切换文本
                    if (textIndex === 0) {
                        hideBubble(); // 循环完隐藏
                    } else {
                       bubbleElement.innerText = bubbleTexts[textIndex];
                        updateBubblePosition();
                        console.log('切换气泡文本：', bubbleElement.innerText);
                    }
                    resetBubbleTimer();
                    console.log('点击模型，尝试切换表情');
                    dragging = false; // 防止拖动干扰
                    if (expressions.length > 0) {
                        currentExpressionIndex = (currentExpressionIndex + 1) % expressions.length;
                        const expressionName = expressions[currentExpressionIndex].name;
                        model.expression(expressionName);
                        console.log('设置表情：', expressionName);
                    } else {
                        setTimeout(() => { feedbackDiv.style.opacity = '0'; }, 1000);
                    }
                }
            });
               // 点击触发动画
            const motions = model.internalModel.settings.motions || {};
            const motionGroups = Object.keys(motions);
            console.log('可用动作组：', motionGroups);
            model.on('dblclick', () => {
                const motions = model.internalModel.settings.motions || {};
                const motionGroups = Object.keys(motions);
                console.log('可用动作组：', motionGroups);

                const group = motionGroups[1]; // 使用第二组（确保它存在）
                const motionsInGroup = motions[group] || [];

                if (motionsInGroup.length > 0) {
                    console.log('双击模型，播放动作：', group);
                    model.motion(group, 0).then(() => {
                        console.log('动作播放完成');
                    });
                } else {
                    console.log('动作组为空或不存在：', group);
                }
            });
              // 模型缩放
            canvas.addEventListener('wheel', (event) => {
                const isNearModel = // 复用边界检测
                    event.clientX >= model.x - model.width / 2 - 20 &&
                    event.clientX <= model.x + model.width / 2 + 20 &&
                    event.clientY >= model.y - model.height / 2 - 20 &&
                    event.clientY <= model.y + model.height / 2 + 20;
                if (isNearModel) {
                    event.preventDefault(); // 阻止页面滚动
                    const scaleChange = event.deltaY > 0 ? 0.9 : 1.1; // 缩小/放大速度
                    const newScale = Math.max(0.1, Math.min(model.scale.x * scaleChange, 1)); // 限制 0.5-2
                    model.scale.set(newScale);
                    console.log('缩放：', newScale);
                }
            });

           // 随机闲置动画
            if (motionGroups.length > 0) {
                const playRandomMotion = () => {
                    const group = motionGroups[Math.floor(Math.random() * motionGroups.length)];
                    const index = Math.floor(Math.random() * motions[group].length);
                    model.motion(group, index);
                    console.log('随机动作：', group, index);
                };
                setInterval(playRandomMotion, 5000 + Math.random() * 5000); // 5-10秒
            }

                // 长按切换
            model.on('mousedown', () => {
                if (isSwitching) return;
                isPressing = true;
                console.log('Mouse down, starting switch timer');
                setTimeout(async () => {
                    if (isPressing && !isSwitching ) {
                        isSwitching = true;
                        try{
                            // 隐藏当前模型
                            models[currentModelIndex].visible = false;
                            models[currentModelIndex].interactive = false;
                            models[currentModelIndex].interactiveChildren = false;
                            console.log(`隐藏模型: ${modelPaths[currentModelIndex]}`);
                            // 更新索引，显示新模型
                            currentModelIndex = (currentModelIndex + 1) % modelPaths.length;
                            models[currentModelIndex].internalModel.position = { x: model.x, y: model.y };
                            models[currentModelIndex].visible = true;
                            models[currentModelIndex].interactive = true;
                            models[currentModelIndex].interactiveChildren = true;
                            console.log(`显示模型: ${modelPaths[currentModelIndex]}`);
                            window.live2dModel = models[currentModelIndex];
                            console.log('当前可用模型:', window.live2dModel);
                        }    catch (err) { console.error('模型切换失败:', err);}
                             finally {
                                 isSwitching = false;
                             }
                    }
                }, 2500);
            });
            model.on('mouseup', () => {
                isPressing = false;
            });

           // 更新气泡位置（每帧跟随）
            function updateBubblePosition() {
                if (!model || !app.renderer || !canvas.getBoundingClientRect().width) return;
                if (bubbleElement.style.display === 'none') return;
                const canvasRect = canvas.getBoundingClientRect();
                const modelWidth = (model.width || 100) * (model.scale?.x || 1);
                const modelHeight = (model.height || 100) * (model.scale?.y || 1);
                const scaleX = canvasRect.width / app.renderer.width || 1;
                const scaleY = canvasRect.height / app.renderer.height || 1;
                const bubbleX = canvasRect.left + (model.x || 0) * scaleX;
                const bubbleY = canvasRect.top + ((model.y || 0) - modelHeight / 2 - 100) * scaleY;
                bubbleElement.style.left = `${bubbleX}px`;
                bubbleElement.style.top = `${bubbleY}px`;
            }
            // 每帧更新气泡位置
            function startBubbleTicker() {
                if (app.ticker) {
                    app.ticker.remove(updateBubblePosition); // 清除旧绑定
                    app.ticker.add(updateBubblePosition); // 添加新绑定
                    isTickerBound = true; // 标记已绑定
                }
            }

            // 显示气泡
            function showBubble() {
                if (!model || !app.renderer) {
                    console.log('PIXI 或模型未初始化，延迟显示气泡');
                    setTimeout(showBubble, 100);
                    return;
                }
                textIndex = 0;
                bubbleElement.innerText = bubbleTexts[textIndex];
                bubbleElement.style.display = 'block';
                updateBubblePosition();
            }

            // 隐藏气泡
            function hideBubble() {
                bubbleElement.style.display = 'none';
                console.log('隐藏气泡');
            }

            // 重置气泡计时
            function resetBubbleTimer() {
                clearTimeout(bubbleTimer);
                bubbleTimer = setTimeout(showBubble, 5000);
                console.log('重置气泡计时');
            }
            // 初始化气泡（等待模型加载）
            function initializeBubble() {
                if (!app.renderer || !model || !model.internalModel || typeof model.x === 'undefined' || typeof model.y === 'undefined') {
                    bubbleElement.style.display = 'none';
                    console.log('PIXI 或模型未就绪，延迟初始化气泡');
                    setTimeout(initializeBubble, 20);
                    return;
                }
                startBubbleTicker();
                resetBubbleTimer();
                console.log('初始化气泡完成', 'model:', model.x, model.y, 'renderer:', app.renderer.width);
            }

            // 延迟初始化
            setTimeout(initializeBubble, 1000);
        }
            // 窗口调整
            window.addEventListener('resize', () => {
                console.log('窗口调整：', window.innerWidth, window.innerHeight);
                model.x = window.innerWidth - 100;
                model.y = window.innerHeight - 100;
                app.renderer.resize(window.innerWidth, window.innerHeight);
                app.renderer.view.style.width = '100%';
                app.renderer.view.style.height = '100%';
                console.log('调整后画布尺寸：', app.screen.width, app.screen.height);
            });
    } catch (error) {console.error("加载 Live2D 模型失败：", error);}
});