import time
from datetime import datetime

from django.core.management.base import BaseCommand
from django.db.models import Q
from songs.models import Album, Song


class Command(BaseCommand):
    help = '从网易云音乐抓取陈奕迅所有歌曲数据'

    EASON_NAME = '陈奕迅'

    def handle(self, *args, **options):
        from pyncm.apis import cloudsearch, artist, track

        # Step 1: 搜索歌手获取 artist_id
        self.stdout.write('搜索陈奕迅...')
        search_result = cloudsearch.GetSearchResult(self.EASON_NAME, stype=100, limit=5)
        artists = search_result.get('result', {}).get('artists', [])
        if not artists:
            self.stderr.write('未找到陈奕迅，请检查网络连接')
            return

        artist_id = artists[0]['id']
        self.stdout.write(f'找到 artist_id: {artist_id}')

        # Step 2: 获取所有专辑
        self.stdout.write('获取专辑列表...')
        album_offset = 0
        album_count = 0
        while True:
            resp = artist.GetArtistAlbums(artist_id, offset=album_offset, limit=50)
            albums = resp.get('hotAlbums', [])
            if not albums:
                break

            for a in albums:
                publish_time = None
                pt = a.get('publishTime')
                if pt:
                    publish_time = datetime.fromtimestamp(pt / 1000).date()

                Album.objects.update_or_create(
                    netease_id=a['id'],
                    defaults={
                        'name': a['name'],
                        'publish_time': publish_time,
                        'cover_url': a.get('picUrl', ''),
                    },
                )
                album_count += 1

            if len(albums) < 50:
                break
            album_offset += 50
            time.sleep(0.3)

        self.stdout.write(f'专辑数: {album_count}')

        # Step 3: 获取所有歌曲
        self.stdout.write('获取歌曲列表...')
        song_offset = 0
        song_count = 0
        while True:
            resp = artist.GetArtistTracks(artist_id, offset=song_offset, limit=100, order='hot')
            songs = resp.get('songs', [])
            if not songs:
                break

            for s in songs:
                album_obj = None
                album_data = s.get('al') or s.get('album')
                if album_data and album_data.get('id'):
                    album_obj = Album.objects.filter(netease_id=album_data['id']).first()

                duration = s.get('dt') or s.get('duration') or 0

                Song.objects.update_or_create(
                    netease_id=s['id'],
                    defaults={
                        'name': s['name'],
                        'album': album_obj,
                        'duration': duration,
                    },
                )
                song_count += 1

            if len(songs) < 100:
                break
            song_offset += 100
            time.sleep(0.3)

        self.stdout.write(f'歌曲数: {song_count}')

        # Step 4: 补充 popularity
        self.stdout.write('补充热度数据...')
        songs_needing_pop = Song.objects.filter(popularity=0)
        total = songs_needing_pop.count()
        for i, song in enumerate(songs_needing_pop):
            try:
                detail = track.GetTrackDetail(song.netease_id)
                song_data = detail.get('songs', [{}])[0]
                song.popularity = int(song_data.get('pop', 0))
                song.save(update_fields=['popularity'])
            except Exception as e:
                self.stderr.write(f'获取热度失败 {song.name}: {e}')
            if (i + 1) % 50 == 0:
                self.stdout.write(f'  热度进度: {i + 1}/{total}')
            time.sleep(0.3)

        # Step 5: 获取歌词 + 语种检测
        self.stdout.write('获取歌词和语种...')
        songs_needing_data = Song.objects.filter(Q(lyrics_text='') | Q(language=''))
        total = songs_needing_data.count()
        for i, song in enumerate(songs_needing_data):
            try:
                resp = track.GetTrackLyrics(song.netease_id)
                # 歌词
                lrc = resp.get('lrc', {})
                lyric_text = lrc.get('lyric', '')
                updated_fields = []
                if lyric_text and not song.lyrics_text:
                    song.lyrics_text = lyric_text
                    updated_fields.append('lyrics_text')
                # 语种：romalrc 有内容 → 粤语
                if not song.language:
                    romalrc = resp.get('romalrc', {})
                    roma_text = romalrc.get('lyric', '') if romalrc else ''
                    song.language = '粤语' if roma_text.strip() else '国语'
                    updated_fields.append('language')
                if updated_fields:
                    song.save(update_fields=updated_fields)
            except Exception as e:
                self.stderr.write(f'获取失败 {song.name}: {e}')
            if (i + 1) % 50 == 0:
                self.stdout.write(f'  进度: {i + 1}/{total}')
            time.sleep(0.3)

        # Step 6: LLM 分类风格标签
        self.stdout.write('LLM 分类风格标签...')
        from django.core.management import call_command
        call_command('classify_styles_llm', clear=True)

        # Summary
        self.stdout.write(self.style.SUCCESS(
            f'完成! 专辑: {Album.objects.count()}, '
            f'歌曲: {Song.objects.count()}, '
            f'有歌词: {Song.objects.exclude(lyrics_text="").count()}, '
            f'有标签: {Song.objects.exclude(style_tags__isnull=True).distinct().count()}'
        ))
