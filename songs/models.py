from django.conf import settings
from django.db import models


class Album(models.Model):
    name = models.CharField(max_length=200)
    netease_id = models.BigIntegerField(unique=True)
    publish_time = models.DateField(null=True, blank=True)
    cover_url = models.URLField(max_length=500, blank=True, default='')
    description = models.TextField(blank=True, default='')

    def __str__(self):
        return self.name


class StyleTag(models.Model):
    CATEGORY_CHOICES = [
        ('emotion', '情感基调'),
        ('theme', '主题题材'),
        ('genre', '曲风倾向'),
        ('lyricist', '词人流派'),
        ('language', '语种语境'),
    ]
    name = models.CharField(max_length=50, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='emotion')

    def __str__(self):
        return f'[{self.get_category_display()}] {self.name}'


class Song(models.Model):
    name = models.CharField(max_length=200)
    netease_id = models.BigIntegerField(unique=True)
    album = models.ForeignKey(Album, on_delete=models.SET_NULL, null=True, blank=True, related_name='songs')
    duration = models.IntegerField(help_text='Duration in milliseconds')
    popularity = models.IntegerField(default=0, help_text='NetEase popularity score 0-100')
    lyrics_text = models.TextField(blank=True, default='')
    language = models.CharField(max_length=10, blank=True, default='', help_text='粤语/国语')
    style_tags = models.ManyToManyField(StyleTag, blank=True, related_name='songs')

    def __str__(self):
        return self.name


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    nickname = models.CharField(max_length=50, blank=True, default='')
    avatar_url = models.URLField(max_length=500, blank=True, default='')
    bio = models.TextField(max_length=200, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nickname or self.user.username


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorites')
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'song')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.song.name}'


class Playlist(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='playlists')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    songs = models.ManyToManyField(Song, through='PlaylistSong', related_name='playlists')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user.username} - {self.name}'


class PlaylistSong(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='items')
    song = models.ForeignKey(Song, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']
        unique_together = ('playlist', 'song')


class GameRound(models.Model):
    song = models.ForeignKey(Song, on_delete=models.CASCADE, related_name='game_rounds')
    snippet = models.TextField(help_text='The lyrics snippet shown to user')
    difficulty = models.CharField(max_length=10, choices=[
        ('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard'),
    ])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.difficulty}: {self.song.name}'


class GameScore(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='game_scores')
    round = models.ForeignKey(GameRound, on_delete=models.CASCADE, related_name='scores')
    is_correct = models.BooleanField()
    answer_time_ms = models.IntegerField(help_text='Time taken to answer in ms')
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-answered_at']


class DailyChallenge(models.Model):
    date = models.DateField(unique=True)
    round = models.ForeignKey(GameRound, on_delete=models.CASCADE)

    def __str__(self):
        return f'{self.date}: {self.round.song.name}'


class Feedback(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='feedbacks')
    content = models.TextField(max_length=1000)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.user.username}] {self.content[:40]}'
