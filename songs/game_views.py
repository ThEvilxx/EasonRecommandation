import json
import random
from datetime import date

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import DailyChallenge, GameRound, GameScore, Song
from .utils import (
    calculate_score,
    generate_game_round,
    get_wrong_answers,
    get_user_stats,
    summarize_game_scores,
)


def _round_to_dict(game_round, include_answer=False):
    """Convert a GameRound to a dict for API response."""
    wrong = get_wrong_answers(game_round.song, 3)
    options = [{'id': game_round.song.id, 'name': game_round.song.name}]
    for w in wrong:
        options.append({'id': w.id, 'name': w.name})
    random.shuffle(options)

    result = {
        'round_id': game_round.id,
        'snippet': game_round.snippet,
        'difficulty': game_round.difficulty,
        'options': options,
    }
    if include_answer:
        result['correct_song_id'] = game_round.song.id
        result['correct_song_name'] = game_round.song.name
    return result


@login_required
@require_http_methods(["GET"])
def game_question(request):
    """GET: get a random game question. ?difficulty=easy|medium|hard"""
    difficulty = request.GET.get('difficulty', 'medium')
    if difficulty not in ('easy', 'medium', 'hard'):
        difficulty = 'medium'

    game_round = generate_game_round(difficulty)
    if not game_round:
        return JsonResponse({'error': '无法生成题目，请稍后重试'}, status=500)

    return JsonResponse(_round_to_dict(game_round))


@login_required
@require_http_methods(["POST"])
def game_answer(request):
    """POST: submit an answer. {round_id, answer_song_id, time_ms}"""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    round_id = data.get('round_id')
    answer_song_id = data.get('answer_song_id')
    time_ms = max(500, min(int(data.get('time_ms', 10000)), 60000))

    if not round_id or not answer_song_id:
        return JsonResponse({'error': '缺少必要参数'}, status=400)

    try:
        game_round = GameRound.objects.select_related('song').get(pk=round_id)
    except (GameRound.DoesNotExist, ValueError):
        return JsonResponse({'error': '题目不存在'}, status=404)

    # Check if user already answered this round
    existing = GameScore.objects.filter(user=request.user, round=game_round).first()
    if existing:
        return JsonResponse({'error': '你已经回答过这道题了'}, status=400)

    is_correct = (answer_song_id == game_round.song.id)
    score = calculate_score(game_round.difficulty, time_ms, is_correct)

    # Save score
    GameScore.objects.create(
        user=request.user,
        round=game_round,
        is_correct=is_correct,
        answer_time_ms=time_ms,
    )

    # Get updated stats
    stats = get_user_stats(request.user)

    return JsonResponse({
        'correct': is_correct,
        'correct_song_id': game_round.song.id,
        'correct_song_name': game_round.song.name,
        'score_earned': score,
        'total_score': stats['total_score'],
        'streak': stats['streak'],
    })


@login_required
@require_http_methods(["POST"])
def game_cancel(request):
    """POST: cancel a game session — delete all scores from this session."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)
    round_ids = data.get('round_ids', [])
    if round_ids:
        GameScore.objects.filter(user=request.user, round_id__in=round_ids).delete()
    return JsonResponse({'ok': True})


@login_required
@require_http_methods(["POST"])
def game_clear(request):
    """POST: clear all scores — called when starting a new game."""
    GameScore.objects.filter(user=request.user).delete()
    return JsonResponse({'ok': True})


@login_required
@require_http_methods(["GET"])
def game_score(request):
    """GET: get user's game statistics."""
    stats = get_user_stats(request.user)

    # Calculate rank by single-game score
    user_summary = summarize_game_scores(
        list(GameScore.objects.filter(user=request.user).select_related('round'))
    )
    if user_summary and user_summary['score'] > 0:
        stats['game_score'] = user_summary['score']

        # Rank: count how many users have a higher single-game score
        all_scores = list(
            GameScore.objects.select_related('round').order_by('user_id', '-answered_at')
        )
        user_best = {}
        for s in all_scores:
            if s.user_id not in user_best:
                user_best[s.user_id] = []
            user_best[s.user_id].append(s)

        scores_list = []
        for uid, scores in user_best.items():
            summary = summarize_game_scores(scores)
            if summary and summary['score'] > 0:
                scores_list.append((uid, summary['score']))

        scores_list.sort(key=lambda x: x[1], reverse=True)
        rank = next((i + 1 for i, (uid, _) in enumerate(scores_list) if uid == request.user.id), len(scores_list) + 1)
        stats['rank'] = rank
    else:
        stats['game_score'] = 0
        stats['rank'] = '无'

    return JsonResponse(stats)


