document.addEventListener('DOMContentLoaded', async function () {
    const musicBtn = document.getElementById('music-btn');
    const audioPlayer = document.getElementById('audio-player');

    let isPlaying = false;
    let shouldReload = false;

    // 每小时标记 shouldReload = true
    setInterval(() => {
        shouldReload = true;
    }, 60 * 60 * 1000);

        // 播放结束后处理
    audioPlayer.addEventListener('ended', async () => {
        if (shouldReload) {
            shouldReload = false;
            audioPlayer.src = 'https://bgmusic.alicastle.top?' + Date.now();
            try {
                await audioPlayer.play();
            } catch (e) {
                console.error('切换播放失败：', e);
            }
        } else {
            audioPlayer.currentTime = 0;
            audioPlayer.play();
        }
    });

        // 点击按钮控制播放/暂停
    musicBtn.addEventListener('click', async () => {
        try {
        if (isPlaying) {
            // 暂停音乐
             audioPlayer.pause();
            isPlaying = false;
            musicBtn.classList.remove('playing');

        } else {
                // 如果当前音轨结束或暂停，继续播放当前音轨
              audioPlayer.play();
               isPlaying = true;
                musicBtn.classList.add('playing');
            }
        } catch (err) {
              console.error('播放失败：', err);
            }
    });
});