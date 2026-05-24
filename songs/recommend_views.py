from datetime import date

from django.db.models import Count, Q
from django.http import JsonResponse

from .models import Song


def _song_to_dict(song):
    return {
        'id': song.id,
        'name': song.name,
        'album_name': song.album.name if song.album else '',
        'album_year': song.album.publish_time.year if song.album and song.album.publish_time else None,
        'popularity': song.popularity,
        'duration_ms': song.duration,
        'style_tags': [{'name': t.name, 'category': t.category} for t in song.style_tags.all()],
    }


def similar_songs(request, pk):
    """GET: similar songs based on style tag overlap."""
    try:
        song = Song.objects.prefetch_related('style_tags').get(pk=pk)
    except Song.DoesNotExist:
        return JsonResponse({'error': '歌曲不存在'}, status=404)

    tag_ids = list(song.style_tags.values_list('id', flat=True))
    if not tag_ids:
        return JsonResponse({'songs': []})

    similar = (
        Song.objects
        .filter(style_tags__id__in=tag_ids)
        .exclude(id=pk)
        .select_related('album')
        .prefetch_related('style_tags')
        .annotate(overlap=Count('style_tags', filter=Q(style_tags__id__in=tag_ids)))
        .order_by('-overlap', '-popularity')
        .distinct()[:6]
    )

    return JsonResponse({'songs': [_song_to_dict(s) for s in similar]})


def daily_recommend(request):
    """GET: one featured song per day, deterministic based on date."""
    today = date.today()
    seed = int(today.strftime('%Y%m%d'))
    count = Song.objects.count()
    if count == 0:
        return JsonResponse({'song': None, 'date': str(today)})

    index = seed % count
    song = (
        Song.objects
        .select_related('album')
        .prefetch_related('style_tags')
        .order_by('id')[index]
    )

    return JsonResponse({
        'song': _song_to_dict(song),
        'date': str(today),
    })
