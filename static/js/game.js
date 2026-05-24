document.addEventListener('DOMContentLoaded', () => {
    // Auth check - wait for authReady Promise from base.html
    window.authReady.then(user => {
        if (!user) {
            document.querySelector('.game-page').innerHTML = `
                <div class="game-section" style="text-align:center;padding:3rem">
                    <h2>请先登录</h2>
                    <p style="color:#8a86a0;margin:1rem 0">登录后才能开始猜歌游戏</p>
                    <a href="/login/" class="btn-primary" style="display:inline-block;padding:0.7rem 2rem;text-decoration:none">去登录</a>
                </div>
            `;
            return;
        }
    initGame();
});

function initGame() {

    // DOM refs
    const tabs = document.querySelectorAll('.game-tab');
    const tabContents = document.querySelectorAll('.game-tab-content');
    const difficultySection = document.getElementById('game-difficulty');
    const questionSection = document.getElementById('game-question');
    const summarySection = document.getElementById('game-summary');
    const userStatsEl = document.getElementById('user-stats');

    let currentDifficulty = 'medium';
    let currentRound = 0;
    let totalRounds = 5;  // default matches HTML active button
    let totalScore = 0;
    let correctCount = 0;
    let maxStreak = 0;
    let currentStreak = 0;
    let timerInterval = null;
    let startTime = 0;
    let sessionRoundIds = [];
    let gameActive = false;
    let totalAnswerTimeMs = 0;  // for single-game score calc

    // ==========================================
    // Question count selector
    // ==========================================
    document.querySelectorAll('.round-count-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.round-count-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            totalRounds = parseInt(btn.dataset.count, 10);
            document.getElementById('game-round-total').textContent = totalRounds;
        });
    });
    document.getElementById('game-round-total').textContent = totalRounds;

    // ==========================================
    // Tab switching
    // ==========================================
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            tabContents.forEach(tc => tc.classList.add('hidden'));
            document.getElementById(`tab-${tab.dataset.tab}`).classList.remove('hidden');

            if (tab.dataset.tab === 'leaderboard') loadLeaderboard();
            if (tab.dataset.tab === 'daily') loadDaily();
        });
    });

    // ==========================================
    // Difficulty selection
    // ==========================================
    document.querySelectorAll('.difficulty-card').forEach(card => {
        card.addEventListener('click', () => {
            currentDifficulty = card.dataset.difficulty;
            startGame();
        });
    });

    // ==========================================
    // Game flow
    // ==========================================
    function startGame() {
        currentRound = 0;
        totalScore = 0;
        correctCount = 0;
        maxStreak = 0;
        currentStreak = 0;
        totalAnswerTimeMs = 0;
        sessionRoundIds = [];
        gameActive = true;
        document.getElementById('game-round-total').textContent = totalRounds;

        difficultySection.classList.add('hidden');
        summarySection.classList.add('hidden');
        questionSection.classList.remove('hidden');

        // Clear previous game score — each new game replaces the old one
        authFetch('/api/game/clear/', { method: 'POST' }).catch(() => {});

        loadQuestion();
    }

    function quitGame() {
        if (!gameActive) return;
        if (timerInterval) clearInterval(timerInterval);
        gameActive = false;

        // Cancel any saved scores from this session
        if (sessionRoundIds.length > 0) {
            authFetch('/api/game/cancel/', {
                method: 'POST',
                body: JSON.stringify({ round_ids: sessionRoundIds }),
            }).catch(() => {});
        }

        questionSection.classList.add('hidden');
        difficultySection.classList.remove('hidden');
    }

    document.getElementById('quit-btn').addEventListener('click', quitGame);

    function loadQuestion() {
        if (!gameActive) return;
        currentRound++;
        document.getElementById('game-round-num').textContent = currentRound;
        document.getElementById('game-feedback').classList.add('hidden');

        authFetch(`/api/game/question/?difficulty=${currentDifficulty}`)
            .then(r => {
                if (!r.ok) throw new Error('请求失败');
                return r.json();
            })
            .then(data => {
                if (data.error) {
                    showToast(data.error);
                    return;
                }
                renderQuestion(data, 'game-snippet', 'game-options', handleAnswer);
                startTimer();
            })
            .catch(err => {
                showToast('加载题目失败，请检查是否已登录');
                console.error(err);
            });
    }

    function renderQuestion(data, snippetId, optionsId, answerHandler) {
        document.getElementById(snippetId).textContent = data.snippet;

        const optionsEl = document.getElementById(optionsId);
        optionsEl.innerHTML = '';
        data.options.forEach(opt => {
            const btn = document.createElement('button');
            btn.className = 'game-option-btn';
            btn.textContent = opt.name;
            btn.dataset.id = opt.id;
            btn.addEventListener('click', () => answerHandler(data, opt));
            optionsEl.appendChild(btn);
        });
    }

    function startTimer() {
        startTime = Date.now();
        const timerEl = document.getElementById('game-timer');
        if (timerInterval) clearInterval(timerInterval);
        timerInterval = setInterval(() => {
            const elapsed = (Date.now() - startTime) / 1000;
            timerEl.textContent = `${elapsed.toFixed(1)}s`;
        }, 100);
    }

    function handleAnswer(roundData, chosenOption) {
        const timeMs = Date.now() - startTime;
        totalAnswerTimeMs += timeMs;
        if (timerInterval) clearInterval(timerInterval);

        // Disable all buttons immediately (loading state)
        const optionsEl = document.getElementById('game-options');
        optionsEl.querySelectorAll('.game-option-btn').forEach(btn => {
            btn.disabled = true;
        });
        const chosenBtn = optionsEl.querySelector(`[data-id="${chosenOption.id}"]`);
        chosenBtn.classList.add('selected');

        // Submit answer to server
        authFetch('/api/game/answer/', {
            method: 'POST',
            body: JSON.stringify({
                round_id: roundData.round_id,
                answer_song_id: chosenOption.id,
                time_ms: timeMs,
            }),
        })
        .then(r => r.json())
        .then(result => {
            sessionRoundIds.push(roundData.round_id);
            // Highlight correct answer now that server confirmed it
            const correctId = result.correct_song_id;
            optionsEl.querySelectorAll('.game-option-btn').forEach(btn => {
                if (parseInt(btn.dataset.id) === correctId) {
                    btn.classList.add('correct');
                }
            });
            if (chosenOption.id !== correctId) {
                chosenBtn.classList.add('wrong');
            }

            // Show feedback
            const feedbackEl = document.getElementById('game-feedback');
            if (result.correct) {
                correctCount++;
                currentStreak++;
                if (currentStreak > maxStreak) maxStreak = currentStreak;
                totalScore += result.score_earned;
                feedbackEl.innerHTML = `
                    <div class="feedback-correct">
                        <span class="feedback-icon">✓</span>
                        <span>正确！+${result.score_earned}分</span>
                    </div>
                `;
            } else {
                currentStreak = 0;
                feedbackEl.innerHTML = `
                    <div class="feedback-wrong">
                        <span class="feedback-icon">✗</span>
                        <span>错误！正确答案是：${result.correct_song_name}</span>
                    </div>
                `;
            }
            feedbackEl.classList.remove('hidden');

            // Next round or summary
            setTimeout(() => {
                if (currentRound >= totalRounds) {
                    showSummary();
                } else {
                    loadQuestion();
                }
            }, 1500);
        });
    }

    function showSummary() {
        gameActive = false;
        questionSection.classList.add('hidden');
        summarySection.classList.remove('hidden');

        // Calculate single-game score
        const accuracy = totalRounds > 0 ? correctCount / totalRounds : 0;
        const diffCoef = { easy: 0.8, medium: 1.0, hard: 1.2 }[currentDifficulty] || 1.0;
        const avgTime = correctCount > 0 ? totalAnswerTimeMs / correctCount : 0;
        const speedCoef = avgTime < 3000 ? 1.2 : avgTime < 6000 ? 1.0 : avgTime < 10000 ? 0.8 : 0.6;
        const countCoef = totalRounds / 5;
        const gameScore = Math.round(accuracy * diffCoef * speedCoef * countCoef * 100);

        document.getElementById('summary-score').textContent = gameScore;
        document.getElementById('summary-correct').textContent = `${correctCount}/${totalRounds}`;
        document.getElementById('summary-streak').textContent = maxStreak;

        loadUserStats();
    }

    document.getElementById('play-again-btn').addEventListener('click', () => {
        summarySection.classList.add('hidden');
        difficultySection.classList.remove('hidden');
    });

    // ==========================================
    // Daily Challenge
    // ==========================================
    function loadDaily() {
        const loadingEl = document.getElementById('daily-loading');
        const questionEl = document.getElementById('daily-question');
        const doneEl = document.getElementById('daily-done');

        loadingEl.classList.remove('hidden');
        questionEl.classList.add('hidden');
        doneEl.classList.add('hidden');

        authFetch('/api/game/daily/')
            .then(r => r.json())
            .then(data => {
                loadingEl.classList.add('hidden');

                if (data.already_answered) {
                    doneEl.classList.remove('hidden');
                    document.getElementById('daily-result').innerHTML = `
                        <p style="font-size:1.1rem;margin-bottom:0.5rem">
                            ${data.was_correct ? '你今天答对了！' : '今天答错了，明天再来！'}
                        </p>
                        <p style="color:#8a86a0">正确答案：${data.correct_song_name}</p>
                    `;
                    return;
                }

                questionEl.classList.remove('hidden');
                const snippetEl = document.getElementById('daily-snippet');
                snippetEl.textContent = data.snippet;

                const optionsEl = document.getElementById('daily-options');
                optionsEl.innerHTML = '';
                document.getElementById('daily-feedback').classList.add('hidden');

                const dailyStartTime = Date.now();

                data.options.forEach(opt => {
                    const btn = document.createElement('button');
                    btn.className = 'game-option-btn';
                    btn.textContent = opt.name;
                    btn.dataset.id = opt.id;
                    btn.addEventListener('click', () => {
                        const timeMs = Date.now() - dailyStartTime;

                        optionsEl.querySelectorAll('.game-option-btn').forEach(b => b.disabled = true);

                        authFetch('/api/game/daily/submit/', {
                            method: 'POST',
                            body: JSON.stringify({
                                answer_song_id: opt.id,
                                time_ms: timeMs,
                            }),
                        })
                        .then(r => r.json())
                        .then(result => {
                            // Highlight correct/wrong AFTER server confirms
                            optionsEl.querySelectorAll('.game-option-btn').forEach(b => {
                                if (parseInt(b.dataset.id) === result.correct_song_id) {
                                    b.classList.add('correct');
                                }
                            });
                            const chosenBtn = optionsEl.querySelector(`[data-id="${opt.id}"]`);
                            if (!result.correct) {
                                chosenBtn.classList.add('wrong');
                            }

                            const feedbackEl = document.getElementById('daily-feedback');
                            if (result.correct) {
                                feedbackEl.innerHTML = `
                                    <div class="feedback-correct">
                                        <span class="feedback-icon">✓</span>
                                        <span>恭喜答对！+${result.score_earned}分</span>
                                    </div>
                                `;
                            } else {
                                feedbackEl.innerHTML = `
                                    <div class="feedback-wrong">
                                        <span class="feedback-icon">✗</span>
                                        <span>答错了！正确答案：${result.correct_song_name}</span>
                                    </div>
                                `;
                            }
                            feedbackEl.classList.remove('hidden');
                            loadUserStats();
                        });
                    });
                    optionsEl.appendChild(btn);
                });
            });
    }

    // ==========================================
    // Leaderboard
    // ==========================================
    function loadLeaderboard() {
        const listEl = document.getElementById('leaderboard-list');
        const loadingEl = document.getElementById('leaderboard-loading');

        loadingEl.style.display = '';
        listEl.innerHTML = '';

        fetch('/api/game/leaderboard/')
            .then(r => r.json())
            .then(data => {
                loadingEl.style.display = 'none';
                const entries = data.leaderboard || [];

                if (entries.length === 0) {
                    listEl.innerHTML = '<p style="text-align:center;color:#8a86a0;padding:2rem">暂无记录</p>';
                    return;
                }

                entries.forEach(entry => {
                    const item = document.createElement('div');
                    item.className = `leaderboard-item ${entry.rank <= 3 ? 'leaderboard-top' : ''}`;
                    const rankIcon = entry.rank === 1 ? '🥇' : entry.rank === 2 ? '🥈' : entry.rank === 3 ? '🥉' : `#${entry.rank}`;
                    const diffLabel = {easy: '简单', medium: '中等', hard: '困难'}[entry.difficulty] || entry.difficulty;
                    item.innerHTML = `
                        <span class="lb-rank">${rankIcon}</span>
                        <div class="lb-info">
                            <span class="lb-name">${escHtml(entry.username)}</span>
                            <span class="lb-detail">${diffLabel} · ${entry.question_count}题 · 对${entry.correct_count}题 · ${entry.accuracy}%</span>
                        </div>
                        <span class="lb-score">${entry.score} 分</span>
                    `;
                    listEl.appendChild(item);
                });
            });
    }

    // ==========================================
    // User Stats
    // ==========================================
    function loadUserStats() {
        authFetch('/api/game/score/')
            .then(r => r.json())
            .then(data => {
                userStatsEl.classList.remove('hidden');
                document.getElementById('user-total-score').textContent = data.total_score;
                document.getElementById('user-accuracy').textContent = `${data.accuracy}%`;
                document.getElementById('user-streak').textContent = data.streak;
                document.getElementById('user-rank').textContent = `#${data.rank}`;
            });
    }

    // Load stats on page load
    loadUserStats();

    // ==========================================
    // Helpers
    // ==========================================
    function escHtml(str) {
        const d = document.createElement('div');
        d.textContent = str;
        return d.innerHTML;
    }
}

});
