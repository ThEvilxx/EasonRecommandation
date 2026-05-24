import json

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.cache import cache
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods


def _get_client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '0.0.0.0')


@require_http_methods(["POST"])
def register(request):
    # Rate limit: 5 registrations per hour per IP
    ip = _get_client_ip(request)
    cache_key = f'reg_rate_{ip}'
    count = cache.get(cache_key, 0)
    if count >= 5:
        return JsonResponse({'error': '注册过于频繁，请稍后再试'}, status=429)
    cache.set(cache_key, count + 1, 3600)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    username = data.get('username', '').strip()
    password = data.get('password', '')
    nickname = data.get('nickname', '').strip()

    if not username or not password:
        return JsonResponse({'error': '用户名和密码不能为空'}, status=400)

    if len(username) < 3:
        return JsonResponse({'error': '用户名至少3个字符'}, status=400)

    if len(password) < 6:
        return JsonResponse({'error': '密码至少6个字符'}, status=400)

    if User.objects.filter(username=username).exists():
        return JsonResponse({'error': '用户名已存在'}, status=400)

    user = User.objects.create_user(username=username, password=password)
    if nickname:
        user.profile.nickname = nickname
        user.profile.save()

    login(request, user)
    return JsonResponse({
        'user': {
            'id': user.id,
            'username': user.username,
            'nickname': user.profile.nickname,
            'avatar_url': user.profile.avatar_url,
            'bio': user.profile.bio,
        }
    })


@require_http_methods(["POST"])
def auth_login(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return JsonResponse({'error': '用户名和密码不能为空'}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({'error': '用户名或密码错误'}, status=400)

    login(request, user)
    return JsonResponse({
        'user': {
            'id': user.id,
            'username': user.username,
            'nickname': user.profile.nickname,
            'avatar_url': user.profile.avatar_url,
            'bio': user.profile.bio,
        }
    })


@require_http_methods(["POST"])
@login_required
def auth_logout(request):
    logout(request)
    return JsonResponse({'ok': True})


@require_http_methods(["GET"])
def auth_me(request):
    if not request.user.is_authenticated:
        return JsonResponse({'user': None})
    user = request.user
    return JsonResponse({
        'user': {
            'id': user.id,
            'username': user.username,
            'nickname': user.profile.nickname,
            'avatar_url': user.profile.avatar_url,
            'bio': user.profile.bio,
        }
    })


@login_required
@require_http_methods(["PATCH"])
def auth_me_update(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': '无效的请求数据'}, status=400)

    profile = request.user.profile
    if 'nickname' in data:
        profile.nickname = data['nickname'].strip()
    if 'avatar_url' in data:
        profile.avatar_url = data['avatar_url'].strip()
    if 'bio' in data:
        profile.bio = data['bio'].strip()
    profile.save()

    return JsonResponse({
        'user': {
            'id': request.user.id,
            'username': request.user.username,
            'nickname': profile.nickname,
            'avatar_url': profile.avatar_url,
            'bio': profile.bio,
        }
    })
