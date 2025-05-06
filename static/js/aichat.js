
// 等待 DOM 加载
document.addEventListener('DOMContentLoaded', () => {
    console.log('DOM 加载完成');

    // DOM 元素
    const chatButton = document.getElementById('chat-button');
    const chatContainer = document.getElementById('chat-container');
    const chatBox = document.getElementById('chat-box');
    const userInput = document.getElementById('user-input');
    const sendButton = document.getElementById('send-button');
    // 输入框自适应高度
    userInput.addEventListener('input', () => {
        userInput.style.height = 'auto'; // 重置高度
        const scrollHeight = userInput.scrollHeight;
        const maxHeight = 6 * 16; // 4行高度（4 * 1.5em * 16px/em）
        userInput.style.height = `${Math.min(scrollHeight, maxHeight)}px`;
    });

    // 调试：检查 DOM 元素
    if (!chatButton || !chatContainer || !chatBox || !userInput || !sendButton) {
        console.error('DOM 元素缺失:', {
            chatButton, chatContainer, chatBox, userInput, sendButton
        });
        alert('页面元素加载失败，请检查 index.html');
        return;
    }

    let offset = 0;
    const pageSize = 20;
    let isLoading = false;
    // Worker API 地址
    const WORKER_API_URL = 'https://ai-worker.3114819739aa.workers.dev'; // 替换为你的 Worker URL

    // 获取用户 ID
    function getUserId() {
        let userId = localStorage.getItem('userId');
        if (!userId) {
            userId = 'user_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('userId', userId);
        }
        return userId;
    }

    // 初始化 IndexedDB
    const dbPromise = idb.openDB('chatHistory', 1, {
        upgrade(db) {
            if (!db.objectStoreNames.contains('messages')) {
                const store = db.createObjectStore('messages', { keyPath: 'id' });
                store.createIndex('byTimestamp', 'timestamp');
            }
        }
    });

    // 存储消息
    async function storeMessage(message) {
        if (!dbPromise) return;
        try {
            const db = await dbPromise;
            await db.put('messages', message);
        } catch (err) {
            console.error('存储消息失败:', err);
        }
    }
    //删除旧数据库indexedDB.deleteDatabase('chatHistory');

    // 获取最近 N 条消息（带偏移）
    async function getLastNMessages(offset, limit) {
        if (!dbPromise) return [];
        try {
            const db = await dbPromise;
            const messages = [];
            let cursor = await db.transaction('messages').store.index('byTimestamp').openCursor(null, 'prev');
            let count = 0;
            while (cursor && count < offset + limit) {
                if (count >= offset) messages.push(cursor.value);
                count++;
                cursor = await cursor.continue();
            }
            return messages.reverse();
        } catch (err) {
            console.error('获取消息失败:', err);
            return [];
        }
    }

    // 渲染消息
    async function renderMessages(append = false) {
        if (isLoading) return;
        isLoading = true;
        try {
            const messages = await getLastNMessages(offset, pageSize);
            if (messages.length === 0) {
                isLoading = false;
                return;
            }

            const previousScrollHeight = chatBox.scrollHeight;
            const html = messages.map(msg => `
                <div class="message"><b>${msg.role === 'user' ? '你' : '小百合'}:</b> ${msg.content}</div>
            `).join('');
            if (append) {
                const temp = document.createElement('div');
                temp.innerHTML = html;
                Array.from(temp.children).reverse().forEach(child => {
                    chatBox.insertBefore(child, chatBox.firstChild);
                });
                chatBox.scrollTop = chatBox.scrollHeight - previousScrollHeight;
            } else {
                chatBox.innerHTML = html;
                chatBox.scrollTop = chatBox.scrollHeight;
            }
            offset += messages.length;
        } finally {
            isLoading = false;
        }
    }

    // 发送消息逻辑
    async function sendMessage() {
        const content = userInput.value.trim();
        if (!content) return;

        const userId = getUserId();
        const userMessage = {
            id: `msg_${Date.now()}_${Math.random().toString(36).substr(2, 5)}`,
            timestamp: Date.now(),
            role: 'user',
            content
        };
        await storeMessage(userMessage);

        const userDiv = document.createElement('div');
        userDiv.className = 'message';
        userDiv.innerHTML = `<b>你:</b> ${content}`;
        chatBox.appendChild(userDiv);
        chatBox.scrollTop = chatBox.scrollHeight;

        userInput.value = '';

        try {
            const res = await fetch(WORKER_API_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ userId, message: content })
            });
            const data = await res.json();
            if (!data.reply) throw new Error('回复为空');

            const aiMessage = {
                id: `msg_${Date.now()}_${Math.random().toString(36).substr(2, 5)}`,
                timestamp: Date.now(),
                role: 'assistant',
                content: data.reply
            };
            await storeMessage(aiMessage);

            const aiDiv = document.createElement('div');
            aiDiv.className = 'message';
            aiDiv.innerHTML = `<b>小百合:</b> ${data.reply}`;
            chatBox.appendChild(aiDiv);
            chatBox.scrollTop = chatBox.scrollHeight;

             // 触发 Live2D 动画
            console.log('准备触发表情动画:', data.reply);
            triggerLive2DAnimation(data.reply);
        }
         catch (error) {
            console.error('Worker API 调用失败:', error);
            let errorMessage = '无法连接到服务器';
            if (error.message.includes('Failed to fetch')) {
                errorMessage = '网络错误，可能被防火墙拦截或 CORS 限制';
            } else if (error.message.includes('HTTP 错误')) {
                errorMessage = `服务器错误: ${error.message}`;
            } else {
                errorMessage = `错误: ${error.message}`;
            }
            chatBox.innerHTML += `<div class="message"><b>错误:</b> ${errorMessage}</div>`;
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    }


    chatButton.addEventListener('click', async () => {
        console.log('Before toggle:', window.getComputedStyle(chatContainer).display);

        const isVisible = window.getComputedStyle(chatContainer).display === 'block';

        if (isVisible) {
            chatContainer.style.display = 'none';
            chatButton.textContent = '开始聊天';  // 切换按钮文字
        } else {
            chatContainer.style.display = 'block';
            chatButton.textContent = '关闭聊天';  // 切换按钮文字
            await renderMessages();
            userInput.focus();
        }

        console.log('After toggle:', window.getComputedStyle(chatContainer).display);
    });

    // 滚动加载历史
    chatBox.addEventListener('scroll', async () => {
        if (chatBox.scrollTop <= 0) {
            await renderMessages(true);
        }
    });

    sendButton.addEventListener('click', () => {
        console.log('点击发送按钮');
        sendMessage();
    });

    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            console.log('按下回车键');
            sendMessage();
        }
    });

    const exprMap = [
        { name: '眯眼', triggers: ["开心", "高兴", "愉快", "满足", "嘿嘿", "开心啦", "笑死", "喜滋滋", "乐呵", "笑眯眯", "好爽",
        "不错嘛", "开心死了", "耶", "真好", "幸福", "还行", "太快乐", "真快乐", "不错诶", "被治愈", "呵呵", "哈哈哈", "xD", ":D",
        "(*^▽^*)", "(＾▽＾)", "(≧∇≦)", "(´▽｀)", "(⌒▽⌒)", "(๑´ڡ`๑)","😀","☺","😊","(ﾉ´ヮ´)ﾉ*","(๑´•.̫ • `๑)",
        "(๑˃̵ᴗ˂̵)و","(๑>◡<๑)","(ノ^_^)ノ","(づ｡◕‿‿◕｡)づ","(づ￣ ³￣)づ","(o˘◡˘o)"]},
        { name: '星星眼', triggers: ["哇", "惊艳", "太牛了", "好强", "佩服", "期待", "天才", "太厉害", "膜拜", "你行", "学到了",
        "羡慕", "惊了", "闪耀", "燃爆", "钦佩", "你最棒", "太猛了", "绝了", "哇塞", "牛逼", "崇拜", "好闪", "神仙", "大佬",
        "(*≧▽≦)", "(☆▽☆)", "(*ﾟ▽ﾟ*)", "(☆ω☆)", "✪ω✪","✨","🤩","🌟🌟🌟","星星眼","(๑•̀ㅂ•́)و✧","(๑´•.̫ • `๑)",
        " (≧∇≦)","(*^▽^*)"]},
        { name: '爱心眼', triggers: ["喜欢", "爱你", "我爱", "爱死", "甜死", "真爱", "抱抱", "亲亲", "啾咪", "舔", "我心动了",
         "沦陷了", "恋爱了", "嫁了", "好甜", "恋恋", "恋上", "抱紧", "太撩了", "爱了爱了", "被圈粉", "芳心纵火犯", "中意你",
         "(♡˙︶˙♡)", "(｡♥‿♥｡)", "(*´∀｀)", "(♥ω♥*)", "💖💖💖","(♡ω♡ )", "٩(♡ε♡ )۶","♡(ŐωŐ人)♡"]},
        {name: '脸红', triggers: ["害羞", "脸红", "羞羞", "娇羞", "啊啊啊", "捂脸", "羞涩", "嘤嘤嘤", "憨憨", "别夸我",
         "不要这样", "这不是我", "腼腆", "被夸了", "夸夸", "红了", "好羞", "不可以", "别看我", "谢谢你", "感动", "晕了",
          "(*/ω＼*)", "(〃▽〃)", "(๑>ᴗ<๑)", "(ノ*゜▽゜*)", "(๑´ㅂ`๑)", "(*ﾉ∀ﾉ)", "(˘︶˘).｡.:*", "(〃´∀｀)","🥰",
          "(//∇//)","(⁄⁄•⁄ω⁄•⁄⁄)","(灬ºωº灬)","( blushing )","///ω///","(*/ω＼*)","(⁄ ⁄•⁄ω⁄•⁄ ⁄)", "(｡・//ε//・｡)"]},
        { name: '委屈', triggers: ["委屈", "想哭", "哭了", "难受", "呜呜", "哇哇哇", "好惨", "心碎", "泪目","眼泪", "苦涩",
         "苦啊", "憋屈", "心疼", "难过", "怎么这样", "QAQ", "ಥ_ಥ",  "(；д；)", "(T⌓T)", "(；ω；)", "(〒︿〒)", "ಥ﹏ಥ",
         "(´;︵;`)", "ಥ‿ಥ", "(｡•́︿•̀｡)", "(╥﹏╥)", "(T^T)","(இωஇ )", "T﹏T","🥺","(｡•ˇ‸ˇ•｡)","(T_T)","( ﾟஇωஇﾟ)",
         "(╥╯^╰╥)","(ノД`)","(つд⊂)","(ノへ￣、)","🥹"],
        excludes: ["别哭", "不要哭", "没哭", "不哭"]},
        { name: '生气', triggers: ["生气", "气死", "怒", "怒了", "火大", "爆炸", "炸了", "暴走", "不爽", "气疯", "烦死",
        "我要骂人", "搞什么", "我忍了", "烦躁", "受够了", "气到发抖", "怎么这样", "脾气来了", "不讲理", "气鼓鼓", "暴躁",
        "(`皿´)", "(╬ﾟдﾟ)", "(╯°□°)╯︵ ┻━┻", "(╬ಠ益ಠ)", "(ノಠ益ಠ)ノ彡┻━┻","ヽ(`⌒´メ)ノ", "╰(‵□′)╯","😡","😤","😠",
        "(｀Д´)ﾉ","(ノ｀ω´)ノ彡┻━┻","ノ彡┻━┻"],
        excludes: ["别生气", "不要生气", "没生气", "我不气", "别气啦"]},
        { name: '流汗', triggers: ["尴尬", "冷", "压力", "僵", "硬着头皮", "哈哈哈", "紧张", "慌", "汗", "怕怕", "额", "好热",
         "不妙", "咕咕", "微妙", "小声说", "啊这", "为难","💦","🥵","🥲","😅","流汗","(；´∀｀)","(；´▽｀","(；一_一)","(´；ω；`)"] },
        { name: '黑脸', triggers: ["无语", "服了", "黑脸", "没眼看", "沉默", "死鱼眼", "面无表情", "僵硬", "呆滞",
         "冷漠", "呵", "....","( -.-)","(ー_ー)","哼哼","(￣_,￣ )","😨"] },
        { name: '话筒', triggers: ["唱", "麦", "来段", "开嗓", "给我唱", "录音", "话筒", "声控", "声音好听", "嗓音", "开麦",
        "🎤","嘟嘟"] },
        { name: '问号', triggers: ["啥", "什么", "不懂", "疑惑", "问号", "为什么", "哈", "搞不懂", "啥意思", "❓", "诶", "蛤",
         "谜", "嗷？", "怎么回事","🤔","(？ω？)","疑问", "哈？"] },
        { name: '叹号', triggers: ["注意", "重点", "严肃", "说真的", "必须", "提醒", "强调", "真的", "不是开玩笑","😳","(⊙o⊙)",
        "Σ( ° △ °|||)︴"] },
        { name: '手机', triggers: ["消息", "短信", "通知", "来电", "手机", "响了", "快看", "振动", "屏幕", "微博", "推送","📱"] },
        { name: '吐舌', triggers: ["调皮", "啦啦啦", "吐舌", "捣蛋", "鬼脸", "(๑´∀`๑)", "略略略", "坏笑", "装傻", "嘿嘿", "打趣",
         "皮一下","(๑´•.̫ • `๑)","(๑´ڡ`๑)","😋"] },
        { name: '奶茶', triggers: ["奶茶", "来杯", "饮料", "珍珠", "多糖", "加冰", "去冰", "吸管", "甜甜的", "奶盖"] },
        { name: '茶杯', triggers: ["喝茶", "品茶", "倒茶", "坐下", "冷静", "开聊", "继续说", "休息", "品一口", "慢慢聊","☕"] },
        { name: '晕晕眼', triggers: ["晕", "头晕", "昏", "转圈", "旋转", "糊", "花", "被绕晕", "头大", "？？？", "已晕",
         "(｡ŏ﹏ŏ)","看不懂","😵‍💫","😵"] }
    ];
    async function triggerLive2DAnimation(reply) {
        console.log('触发 Live2D 动画:', reply);
        console.log('当前模型:', live2dModel);
        console.log('模型支持表情:', live2dModel.internalModel?.settings?.expressions);
        const matched = [];
        for (const expr of exprMap) {
            if (expr.excludes && expr.excludes.some(e => reply.includes(e))) continue;
            if (expr.triggers.some(t => reply.includes(t))) {
            matched.push(expr.name);
            }
        }
        for (const name of matched) {
        live2dModel.expression(name);
        console.log(`触发${name}表情`);
        await new Promise(resolve => setTimeout(resolve, 1200)); // 每个表情显示 1.2 秒
        }
    }

});