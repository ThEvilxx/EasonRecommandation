import json

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .models import Album, Feedback, Song, StyleTag


def _get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


def song_list(request):
    qs = Song.objects.select_related('album').prefetch_related('style_tags')

    keyword = request.GET.get('keyword', '').strip()
    if keyword:
        qs = qs.filter(Q(name__icontains=keyword) | Q(lyrics_text__icontains=keyword))

    def safe_int(val):
        try:
            return int(val)
        except (ValueError, TypeError):
            return None

    pop_min = request.GET.get('popularity_min')
    pop_max = request.GET.get('popularity_max')
    if (v := safe_int(pop_min)) is not None:
        qs = qs.filter(popularity__gte=v)
    if (v := safe_int(pop_max)) is not None:
        qs = qs.filter(popularity__lte=v)

    year_start = request.GET.get('year_start')
    year_end = request.GET.get('year_end')
    if (v := safe_int(year_start)) is not None:
        qs = qs.filter(album__publish_time__year__gte=v)
    if (v := safe_int(year_end)) is not None:
        qs = qs.filter(album__publish_time__year__lte=v)

    album_id = request.GET.get('album')
    if album_id:
        if aid := safe_int(album_id):
            qs = qs.filter(album_id=aid)

    album_name = request.GET.get('album_name', '').strip()
    if album_name:
        qs = qs.filter(album__name__icontains=album_name)

    styles = request.GET.getlist('style')
    if styles:
        qs = qs.filter(style_tags__name__in=styles)

    songs = []
    for s in qs[:100]:
        songs.append({
            'id': s.id,
            'name': s.name,
            'album_name': s.album.name if s.album else '',
            'album_year': s.album.publish_time.year if s.album and s.album.publish_time else None,
            'popularity': s.popularity,
            'duration_ms': s.duration,
            'style_tags': [{'name': t.name, 'category': t.category} for t in s.style_tags.all()],
        })

    return JsonResponse({'songs': songs})


def song_detail(request, pk):
    song = get_object_or_404(
        Song.objects.select_related('album').prefetch_related('style_tags'),
        pk=pk,
    )
    return JsonResponse({
        'id': song.id,
        'name': song.name,
        'netease_id': song.netease_id,
        'album': {
            'id': song.album.id,
            'name': song.album.name,
            'year': song.album.publish_time.year if song.album.publish_time else None,
            'cover_url': song.album.cover_url,
        } if song.album else None,
        'popularity': song.popularity,
        'duration_ms': song.duration,
        'lyrics': song.lyrics_text,
        'style_tags': [{'name': t.name, 'category': t.category} for t in song.style_tags.all()],
    })


def album_list(request):
    albums = Album.objects.all().order_by('-publish_time')
    return JsonResponse({
        'albums': [
            {
                'id': a.id,
                'name': a.name,
                'year': a.publish_time.year if a.publish_time else None,
            }
            for a in albums
        ]
    })


def style_list(request):
    tags = StyleTag.objects.all().order_by('category', 'name')
    return JsonResponse({
        'styles': [{'id': t.id, 'name': t.name, 'category': t.category} for t in tags]
    })


def song_page(request, pk):
    """Render index.html with auto-open song detail modal."""
    return render(request, 'index.html', {'auto_open_song_id': pk})


@login_required
@require_http_methods(["POST"])
def feedback_submit(request):
    """Submit user feedback, rate limited: 1 per 60s per IP."""
    ip = _get_client_ip(request)
    key = f'fb_rate_{ip}'
    if cache.get(key, 0) >= 1:
        return JsonResponse({'error': '提交过于频繁，请60秒后再试'}, status=429)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    content = data.get('content', '').strip()
    if not content:
        return JsonResponse({'error': '内容不能为空'}, status=400)
    if len(content) > 1000:
        return JsonResponse({'error': '内容不能超过1000字'}, status=400)

    Feedback.objects.create(user=request.user, content=content)
    cache.set(key, 1, 60)
    return JsonResponse({'ok': True, 'message': '感谢反馈！审核通过后将对所有人可见'})


@require_http_methods(["GET"])
def feedback_list(request):
    """Get approved feedbacks for public display."""
    items = Feedback.objects.filter(is_approved=True).select_related('user__profile').order_by('-created_at')[:20]
    return JsonResponse({
        'feedbacks': [
            {
                'id': f.id,
                'username': f.user.profile.nickname or f.user.username,
                'content': f.content,
                'created_at': f.created_at.strftime('%Y-%m-%d %H:%M'),
            }
            for f in items
        ]
    })
