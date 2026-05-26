from django.contrib import admin
from .models import Album, Feedback, Song, StyleTag


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display = ('name', 'netease_id', 'publish_time')
    search_fields = ('name',)


@admin.register(Song)
class SongAdmin(admin.ModelAdmin):
    list_display = ('name', 'album', 'popularity', 'duration')
    search_fields = ('name', 'lyrics_text')
    list_filter = ('album', 'style_tags')
    filter_horizontal = ('style_tags',)


@admin.register(StyleTag)
class StyleTagAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    list_filter = ('category',)
    search_fields = ('name',)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('user', 'content_preview', 'is_approved', 'created_at')
    list_filter = ('is_approved', 'created_at')
    search_fields = ('content', 'user__username')
    actions = ['approve_selected']

    def content_preview(self, obj):
        return obj.content[:60] + ('...' if len(obj.content) > 60 else '')
    content_preview.short_description = '内容摘要'

    def approve_selected(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f'已通过 {queryset.count()} 条留言')
    approve_selected.short_description = '批量通过选中留言'
