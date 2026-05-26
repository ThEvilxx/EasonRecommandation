document.addEventListener('DOMContentLoaded', () => {
    const COLORS = ['#4a1a6b', '#6b3fa0', '#8b5fc0', '#ff6b6b', '#ff8e8e', '#ffb4b4', '#2d1b69', '#9b6fd0'];
    const GRADIENT_PAIRS = [
        ['#4a1a6b', '#6b3fa0'], ['#6b3fa0', '#8b5fc0'], ['#2d1b69', '#4a1a6b'],
        ['#ff6b6b', '#ff8e8e'], ['#8b5fc0', '#c4a6e8'], ['#4a1a6b', '#9b6fd0'],
    ];

    // Shared chart defaults
    const fontFamily = "'Noto Sans SC', sans-serif";
    const gridColor = 'rgba(74,26,107,0.1)';
    const tickColor = '#6a6680';

    // Click-to-zoom
    document.querySelectorAll('.chart-container, .chart-container-wide, .stats-card canvas').forEach(function(el) {
        el.style.cursor = 'pointer';
        el.addEventListener('click', function(e) {
            var canvas = el.querySelector('canvas') || (el.tagName === 'CANVAS' ? el : null);
            if (!canvas) return;
            var img = document.createElement('img');
            img.src = canvas.toDataURL('image/png');
            var overlay = document.createElement('div');
            overlay.className = 'chart-zoom-overlay';
            overlay.innerHTML = '<span class="zoom-hint">点击任意处关闭</span>';
            overlay.appendChild(img);
            overlay.addEventListener('click', function() { overlay.remove(); });
            document.addEventListener('keydown', function esc(e) { if (e.key === 'Escape') { overlay.remove(); document.removeEventListener('keydown', esc); } });
            document.body.appendChild(overlay);
        });
    });

    // ==========================================
    // Word Cloud (denser, larger)
    // ==========================================
    fetch('/api/stats/wordcloud/')
        .then(r => r.json())
        .then(data => {
            document.getElementById('wordcloud-loading').style.display = 'none';
            const canvas = document.getElementById('wordcloud-canvas');
            canvas.style.display = 'block';
            canvas.width = 900;
            canvas.height = 500;

            if (!data.words || !data.words.length) return;

            const list = data.words.map(w => [w.word, w.weight]);
            const maxWeight = data.words[0].weight;

            WordCloud(canvas, {
                list: list,
                gridSize: 6,
                weightFactor: function(weight) {
                    return Math.max(14, (weight / maxWeight) * 72);
                },
                fontFamily: 'Noto Sans SC, sans-serif',
                color: function() {
                    return COLORS[Math.floor(Math.random() * COLORS.length)];
                },
                backgroundColor: 'transparent',
                rotateRatio: 0.3,
                minRotation: -Math.PI / 8,
                maxRotation: Math.PI / 8,
            });
        });

    // ==========================================
    // Career Timeline → Gradient Bar Chart
    // ==========================================
    fetch('/api/stats/timeline/')
        .then(r => r.json())
        .then(data => {
            if (!data.albums || !data.albums.length) return;

            var ctx = document.getElementById('timeline-chart').getContext('2d');

            // Create gradient for tooltip context
            var gradient = ctx.createLinearGradient(0, 0, 0, 400);
            gradient.addColorStop(0, 'rgba(74,26,107,0.85)');
            gradient.addColorStop(1, 'rgba(107,63,160,0.3)');

            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.albums.map(a => a.year),
                    datasets: [{
                        label: '平均热度',
                        data: data.albums.map(a => a.avg_popularity),
                        backgroundColor: data.albums.map(function(_, i) {
                            var pair = GRADIENT_PAIRS[i % GRADIENT_PAIRS.length];
                            var g = ctx.createLinearGradient(0, 0, 0, 400);
                            g.addColorStop(0, pair[0] + 'cc');
                            g.addColorStop(1, pair[1] + '44');
                            return g;
                        }),
                        borderColor: data.albums.map(function(_, i) {
                            return GRADIENT_PAIRS[i % GRADIENT_PAIRS.length][0];
                        }),
                        borderWidth: 1,
                        borderRadius: 6,
                        borderSkipped: false,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function(ctx) {
                                    var a = data.albums[ctx.dataIndex];
                                    return a.name + ' — 热度 ' + a.avg_popularity + ' (' + a.song_count + '首)';
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            title: { display: true, text: '发行年份', color: '#5a5672', font: { size: 15, family: fontFamily } },
                            grid: { display: false },
                            ticks: { color: tickColor, font: { size: 13, family: fontFamily }, maxRotation: 0 },
                        },
                        y: {
                            title: { display: true, text: '平均热度', color: '#5a5672', font: { size: 15, family: fontFamily } },
                            grid: { color: gridColor },
                            ticks: { color: tickColor, font: { size: 13, family: fontFamily } },
                            min: 0, max: 100,
                        },
                    },
                },
            });
        });

    // ==========================================
    // Style Distribution → Larger Radar
    // ==========================================
    fetch('/api/stats/styles/')
        .then(r => r.json())
        .then(data => {
            if (!data.styles || !data.styles.length) return;

            var ctx = document.getElementById('style-chart').getContext('2d');
            new Chart(ctx, {
                type: 'radar',
                data: {
                    labels: data.styles.map(s => s.name),
                    datasets: [{
                        label: '歌曲数量',
                        data: data.styles.map(s => s.count),
                        backgroundColor: 'rgba(107,63,160,0.2)',
                        borderColor: '#6b3fa0',
                        borderWidth: 2.5,
                        pointBackgroundColor: '#4a1a6b',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2.5,
                        pointRadius: 6,
                        pointHoverRadius: 9,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        r: {
                            grid: { color: gridColor },
                            angleLines: { color: gridColor },
                            pointLabels: {
                                color: '#4a3a5e',
                                font: { size: 14, family: fontFamily, weight: '500' },
                            },
                            ticks: {
                                color: tickColor,
                                backdropColor: 'transparent',
                                font: { size: 12, family: fontFamily },
                                stepSize: 100,
                            },
                        },
                    },
                },
            });
        });

    // ==========================================
    // Album Popularity → Gradient Line
    // ==========================================
    fetch('/api/stats/album-popularity/')
        .then(r => r.json())
        .then(data => {
            if (!data.albums || !data.albums.length) return;

            var ctx = document.getElementById('popularity-chart').getContext('2d');

            var grad = ctx.createLinearGradient(0, 0, 0, 400);
            grad.addColorStop(0, 'rgba(74,26,107,0.25)');
            grad.addColorStop(1, 'rgba(74,26,107,0.02)');

            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.albums.map(a => a.name.substring(0, 8)),
                    datasets: [{
                        label: '平均热度',
                        data: data.albums.map(a => a.avg_popularity),
                        borderColor: '#4a1a6b',
                        backgroundColor: grad,
                        borderWidth: 3,
                        fill: true,
                        tension: 0.35,
                        pointBackgroundColor: data.albums.map(function(_, i) {
                            return GRADIENT_PAIRS[i % GRADIENT_PAIRS.length][0];
                        }),
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        pointRadius: 6,
                        pointHoverRadius: 10,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: { intersect: false, mode: 'index' },
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function(ctx) {
                                    var a = data.albums[ctx.dataIndex];
                                    return a.name + ' — 平均热度 ' + a.avg_popularity + ' (' + a.song_count + '首)';
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: { color: gridColor },
                            ticks: {
                                color: tickColor,
                                maxRotation: 35,
                                font: { size: 13, family: fontFamily },
                            },
                        },
                        y: {
                            grid: { color: gridColor },
                            ticks: { color: tickColor, font: { size: 13, family: fontFamily } },
                            min: 0, max: 100,
                        },
                    },
                },
            });
        });

});
