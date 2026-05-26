from django.urls import path
from django.views.generic import TemplateView

from . import auth_views, game_views, recommend_views, social_views, stats_views, views

app_name = 'songs'

urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    path('login/', TemplateView.as_view(template_name='auth/login.html'), name='login_page'),
    path('register/', TemplateView.as_view(template_name='auth/register.html'), name='register_page'),
    path('profile/', TemplateView.as_view(template_name='auth/profile.html'), name='profile_page'),
    path('stats/', TemplateView.as_view(template_name='stats.html'), name='stats_page'),
    path('playlists/', TemplateView.as_view(template_name='playlists.html'), name='playlists_page'),
    path('favorites/', TemplateView.as_view(template_name='favorites.html'), name='favorites_page'),
    path('game/', TemplateView.as_view(template_name='game.html'), name='game_page'),

    # Auth API
    path('api/auth/register/', auth_views.register, name='auth_register'),
    path('api/auth/login/', auth_views.auth_login, name='auth_login'),
    path('api/auth/logout/', auth_views.auth_logout, name='auth_logout'),
    path('api/auth/me/', auth_views.auth_me, name='auth_me'),
    path('api/auth/me/update/', auth_views.auth_me_update, name='auth_me_update'),

    # Song API
    path('api/songs/', views.song_list, name='song_list'),
    path('api/songs/<int:pk>/', views.song_detail, name='song_detail'),
    path('api/albums/', views.album_list, name='album_list'),
    path('api/styles/', views.style_list, name='style_list'),

    # Recommend API
    path('api/recommend/similar/<int:pk>/', recommend_views.similar_songs, name='similar_songs'),
    path('api/recommend/daily/', recommend_views.daily_recommend, name='daily_recommend'),

    # Stats API
    path('api/stats/wordcloud/', stats_views.wordcloud_data, name='stats_wordcloud'),
    path('api/stats/timeline/', stats_views.timeline_data, name='stats_timeline'),
    path('api/stats/styles/', stats_views.style_distribution, name='stats_styles'),
    path('api/stats/album-popularity/', stats_views.album_popularity, name='stats_album_popularity'),

    # Favorites API
    path('api/favorites/', social_views.favorites_list, name='favorites_list'),
    path('api/favorites/add/', social_views.favorite_add, name='favorite_add'),
    path('api/favorites/remove/', social_views.favorite_remove, name='favorite_remove'),
    path('api/favorites/check/<int:song_id>/', social_views.favorite_check, name='favorite_check'),

    # Playlists API
    path('api/playlists/', social_views.playlists_list, name='playlists_list'),
    path('api/playlists/create/', social_views.playlist_create, name='playlist_create'),
    path('api/playlists/<int:pk>/', social_views.playlist_detail, name='playlist_detail'),
    path('api/playlists/<int:pk>/update/', social_views.playlist_update, name='playlist_update'),
    path('api/playlists/<int:pk>/delete/', social_views.playlist_delete, name='playlist_delete'),
    path('api/playlists/<int:pk>/add-song/', social_views.playlist_add_song, name='playlist_add_song'),
    path('api/playlists/<int:pk>/remove-song/<int:song_pk>/', social_views.playlist_remove_song, name='playlist_remove_song'),

    # Share link
    path('song/<int:pk>/', views.song_page, name='song_page'),

    # Game API
    path('api/game/question/', game_views.game_question, name='game_question'),
    path('api/game/answer/', game_views.game_answer, name='game_answer'),
    path('api/game/cancel/', game_views.game_cancel, name='game_cancel'),
    path('api/game/clear/', game_views.game_clear, name='game_clear'),
    path('api/game/score/', game_views.game_score, name='game_score'),
    path('api/game/leaderboard/', game_views.game_leaderboard, name='game_leaderboard'),
    path('api/game/daily/', game_views.game_daily, name='game_daily'),
    path('api/game/daily/submit/', game_views.game_daily_submit, name='game_daily_submit'),

    # Feedback
    path('feedback/', TemplateView.as_view(template_name='feedback.html'), name='feedback_page'),
    path('api/feedback/submit/', views.feedback_submit, name='feedback_submit'),
    path('api/feedback/list/', views.feedback_list, name='feedback_list'),
]
