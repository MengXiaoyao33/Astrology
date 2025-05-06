document.addEventListener('DOMContentLoaded', async function () {
  const musicBtn = document.getElementById('music-btn');
  const audioPlayer = document.getElementById('audio-player');
  const musicIcon = document.getElementById('music-icon');

  let isPlaying = false;

  // Ensure that the click handler is only set after the DOM is loaded
  musicBtn.addEventListener('click', async () => {
    if (isPlaying) {
    console.log("JS loaded");
        audioPlayer.pause();
        musicBtn.classList.remove('playing');
        musicIcon.classList.remove('rotating');
        musicIcon.style.color = '#3498db';
        musicIcon.classList.remove('playing');
        } else {
        const response = await fetch('/current-song');
        const song = await response.json();
        if (song.url) {
            audioPlayer.src = song.url;
            await audioPlayer.play();
            musicBtn.classList.add('playing');
            musicIcon.classList.add('rotating');
            musicIcon.style.color = '#2ecc71';
            musicIcon.classList.add('playing');
        }
    }
    isPlaying = !isPlaying;
  });
});