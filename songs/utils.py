import random
import re

from .models import Song, GameRound, GameScore


def parse_lrc_lyrics(lrc_text):
    """Strip LRC timestamps and metadata, return clean lyric lines."""
    if not lrc_text:
        return []

    clean = lrc_text

    # 1. Remove LRC metadata tags [ti:], [ar:], [al:], [by:], [offset:], etc.
    clean = re.sub(r'\[(?:ti|ar|al|by|offset|length|re|ve|la|to)[^]]*\].*', '', clean, flags=re.IGNORECASE)

    # 2. Remove timestamps [00:00.00] and [00:00.000]
    clean = re.sub(r'\[\d{2}:\d{2}\.\d{2,3}\]', '', clean)

    # 3. Remove metadata lines — Chinese + English keywords
    metadata_keys = (
        r'作词|作曲|编曲|监制|制作人|填词|谱曲|改编|混音|录音|和声'
        r'|出品人|出品|发行|版权|推广|企划|文案|宣传|经纪|母带'
        r'|吉他|贝斯|贝司|钢琴|键盘|鼓|小提琴|大提琴|中提琴|弦乐'
        r'|二胡|琵琶|古筝|笛子|箫|口琴|手风琴|萨克斯'
        r'|录音室|录音棚|混音室|混音师|录音师|工程师'
        r'|OP|SP|OC|OA|OT|ISRC'
        r'|感谢|鸣谢|致谢|特别|友情|客串|伴唱|合唱|独白|旁白'
        r'|来源|翻译|校对|编辑|整理|上传|制作'
        r'|Production|Producer|Mixed|Recorded|Mastered|Arranged'
        r'|Composed|Lyrics|Music|Vocals|Guitar|Piano|Bass|Drums'
        r'|Strings|Orchestra|Conductor|Engineer|Studio'
        r'|Thank|Thanks|Special|Credits|All rights'
        r'|敬拜|赞美|福音|诗歌|主唱|领唱|演唱'
    )
    clean = re.sub(
        rf'^\s*(?:{metadata_keys})[^\n]*\n?',
        '', clean, flags=re.MULTILINE | re.IGNORECASE,
    )

    # 4. Remove empty lines, pure punctuation/numbers, and lines too short to be lyrics
    lines = []
    for line in clean.split('\n'):
        stripped = line.strip()
        if not stripped:
            continue
        # Skip lines that are too short (single chars, "嗯", "啊", "Oh", etc.)
        if len(stripped) <= 2:
            continue
        # Skip pure numbers / timestamps / brackets
        if re.match(r'^[\d\s\.\-\/:\[\]\(\)（）,，。、]+$', stripped):
            continue
        # Skip lines that are just "啦~" "喔~" etc. (vocalizations without substance)
        if re.match(r'^[啦啊嗯哦喔噢哎嘿哈呵嘻哟哇耶嘞嘛呢吧吗呀的]+[~～]*$', stripped):
            continue
        lines.append(stripped)

    return lines


def extract_snippet(lyrics_text, num_lines):
    """Extract a random contiguous snippet of num_lines from lyrics."""
    lines = parse_lrc_lyrics(lyrics_text)
    if len(lines) < num_lines:
        return None
    start = random.randint(0, len(lines) - num_lines)
    return '\n'.join(lines[start:start + num_lines])


def get_difficulty_lines(difficulty):
    """Return number of lines for given difficulty."""
    return {'easy': 4, 'medium': 2, 'hard': 1}.get(difficulty, 2)


def generate_game_round(difficulty='medium'):
    """Generate a single game round with a random song and snippet."""
    num_lines = get_difficulty_lines(difficulty)

    # Pick a random song with enough lyrics (SQL-level: lyrics_text not empty)
    songs_pool = list(Song.objects.exclude(lyrics_text='').order_by('?')[:200])
    if not songs_pool:
        return None

    correct_song = None
    for song in songs_pool:
        if len(parse_lrc_lyrics(song.lyrics_text)) >= num_lines:
            correct_song = song
            break

    if not correct_song:
        return None

    snippet = extract_snippet(correct_song.lyrics_text, num_lines)

    if not snippet:
        return None

    # Create the round
    game_round = GameRound.objects.create(
        song=correct_song,
        snippet=snippet,
        difficulty=difficulty,
    )

    return game_round


