document.addEventListener('DOMContentLoaded', function() {
    var input = document.getElementById('feedback-input');
    var submitBtn = document.getElementById('feedback-submit');
    var countEl = document.getElementById('feedback-count');
    var msgEl = document.getElementById('feedback-msg');
    var listEl = document.getElementById('feedback-list');
    var formWrap = document.getElementById('feedback-form-wrap');
    var loginHint = document.getElementById('feedback-login-hint');

    // Wait for auth
    window.authReady.then(function(user) {
        if (user) {
            formWrap.classList.remove('hidden');
        } else {
            loginHint.classList.remove('hidden');
        }
    });

    // Char count
    if (input) {
        input.addEventListener('input', function() {
            countEl.textContent = input.value.length + ' / 1000';
        });
    }

    // Submit
    if (submitBtn) {
        submitBtn.addEventListener('click', function() {
            var content = input.value.trim();
            if (!content) return showMsg('请输入内容', true);
            if (content.length > 1000) return showMsg('内容不能超过1000字', true);

            submitBtn.disabled = true;
            submitBtn.textContent = '提交中...';

            authFetch('/api/feedback/submit/', {
                method: 'POST',
                body: JSON.stringify({ content: content }),
            })
            .then(function(r) { return r.json(); })
            .then(function(data) {
                submitBtn.disabled = false;
                submitBtn.textContent = '提交反馈';
                if (data.error) {
                    showMsg(data.error, true);
                } else {
                    showMsg(data.message, false);
                    input.value = '';
                    countEl.textContent = '0 / 1000';
                    loadList();
                }
            })
            .catch(function() {
                submitBtn.disabled = false;
                submitBtn.textContent = '提交反馈';
                showMsg('网络错误，请稍后再试', true);
            });
        });
    }

    function showMsg(msg, isError) {
        if (!msgEl) return;
        msgEl.textContent = msg;
        msgEl.className = 'feedback-msg ' + (isError ? 'feedback-msg-error' : 'feedback-msg-ok');
        msgEl.classList.remove('hidden');
        setTimeout(function() { msgEl.classList.add('hidden'); }, 4000);
    }

    // Load approved feedbacks
    function loadList() {
        fetch('/api/feedback/list/')
            .then(function(r) { return r.json(); })
            .then(function(data) {
                var items = data.feedbacks || [];
                if (items.length === 0) {
                    listEl.innerHTML = '<p class="feedback-empty">暂无公开留言</p>';
                    return;
                }
                listEl.innerHTML = items.map(function(f) {
                    return '<div class="feedback-item">' +
                        '<div class="feedback-item-header">' +
                            '<span class="feedback-user">' + escHtml(f.username) + '</span>' +
                            '<span class="feedback-time">' + f.created_at + '</span>' +
                        '</div>' +
                        '<p class="feedback-content">' + escHtml(f.content) + '</p>' +
                    '</div>';
                }).join('');
            })
            .catch(function() {
                listEl.innerHTML = '<p class="feedback-empty">加载失败</p>';
            });
    }

    loadList();
});