@require_http_methods(["GET"])
def game_leaderboard(request):
    """GET: top 20 players by single-game score (most recent game only)."""
    from django.contrib.auth import get_user_model
    User = get_user_model()

    # Fetch all scores grouped by user, prefetch round for difficulty
    all_scores = list(
        GameScore.objects
        .select_related('round__song', 'user__profile')
        .order_by('-answered_at')
    )

    # Group by user — each user has at most one game's scores
    user_scores = {}
    for s in all_scores:
        user_scores.setdefault(s.user_id, []).append(s)

    # Calculate single-game score for each user
    entries = []
    for uid, scores in user_scores.items():
        summary = summarize_game_scores(scores)
        if summary is None or summary['score'] == 0:
            continue
        user = scores[0].user
        entries.append({
            'user_id': uid,
            'username': user.profile.nickname or user.username,
            **summary,
        })

    # Sort by score descending, take top 20
    entries.sort(key=lambda e: e['score'], reverse=True)
    entries = entries[:20]

    # Assign ranks
    data = []
    for i, e in enumerate(entries):
        data.append({
            'rank': i + 1,
            'username': e['username'],
            'score': e['score'],
            'difficulty': e['difficulty'],
            'question_count': e['question_count'],
            'correct_count': e['correct_count'],
            'accuracy': e['accuracy'],
            'avg_time_ms': e['avg_time_ms'],
        })

    return JsonResponse({'leaderboard': data})


@login_required
@require_http_methods(["GET"])
def game_daily(request):
    """GET: today's challenge question."""
    today = date.today()

    # Get or create today's challenge
    challenge = DailyChallenge.objects.filter(date=today).first()
    if not challenge:
        daily_round = _pick_daily_round()
        if not daily_round:
            return JsonResponse({'error': '暂无可用题目，请稍后重试'}, status=503)
        challenge = DailyChallenge.objects.create(date=today, round=daily_round)

    # Check if user already answered
    existing = GameScore.objects.filter(
        user=request.user,
        round=challenge.round,
    ).first()

    result = _round_to_dict(challenge.round, include_answer=bool(existing))
    result['already_answered'] = bool(existing)
    if existing:
        result['was_correct'] = existing.is_correct

    return JsonResponse(result)


@login_required
@require_http_methods(["POST"])
def game_daily_submit(request):
    """POST: submit daily challenge answer. {answer_song_id, time_ms}"""
    today = date.today()

    try:
        challenge = DailyChallenge.objects.get(date=today)
    except DailyChallenge.DoesNotExist:
        return JsonResponse({'error': '今日挑战不存在'}, status=404)

    # Check if already answered
    existing = GameScore.objects.filter(
        user=request.user,
        round=challenge.round,
    ).first()
    if existing:
        return JsonResponse({'error': '你已经完成今日挑战了'}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    answer_song_id = data.get('answer_song_id')
    time_ms = max(500, min(int(data.get('time_ms', 10000)), 60000))

    if not answer_song_id:
        return JsonResponse({'error': '缺少答案'}, status=400)

    is_correct = (answer_song_id == challenge.round.song.id)
    score = calculate_score(challenge.round.difficulty, time_ms, is_correct)

    GameScore.objects.create(
        user=request.user,
        round=challenge.round,
        is_correct=is_correct,
        answer_time_ms=time_ms,
    )

    stats = get_user_stats(request.user)

    return JsonResponse({
        'correct': is_correct,
        'correct_song_id': challenge.round.song.id,
        'correct_song_name': challenge.round.song.name,
        'score_earned': score,
        'total_score': stats['total_score'],
        'streak': stats['streak'],
    })


def _pick_daily_round():
    """Pick a round for daily challenge - use a high popularity song."""
    popular_songs = list(
        Song.objects
        .filter(popularity__gte=50)
        .exclude(lyrics_text='')
        .order_by('-popularity')[:50]
    )

    if not popular_songs:
        popular_songs = list(Song.objects.exclude(lyrics_text='').order_by('?')[:10])

    if not popular_songs:
        return None

    song = random.choice(popular_songs)
    from .utils import extract_snippet, parse_lrc_lyrics
    lines = parse_lrc_lyrics(song.lyrics_text)
    if len(lines) < 2:
        return None

    snippet = extract_snippet(song.lyrics_text, 2)
    return GameRound.objects.create(
        song=song,
        snippet=snippet,
        difficulty='medium',
    )