def get_wrong_answers(correct_song, count=3):
    """Get random wrong answer songs, preferring same style tags."""
    tag_ids = list(correct_song.style_tags.values_list('id', flat=True))

    # Try to get songs with overlapping tags first
    wrong_songs = list(
        Song.objects
        .filter(style_tags__id__in=tag_ids)
        .exclude(id=correct_song.id)
        .distinct()
        .order_by('?')[:count]
    )

    # If not enough, fill with random songs
    if len(wrong_songs) < count:
        existing_ids = {correct_song.id} | {s.id for s in wrong_songs}
        additional = list(
            Song.objects
            .exclude(id__in=existing_ids)
            .order_by('?')[:count - len(wrong_songs)]
        )
        wrong_songs.extend(additional)

    return wrong_songs[:count]


def calculate_score(difficulty, answer_time_ms, is_correct):
    """Calculate score for an answer."""
    if not is_correct:
        return 0

    base = 100
    multiplier = {'easy': 1, 'medium': 2, 'hard': 3}.get(difficulty, 2)

    # Speed bonus
    if answer_time_ms < 5000:
        speed_bonus = 1.5
    elif answer_time_ms < 10000:
        speed_bonus = 1.2
    else:
        speed_bonus = 1.0

    return int(base * multiplier * speed_bonus)


def calculate_game_score(difficulty, question_count, correct_count, avg_time_ms):
    """Calculate single-game score. Each new game replaces previous scores."""
    if question_count == 0:
        return 0

    accuracy = correct_count / question_count
    difficulty_coef = {'easy': 0.8, 'medium': 1.0, 'hard': 1.2}.get(difficulty, 1.0)

    if avg_time_ms < 3000:
        speed_coef = 1.2
    elif avg_time_ms < 6000:
        speed_coef = 1.0
    elif avg_time_ms < 10000:
        speed_coef = 0.8
    else:
        speed_coef = 0.6

    count_coef = question_count / 5

    return round(accuracy * difficulty_coef * speed_coef * count_coef * 100)


def summarize_game_scores(scores):
    """Summarize a list of GameScore into single-game stats."""
    if not scores:
        return None
    total = len(scores)
    correct = sum(1 for s in scores if s.is_correct)
    avg_time = sum(s.answer_time_ms for s in scores if s.is_correct) / max(correct, 1)
    difficulty = scores[0].round.difficulty if scores else 'medium'
    return {
        'question_count': total,
        'correct_count': correct,
        'accuracy': round(correct / total * 100, 1) if total > 0 else 0,
        'avg_time_ms': round(avg_time),
        'difficulty': difficulty,
        'score': calculate_game_score(difficulty, total, correct, avg_time),
    }


def get_user_stats(user):
    """Get user's game statistics."""
    from django.db.models import Count, Sum

    scores = GameScore.objects.filter(user=user)
    total = scores.count()
    recent = scores.order_by('-answered_at')[:200]
    correct = sum(1 for s in recent if s.is_correct)

    # Calculate total score (all-time)
    total_score = sum(
        calculate_score(s.round.difficulty, s.answer_time_ms, True)
        for s in scores.filter(is_correct=True).select_related('round')
    )

    # Calculate streak (from most recent scores)
    streak = 0
    for s in recent:
        if s.is_correct:
            streak += 1
        else:
            break

    return {
        'total_games': total,
        'correct': correct,
        'accuracy': round(correct / total * 100, 1) if total > 0 else 0,
        'total_score': total_score,
        'streak': streak,
    }
