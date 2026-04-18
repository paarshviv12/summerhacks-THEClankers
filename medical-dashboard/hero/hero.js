document.addEventListener('DOMContentLoaded', () => {
    // Dynamic hero words rotation
    const wordPool = ["Telehealth", "Wellness", "Insights", "Vitals", "Tracking", "Health", "Care", "Monitoring", "Recovery", "Medicine", "Reminders", "Diagnostics", "Therapy", "Analysis", "Fitness", "Diet"];
    const heroWords = document.querySelectorAll('.word');

    setInterval(() => {
        heroWords.forEach((el, index) => {
            // "change the word at each position with the third word and so"
            // We stagger the changes so it looks dynamic. About 30-40% of words change at a time.
            if (Math.random() > 0.6) {
                el.classList.add('fade');
                setTimeout(() => {
                    const randomWord = wordPool[Math.floor(Math.random() * wordPool.length)];
                    el.innerText = randomWord;
                    el.classList.remove('fade');
                }, 500); // 0.5s fade out
            }
        });
    }, 3000); // every 3 seconds
});
