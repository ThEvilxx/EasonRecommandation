import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from .models import Favorite, Playlist, PlaylistSong, Song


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


# ========== Favorites ==========

@login_required
def favorites_list(request):
    """GET: list user's favorite songs."""
    favs = (
        Favorite.objects
        .filter(user=request.user)
        .select_related('song__album')
        .prefetch_related('song__style_tags')
    )
    songs = [_song_to_dict(f.song) for f in favs]
    return JsonResponse({'songs': songs})


@login_required
@require_http_methods(["POST"])
def favorite_add(request):
    """POST: {song_id} - add a favorite."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    song_id = data.get('song_id')
    if not song_id:
        return JsonResponse({'error': '缺少 song_id'}, status=400)

    try:
        song = Song.objects.get(pk=song_id)
    except Song.DoesNotExist:
        return JsonResponse({'error': '歌曲不存在'}, status=404)

    fav, created = Favorite.objects.get_or_create(user=request.user, song=song)
    return JsonResponse({'ok': True, 'created': created})


@login_required
@require_http_methods(["POST"])
def favorite_remove(request):
    """POST: {song_id} - remove a favorite."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    song_id = data.get('song_id')
    if not song_id:
        return JsonResponse({'error': '缺少 song_id'}, status=400)

    deleted, _ = Favorite.objects.filter(user=request.user, song_id=song_id).delete()
    return JsonResponse({'ok': True, 'deleted': deleted > 0})


@login_required
def favorite_check(request, song_id):
    """GET: check if a song is favorited by the user."""
    is_fav = Favorite.objects.filter(user=request.user, song_id=song_id).exists()
    return JsonResponse({'is_favorite': is_fav})


# ========== Playlists ==========

@login_required
def playlists_list(request):
    """GET: list user's playlists."""
    from django.db.models import Count
    playlists = Playlist.objects.filter(user=request.user).annotate(song_count=Count('items'))
    data = []
    for p in playlists:
        data.append({
            'id': p.id,
            'name': p.name,
            'description': p.description,
            'song_count': p.song_count,
            'created_at': p.created_at.isoformat(),
        })
    return JsonResponse({'playlists': data})


@login_required
@require_http_methods(["POST"])
def playlist_create(request):
    """POST: {name, description?} - create a playlist."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    name = data.get('name', '').strip()
    if not name:
        return JsonResponse({'error': '歌单名称不能为空'}, status=400)
    if len(name) > 100:
        return JsonResponse({'error': '歌单名称不能超过100个字符'}, status=400)

    playlist = Playlist.objects.create(
        user=request.user,
        name=name,
        description=data.get('description', ''),
    )
    return JsonResponse({
        'ok': True,
        'playlist': {
            'id': playlist.id,
            'name': playlist.name,
            'description': playlist.description,
            'song_count': 0,
        },
    })


@login_required
def playlist_detail(request, pk):
    """GET: playlist detail with songs."""
    try:
        playlist = Playlist.objects.prefetch_related('items__song__album', 'items__song__style_tags').get(pk=pk, user=request.user)
    except Playlist.DoesNotExist:
        return JsonResponse({'error': '歌单不存在'}, status=404)

    songs = []
    for item in playlist.items.all():
        s = _song_to_dict(item.song)
        s['order'] = item.order
        songs.append(s)

    return JsonResponse({
        'id': playlist.id,
        'name': playlist.name,
        'description': playlist.description,
        'songs': songs,
        'created_at': playlist.created_at.isoformat(),
    })


@login_required
@require_http_methods(["PATCH"])
def playlist_update(request, pk):
    """PATCH: {name?, description?} - update playlist."""
    try:
        playlist = Playlist.objects.get(pk=pk, user=request.user)
    except Playlist.DoesNotExist:
        return JsonResponse({'error': '歌单不存在'}, status=404)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return JsonResponse({'error': '歌单名称不能为空'}, status=400)
        if len(name) > 100:
            return JsonResponse({'error': '歌单名称不能超过100个字符'}, status=400)
        playlist.name = name
    if 'description' in data:
        playlist.description = data['description'].strip()
    playlist.save()

    return JsonResponse({'ok': True})


@login_required
@require_http_methods(["DELETE"])
def playlist_delete(request, pk):
    """DELETE: delete a playlist."""
    deleted, _ = Playlist.objects.filter(pk=pk, user=request.user).delete()
    if deleted:
        return JsonResponse({'ok': True})
    return JsonResponse({'error': '歌单不存在'}, status=404)


@login_required
@require_http_methods(["POST"])
def playlist_add_song(request, pk):
    """POST: {song_id, order?} - add song to playlist."""
    try:
        playlist = Playlist.objects.get(pk=pk, user=request.user)
    except Playlist.DoesNotExist:
        return JsonResponse({'error': '歌单不存在'}, status=404)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    song_id = data.get('song_id')
    if not song_id:
        return JsonResponse({'error': '缺少 song_id'}, status=400)

    try:
        song = Song.objects.get(pk=song_id)
    except Song.DoesNotExist:
        return JsonResponse({'error': '歌曲不存在'}, status=404)

    order = data.get('order', playlist.items.count())
    item, created = PlaylistSong.objects.get_or_create(
        playlist=playlist, song=song, defaults={'order': order}
    )
    return JsonResponse({'ok': True, 'created': created})


@login_required
@require_http_methods(["DELETE"])
def playlist_remove_song(request, pk, song_pk):
    """DELETE: remove song from playlist."""
    deleted, _ = PlaylistSong.objects.filter(
        playlist_id=pk, song_id=song_pk, playlist__user=request.user
    ).delete()
    if deleted:
        return JsonResponse({'ok': True})
    return JsonResponse({'error': '歌曲不在歌单中'}, status=404)
