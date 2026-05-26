import json
import os
import re
from collections import Counter

from django.conf import settings
from django.db.models import Avg, Count
from django.http import JsonResponse

from .models import Album, Song, StyleTag

STOPWORDS = set('的 了 是 在 我 你 他 她 它 们 就 都 而 及 与 或 这 那 吗 吧 呢 啊 呀 哦 哈 嘛 哪 什么 怎么 如何 一个 没有 还是 可以 不是 已经 因为 所以 如果 但是 虽然 那么 这样 这些 那些 他们 她们 我们 你们 自己 什么 怎样 为什么 哪里 哪个 多少 几个 可能 应该 一定 需要 知道 觉得 希望 喜欢 想要 开始 继续 一直 只是 不会 不能 也许 或者 然后 之后 之前 以后 以前 今天 明天 昨天 现在 这里 那里 过来 过去 出来 出去 起来 回来 回去 下来 下去 上来 上去 进来 进去 一下 一些 一切 一样 不同 一样 比较 非常 特别 其实 可能 已经 一直 只是 不过 至于 关于 对于 由于 通过 经过 根据 按照 除了 至少 最好 最后 第一 一下 一点 一切 一样 不同 一样'.split()) | {
    '作词', '作曲', '编曲', '监制', '制作人', '填词', '谱曲',
    '改编', '混音', '录音', '和声', '来源', '翻译',
    'LRC', 'lrc', '歌词', '歌曲', '专辑', '发行',
}


def wordcloud_data(request):
    """GET: top 100 most frequent words across all lyrics."""
    freq_path = os.path.join(settings.BASE_DIR, 'static', 'data', 'word_freq.json')

    # Try to load pre-computed data
    if os.path.exists(freq_path):
        with open(freq_path, 'r', encoding='utf-8') as f:
            words = json.load(f)
        return JsonResponse({'words': words[:100]})

    # Fallback: compute on the fly (slower)
    try:
        import jieba
    except ImportError:
        return JsonResponse({'error': 'jieba 未安装，无法生成词云数据'}, status=500)

    all_lyrics = Song.objects.values_list('lyrics_text', flat=True)
    counter = Counter()

    for lyrics in all_lyrics:
        if not lyrics:
            continue
        # Strip LRC timestamps and metadata tags
        clean = re.sub(r'\[\d{2}:\d{2}\.\d{2,3}\]', '', lyrics)
        clean = re.sub(r'\[(?:作词|作曲|编曲|监制|制作人|填词|谱曲|改编|混音|录音|和声|OP|SP|来源|翻译)[^\]]*\]', '', clean)
        words_list = jieba.cut(clean)
        for w in words_list:
            w = w.strip()
            if len(w) >= 2 and w not in STOPWORDS:
                counter[w] += 1

    words = [{'word': w, 'weight': c} for w, c in counter.most_common(100)]
    return JsonResponse({'words': words})


def timeline_data(request):
    """GET: albums with publish_time and avg popularity for career timeline."""
    albums = (
        Album.objects
        .filter(publish_time__isnull=False)
        .annotate(
            avg_popularity=Avg('songs__popularity'),
            song_count=Count('songs'),
        )
        .order_by('publish_time')
    )

    data = []
    for a in albums:
        data.append({
            'name': a.name,
            'year': a.publish_time.year,
            'avg_popularity': round(a.avg_popularity or 0, 1),
            'song_count': a.song_count,
        })

    return JsonResponse({'albums': data})


def style_distribution(request):
    """GET: count of songs per style tag."""
    tags = (
        StyleTag.objects
        .annotate(song_count=Count('songs'))
        .order_by('-song_count')
    )

    data = [{'name': t.name, 'count': t.song_count} for t in tags]
    return JsonResponse({'styles': data})


def album_popularity(request):
    """GET: album name + avg popularity for trend chart."""
    albums = (
        Album.objects
        .filter(publish_time__isnull=False)
        .annotate(avg_popularity=Avg('songs__popularity'))
        .order_by('publish_time')
    )

    data = []
    for a in albums:
        data.append({
            'name': a.name,
            'year': a.publish_time.year,
            'avg_popularity': round(a.avg_popularity or 0, 1),
        })

    return JsonResponse({'albums': data})
