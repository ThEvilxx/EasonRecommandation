document.addEventListener('DOMContentLoaded', () => {
    // DOM refs
    const yearMin = document.getElementById('year-min');
    const yearMax = document.getElementById('year-max');
    const yearDisplay = document.getElementById('year-display');
    const albumInput = document.getElementById('album-filter');
    const albumSuggestions = document.getElementById('album-suggestions');
    const styleChips = document.getElementById('style-chips');
    const popMin = document.getElementById('popularity-min');
    const popMax = document.getElementById('popularity-max');
    const popDisplay = document.getElementById('popularity-display');
    const keywordInput = document.getElementById('keyword');
    const searchBtn = document.getElementById('search-btn');
    const resetBtn = document.getElementById('reset-btn');
    const songList = document.getElementById('song-list');
    const resultCount = document.getElementById('result-count');
    const loadingEl = document.getElementById('loading');
    const modal = document.getElementById('modal');

    // Style tag → emoji mapping
    const STYLE_ICONS = {
        // 情感基调
        '伤感/释怀': '🥀', '温暖/治愈': '🌻', '孤独/疏离': '🌙',
        '癫狂/神经质': '🤪', '戏谑/嘲讽': '😏', '虚无/淡然': '🍂',
        // 主题题材
        '爱情百态': '💕', '人生哲理/宿命': '🔮', '社会观察/讽刺': '🎭',
        '市井群像/小人物': '🏘️', '自我探索/心理学': '🧠',
        // 曲风倾向
        '都市抒情': '🌃', '英伦摇滚': '🎸', '复古/电子': '💿',
        '百老汇/戏剧化': '🎪', '不插电/民谣': '🪕',
        // 词人流派
        '林夕': '✍️', '黄伟文': '🖊️', '其他': '📝',
        // 语种语境
        '粤语': '🀄', '国语': '🗣️',
    };

    // Default tags (shown when API returns empty)
    const DEFAULT_TAGS = [
        // 情感基调
        { name: '伤感/释怀', category: 'emotion', icon: '🥀' },
        { name: '温暖/治愈', category: 'emotion', icon: '🌻' },
        { name: '孤独/疏离', category: 'emotion', icon: '🌙' },
        { name: '癫狂/神经质', category: 'emotion', icon: '🤪' },
        { name: '戏谑/嘲讽', category: 'emotion', icon: '😏' },
        { name: '虚无/淡然', category: 'emotion', icon: '🍂' },
        // 主题题材
        { name: '爱情百态', category: 'theme', icon: '💕' },
        { name: '人生哲理/宿命', category: 'theme', icon: '🔮' },
        { name: '社会观察/讽刺', category: 'theme', icon: '🎭' },
        { name: '市井群像/小人物', category: 'theme', icon: '🏘️' },
        { name: '自我探索/心理学', category: 'theme', icon: '🧠' },
        // 曲风倾向
        { name: '都市抒情', category: 'genre', icon: '🌃' },
        { name: '英伦摇滚', category: 'genre', icon: '🎸' },
        { name: '复古/电子', category: 'genre', icon: '💿' },
        { name: '百老汇/戏剧化', category: 'genre', icon: '🎪' },
        { name: '不插电/民谣', category: 'genre', icon: '🪕' },
        // 词人流派
        { name: '林夕', category: 'lyricist', icon: '✍️' },
        { name: '黄伟文', category: 'lyricist', icon: '🖊️' },
        // 语种语境
        { name: '粤语', category: 'language', icon: '🀄' },
        { name: '国语', category: 'language', icon: '🗣️' },
    ];

    let allAlbums = [];

    // ==========================================
    // Dual-range slider proximity detection
    // ==========================================
    function setupDualRange(minEl, maxEl, updateFn) {
        const container = minEl.parentElement;

        function getClosestSlider(e) {
            const rect = container.getBoundingClientRect();
            const ratio = (e.clientX - rect.left) / rect.width;
            const pos = ratio * (+minEl.max - +minEl.min) + +minEl.min;
            const distMin = Math.abs(pos - +minEl.value);
            const distMax = Math.abs(pos - +maxEl.value);
            return distMin <= distMax ? minEl : maxEl;
        }

        function activateSlider(el) {
            minEl.classList.remove('active-slider');
            maxEl.classList.remove('active-slider');
            el.classList.add('active-slider');
        }

        container.addEventListener('pointerdown', e => {
            if (e.target === minEl || e.target === maxEl) {
                activateSlider(e.target);
                return;
            }
            // Click on track: activate closest slider
            const closest = getClosestSlider(e);
            activateSlider(closest);
            // Forward the click to set value
            const rect = container.getBoundingClientRect();
            const ratio = (e.clientX - rect.left) / rect.width;
            const range = +closest.max - +closest.min;
            const newVal = Math.round(+closest.min + ratio * range);
            closest.value = Math.max(+closest.min, Math.min(+closest.max, newVal));
            closest.dispatchEvent(new Event('input'));
            closest.focus();
        });

        container.addEventListener('pointermove', e => {
            if (e.buttons === 0) {
                // Hovering: activate closest
                activateSlider(getClosestSlider(e));
            }
        });

        minEl.addEventListener('input', updateFn);
        maxEl.addEventListener('input', updateFn);
    }

    // ==========================================
    // Init: load albums & styles
    // ==========================================
    // Load albums for year slider
    fetch('/api/albums/').then(r => r.json()).then(albumData => {
        allAlbums = albumData.albums;
        const years = [...new Set(
            allAlbums.map(a => a.year).filter(Boolean)
        )].sort((a, b) => a - b);

        if (years.length) {
            yearMin.min = years[0];
            yearMax.min = years[0];
            yearMin.max = years[years.length - 1];
            yearMax.max = years[years.length - 1];
            yearMin.value = years[0];
            yearMax.value = years[years.length - 1];
            updateYearDisplay();
        }
    }).catch(() => {});

    // Load style chips (independent of albums)
    fetch('/api/styles/').then(r => r.json()).then(styleData => {
        renderStyleChips(styleData.styles.length ? styleData.styles : DEFAULT_TAGS);
    }).catch(() => {
        renderStyleChips(DEFAULT_TAGS);
    });

    // Setup dual-range sliders
    setupDualRange(popMin, popMax, updatePopDisplay);
    setupDualRange(yearMin, yearMax, updateYearDisplay);

    function updateYearDisplay() {
        const lo = Math.min(+yearMin.value, +yearMax.value);
        const hi = Math.max(+yearMin.value, +yearMax.value);
        yearDisplay.textContent = `${lo} - ${hi}`;
    }

    function updatePopDisplay() {
        const lo = Math.min(+popMin.value, +popMax.value);
        const hi = Math.max(+popMin.value, +popMax.value);
        popDisplay.textContent = `${lo} - ${hi}`;
    }

    function renderStyleChips(tags) {
        const filterCategories = ['emotion', 'theme', 'genre'];
        const categoryLabels = {
            'emotion': '情感基调', 'theme': '主题题材', 'genre': '曲风倾向',
            'lyricist': '词人流派', 'language': '语种语境'
        };
        styleChips.innerHTML = '';
        filterCategories.forEach(cat => {
            const catTags = tags.filter(s => (s.category || '') === cat);
            if (catTags.length === 0) return;
            const label = document.createElement('div');
            label.className = 'style-category-label';
            label.textContent = categoryLabels[cat];
            styleChips.appendChild(label);
            catTags.forEach(s => {
                const name = s.name || s;
                const icon = STYLE_ICONS[name] || '🎵';
                const card = document.createElement('div');
                card.className = 'style-card';
                card.dataset.name = name;
                card.innerHTML = `<span class="card-icon">${icon}</span><span class="card-name">${name}</span>`;
                card.addEventListener('click', () => card.classList.toggle('active'));
                styleChips.appendChild(card);
            });
        });
    }

    // ==========================================
    // Album search autocomplete
    // ==========================================
    let selectedAlbumId = null;
    let debounceTimer = null;

    albumInput.addEventListener('input', () => {
        selectedAlbumId = null;
        clearTimeout(debounceTimer);
        const q = albumInput.value.trim().toLowerCase();
        if (!q) {
            albumSuggestions.classList.add('hidden');
            return;
        }
        debounceTimer = setTimeout(() => {
            const matches = allAlbums.filter(a =>
                a.name.toLowerCase().includes(q)
            ).slice(0, 10);

            if (!matches.length) {
                albumSuggestions.classList.add('hidden');
                return;
            }

            albumSuggestions.innerHTML = matches.map(a =>
                `<div class="album-suggestion" data-id="${a.id}" data-name="${escHtml(a.name)}">
                    <span>${escHtml(a.name)}</span>
                    ${a.year ? `<span class="album-year">${a.year}</span>` : ''}
                </div>`
            ).join('');
            albumSuggestions.classList.remove('hidden');
        }, 200);
    });

    albumSuggestions.addEventListener('click', e => {
        const item = e.target.closest('.album-suggestion');
        if (!item) return;
        selectedAlbumId = +item.dataset.id;
        albumInput.value = item.dataset.name;
        albumSuggestions.classList.add('hidden');
    });

    document.addEventListener('click', e => {
        if (!e.target.closest('.album-search')) {
            albumSuggestions.classList.add('hidden');
        }
    });

    // ==========================================
    // Search
    // ==========================================
    searchBtn.addEventListener('click', doSearch);
    keywordInput.addEventListener('keydown', e => { if (e.key === 'Enter') doSearch(); });

    function doSearch() {
        const params = new URLSearchParams();
        const kw = keywordInput.value.trim();
        if (kw) params.set('keyword', kw);

        const popLo = Math.min(+popMin.value, +popMax.value);
        const popHi = Math.max(+popMin.value, +popMax.value);
        if (popLo > 0) params.set('popularity_min', popLo);
        if (popHi < 100) params.set('popularity_max', popHi);

        const yrLo = Math.min(+yearMin.value, +yearMax.value);
        const yrHi = Math.max(+yearMin.value, +yearMax.value);
        if (yrLo > +yearMin.min) params.set('year_start', yrLo);
        if (yrHi < +yearMax.max) params.set('year_end', yrHi);

        if (selectedAlbumId) {
            params.set('album', selectedAlbumId);
        } else {
            const albumName = albumInput.value.trim();
            if (albumName) params.set('album_name', albumName);
        }

        document.querySelectorAll('.style-card.active').forEach(card => {
            params.append('style', card.dataset.name);
        });

        songList.innerHTML = '';
        resultCount.textContent = '';
        loadingEl.classList.remove('hidden');

        fetch(`/api/songs/?${params}`)
            .then(r => r.json())
            .then(data => {
                loadingEl.classList.add('hidden');
                renderResults(data.songs);
            })
            .catch(() => {
                loadingEl.classList.add('hidden');
                resultCount.textContent = '搜索失败，请重试';
            });
    }

    // ==========================================
    // Render results
    // ==========================================
    function renderResults(songs) {
        songList.innerHTML = '';
        resultCount.textContent = `找到 ${songs.length} 首歌曲`;

        songs.forEach(s => {
            const card = document.createElement('div');
            card.className = 'song-card';
            card.dataset.id = s.id;

            let tagsHTML = '';
            if (s.style_tags && s.style_tags.length) {
                tagsHTML = `<div class="tags">${s.style_tags.map(t => {
                    const name = t.name || t;
                    const cat = t.category || '';
                    return `<span class="tag tag-${cat}">${escHtml(name)}</span>`;
                }).join('')}</div>`;
            }

            card.innerHTML = `
                <h3>${escHtml(s.name)}</h3>
                <div class="album-info">${escHtml(s.album_name || '未知专辑')}${s.album_year ? ` · ${s.album_year}` : ''} · ${formatDuration(s.duration_ms)}</div>
                <div class="popularity-bar"><div class="fill" style="width:${s.popularity}%"></div></div>
                <div class="popularity-text">热度 ${s.popularity}</div>
                ${tagsHTML}
            `;

            card.addEventListener('click', () => openModal(s.id));
            songList.appendChild(card);
        });

        document.querySelector('.results-section').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // ==========================================
    // Reset
    // ==========================================
    resetBtn.addEventListener('click', () => {
        keywordInput.value = '';
        popMin.value = 0;
        popMax.value = 100;
        updatePopDisplay();
        yearMin.value = +yearMin.min;
        yearMax.value = +yearMax.max;
        updateYearDisplay();
        albumInput.value = '';
        selectedAlbumId = null;
        albumSuggestions.classList.add('hidden');
        document.querySelectorAll('.style-card.active').forEach(c => c.classList.remove('active'));
        songList.innerHTML = '';
        resultCount.textContent = '';
    });

    // ==========================================
    // Modal
    // ==========================================
    let currentModalSongId = null;

    function openModal(songId) {
        currentModalSongId = songId;
        fetch(`/api/songs/${songId}/`)
            .then(r => {
                if (!r.ok) throw new Error('请求失败');
                return r.json();
            })
            .then(song => {
                document.getElementById('modal-title').textContent = song.name;

                const playerWrap = document.getElementById('modal-player-wrap');
                const listenBtn = document.getElementById('modal-listen-btn');
                const officialBtn = document.getElementById('modal-official-btn');
                if (song.netease_id) {
                    const playerUrl = `https://music.163.com/outchain/player?type=2&id=${song.netease_id}&auto=0&height=66`;
                    const officialUrl = `https://music.163.com/#/song?id=${song.netease_id}`;
                    if (listenBtn) { listenBtn.style.display = ''; listenBtn.href = playerUrl; }
                    if (officialBtn) { officialBtn.style.display = ''; officialBtn.href = officialUrl; }
                    if (playerWrap) {
                        playerWrap.innerHTML = '';
                        const iframe = document.createElement('iframe');
                        iframe.src = playerUrl;
                        iframe.setAttribute('frameborder', 'no');
                        iframe.setAttribute('width', '100%');
                        iframe.setAttribute('height', '86');
                        playerWrap.appendChild(iframe);
                    }
                } else {
                    if (listenBtn) listenBtn.style.display = 'none';
                    if (officialBtn) officialBtn.style.display = 'none';
                }

                const cover = document.getElementById('modal-cover');
                if (song.album && song.album.cover_url) {
                    cover.src = song.album.cover_url;
                    cover.style.display = '';
                } else {
                    cover.src = '';
                    cover.style.display = 'none';
                }

                document.getElementById('modal-album').textContent =
                    song.album ? `${song.album.name}${song.album.year ? ` (${song.album.year})` : ''}` : '未知专辑';

                document.getElementById('modal-duration').textContent =
                    `时长 ${formatDuration(song.duration_ms)} · 热度 ${song.popularity}`;

                const tagsContainer = document.getElementById('modal-tags');
                tagsContainer.innerHTML = song.style_tags.map(t => {
                    const name = t.name || t;
                    const cat = t.category || '';
                    return `<span class="tag tag-${cat}">${escHtml(name)}</span>`;
                }).join('');

                const lyrics = (song.lyrics || '').replace(/\[\d{2}:\d{2}\.\d{2,3}\]/g, '').trim();
                document.getElementById('modal-lyrics').textContent = lyrics || '暂无歌词';

                modal.classList.remove('hidden');
                document.body.style.overflow = 'hidden';
            })
            .catch(() => {
                if (typeof showToast === 'function') {
                    showToast('加载歌曲信息失败');
                }
            });
    }

    function closeModal() {
        modal.classList.add('hidden');
        document.body.style.overflow = '';
    }

    modal.querySelector('.modal-backdrop').addEventListener('click', closeModal);
    modal.querySelector('.modal-close').addEventListener('click', closeModal);
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && !modal.classList.contains('hidden')) closeModal();
    });

    // ==========================================
    // Helpers
    // ==========================================
    function formatDuration(ms) {
        if (!ms || ms <= 0) return '--:--';
        const s = Math.round(ms / 1000);
        return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
    }

    function escHtml(str) {
        if (!str) return '';
        const d = document.createElement('div');
        d.appendChild(document.createTextNode(str));
        return d.innerHTML;
    }

    // ==========================================
    // Toast notification
    // ==========================================
    function showToast(msg) {
        const existing = document.querySelector('.toast');
        if (existing) existing.remove();
        const t = document.createElement('div');
        t.className = 'toast';
        t.textContent = msg;
        document.body.appendChild(t);
        setTimeout(() => t.remove(), 2000);
    }

    // ==========================================
    // Daily Recommendation
    // ==========================================
    fetch('/api/recommend/daily/')
        .then(r => r.json())
        .then(data => {
            if (data.song) {
                const banner = document.getElementById('daily-banner');
                document.getElementById('daily-song-name').textContent = data.song.name;
                document.getElementById('daily-song-album').textContent =
                    data.song.album_name ? `${data.song.album_name}` : '';
                document.getElementById('daily-play-btn').addEventListener('click', () => {
                    openModal(data.song.id);
                });
                banner.style.display = '';
            }
        });

    // ==========================================
    // ==========================================
    // Similar Songs (modal button)
    // ==========================================
    const similarBtn = document.getElementById('modal-similar-btn');
    if (similarBtn) {
        similarBtn.addEventListener('click', () => {
            if (!currentModalSongId) return;
            closeModal();
            fetch(`/api/recommend/similar/${currentModalSongId}/`)
                .then(r => r.json())
                .then(data => {
                    resultCount.textContent = `相似歌曲推荐`;
                    renderResults(data.songs);
                });
        });
    }

    // ==========================================
    // Toast notification
    // ==========================================

    // ==========================================
    // Favorite
    // ==========================================
    const favBtn = document.getElementById('modal-fav-btn');
    if (favBtn) {
        favBtn.addEventListener('click', () => {
            if (!currentModalSongId || !currentUser) {
                showToast('请先登录');
                return;
            }
            const isFav = favBtn.classList.contains('favorited');
            const url = isFav ? '/api/favorites/remove/' : '/api/favorites/add/';
            authFetch(url, {
                method: 'POST',
                body: JSON.stringify({ song_id: currentModalSongId }),
            })
            .then(r => r.json())
            .then(data => {
                if (data.ok) {
                    favBtn.classList.toggle('favorited');
                    favBtn.textContent = isFav ? '收藏' : '已收藏';
                    showToast(isFav ? '已取消收藏' : '已收藏');
                }
            });
        });

        // Check favorite status when opening modal
        const origOpen = openModal;
        openModal = function(songId) {
            currentModalSongId = songId;
            origOpen(songId);
            // Reset fav button
            favBtn.classList.remove('favorited');
            favBtn.textContent = '收藏';
            if (currentUser) {
                authFetch(`/api/favorites/check/${songId}/`)
                    .then(r => r.json())
                    .then(data => {
                        if (data.is_favorite) {
                            favBtn.classList.add('favorited');
                            favBtn.textContent = '已收藏';
                        }
                    });
            }
        };
    }

    // ==========================================
    // Add to Playlist
    // ==========================================
    const playlistBtn = document.getElementById('modal-playlist-btn');
    if (playlistBtn) {
        playlistBtn.addEventListener('click', () => {
            if (!currentModalSongId || !currentUser) {
                showToast('请先登录');
                return;
            }
            // Fetch user's playlists
            authFetch('/api/playlists/')
                .then(r => r.json())
                .then(data => {
                    const playlists = data.playlists || [];
                    if (playlists.length === 0) {
                        // Create a new playlist
                        const name = prompt('你还没有歌单，输入歌单名称创建一个：');
                        if (!name) return;
                        authFetch('/api/playlists/create/', {
                            method: 'POST',
                            body: JSON.stringify({ name }),
                        })
                        .then(r => r.json())
                        .then(created => {
                            if (created.ok) {
                                addSongToPlaylist(created.playlist.id, currentModalSongId);
                            }
                        });
                        return;
                    }
                    // Show playlist selection
                    const names = playlists.map((p, i) => `${i + 1}. ${p.name} (${p.song_count}首)`).join('\n');
                    const choice = prompt(`选择歌单（输入序号）：\n${names}\n${playlists.length + 1}. 创建新歌单`);
                    if (!choice) return;
                    const idx = parseInt(choice) - 1;
                    if (idx === playlists.length) {
                        const name = prompt('输入新歌单名称：');
                        if (!name) return;
                        authFetch('/api/playlists/create/', {
                            method: 'POST',
                            body: JSON.stringify({ name }),
                        })
                        .then(r => r.json())
                        .then(created => {
                            if (created.ok) {
                                addSongToPlaylist(created.playlist.id, currentModalSongId);
                            }
                        });
                    } else if (idx >= 0 && idx < playlists.length) {
                        addSongToPlaylist(playlists[idx].id, currentModalSongId);
                    }
                });
        });

        function addSongToPlaylist(playlistId, songId) {
            authFetch(`/api/playlists/${playlistId}/add-song/`, {
                method: 'POST',
                body: JSON.stringify({ song_id: songId }),
            })
            .then(r => r.json())
            .then(data => {
                if (data.ok) {
                    showToast(data.created ? '已添加到歌单' : '歌曲已在歌单中');
                }
            });
        }
    }

    // ==========================================
    // Share Link
    // ==========================================
    const shareBtn = document.getElementById('modal-share-btn');
    if (shareBtn) {
        shareBtn.addEventListener('click', () => {
            if (!currentModalSongId) return;
            const url = `${window.location.origin}/song/${currentModalSongId}/`;
            navigator.clipboard.writeText(url).then(() => {
                showToast('链接已复制到剪贴板');
            }).catch(() => {
                // Fallback
                const input = document.createElement('input');
                input.value = url;
                document.body.appendChild(input);
                input.select();
                document.execCommand('copy');
                document.body.removeChild(input);
                showToast('链接已复制到剪贴板');
            });
        });
    }

    // ==========================================
    // Quote Card
    // ==========================================
    const quoteBtn = document.getElementById('modal-quote-btn');
    const quoteModal = document.getElementById('quote-modal');
    const quoteClose = document.getElementById('quote-close');
    const quoteLines = document.getElementById('quote-lines');
    const quoteText = document.getElementById('quote-text');
    const quoteInfo = document.getElementById('quote-info');
    const quoteDownload = document.getElementById('quote-download');
    let currentQuoteSong = null;

    if (quoteBtn && quoteModal) {
        quoteBtn.addEventListener('click', () => {
            if (!currentModalSongId) return;
            // Fetch song details for quote
            fetch(`/api/songs/${currentModalSongId}/`)
                .then(r => r.json())
                .then(song => {
                    currentQuoteSong = song;
                    const lyrics = (song.lyrics || '').replace(/\[\d{2}:\d{2}\.\d{2,3}\]/g, '').trim();
                    const lines = lyrics.split('\n').filter(l => l.trim());

                    quoteLines.innerHTML = lines.map((l, i) =>
                        `<div class="quote-line" data-idx="${i}">${escHtml(l.trim())}</div>`
                    ).join('');

                    // Select first 2 lines by default
                    const lineEls = quoteLines.querySelectorAll('.quote-line');
                    if (lineEls.length > 0) lineEls[0].classList.add('selected');
                    if (lineEls.length > 1) lineEls[1].classList.add('selected');

                    updateQuotePreview();
                    quoteModal.classList.remove('hidden');
                    document.body.style.overflow = 'hidden';
                });
        });

        quoteLines.addEventListener('click', e => {
            const line = e.target.closest('.quote-line');
            if (line) {
                line.classList.toggle('selected');
                updateQuotePreview();
            }
        });

        function updateQuotePreview() {
            const selected = quoteLines.querySelectorAll('.quote-line.selected');
            const text = Array.from(selected).map(el => el.textContent).join('\n');
            quoteText.textContent = text || '点击上方歌词行选择...';
            if (currentQuoteSong) {
                quoteInfo.textContent = `—— ${currentQuoteSong.name}`;
                if (currentQuoteSong.album) {
                    quoteInfo.textContent += ` · ${currentQuoteSong.album.name}`;
                }
            }
        }

        quoteClose.addEventListener('click', () => {
            quoteModal.classList.add('hidden');
            document.body.style.overflow = '';
        });

        quoteModal.querySelector('.modal-backdrop').addEventListener('click', () => {
            quoteModal.classList.add('hidden');
            document.body.style.overflow = '';
        });

        quoteDownload.addEventListener('click', () => {
            const card = document.getElementById('quote-card');
            if (typeof html2canvas !== 'undefined') {
                html2canvas(card, { scale: 2, backgroundColor: null }).then(canvas => {
                    const link = document.createElement('a');
                    link.download = `歌词金句_${currentQuoteSong ? currentQuoteSong.name : 'card'}.png`;
                    link.href = canvas.toDataURL('image/png');
                    link.click();
                });
            } else {
                showToast('html2canvas 加载中，请稍后重试');
            }
        });
    }

    // ==========================================
    // Auto-open song from share link
    // ==========================================
    if (window.__autoOpenSongId) {
        openModal(window.__autoOpenSongId);
    }
    // Handle ?open_song= param from favorites page links
    (function() {
        const p = new URLSearchParams(window.location.search).get('open_song');
        const id = parseInt(p, 10);
        if (p && !isNaN(id) && id > 0) openModal(id);
    })();

});
