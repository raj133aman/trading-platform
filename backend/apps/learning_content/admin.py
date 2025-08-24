from django.contrib import admin
from .models import (
    Category, NewsArticle, UserProgress, UserBookmark, UserLike,
    LearningPath, LearningPathArticle, UserLearningPathProgress
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['name']


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'category', 'author', 'status', 'difficulty_level',
        'views_count', 'likes_count', 'is_featured', 'is_trending',
        'published_at'
    ]
    list_filter = [
        'status', 'category', 'difficulty_level', 'is_featured',
        'is_trending', 'source', 'published_at', 'created_at'
    ]
    search_fields = ['title', 'summary', 'content', 'tags']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['views_count', 'likes_count', 'created_at', 'updated_at']
    ordering = ['-published_at', '-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'summary', 'content', 'category', 'author')
        }),
        ('Media & Links', {
            'fields': ('featured_image', 'external_url')
        }),
        ('Metadata', {
            'fields': ('source', 'status', 'reading_time', 'difficulty_level', 'tags')
        }),
        ('Statistics', {
            'fields': ('views_count', 'likes_count', 'is_featured', 'is_trending'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('published_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'article', 'is_completed', 'completion_percentage', 'last_read_at']
    list_filter = ['is_completed', 'completion_percentage', 'last_read_at', 'created_at']
    search_fields = ['user__username', 'user__email', 'article__title']
    readonly_fields = ['created_at', 'last_read_at']
    ordering = ['-last_read_at']


@admin.register(UserBookmark)
class UserBookmarkAdmin(admin.ModelAdmin):
    list_display = ['user', 'article', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'article__title']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


@admin.register(UserLike)
class UserLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'article', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'user__email', 'article__title']
    readonly_fields = ['created_at']
    ordering = ['-created_at']


class LearningPathArticleInline(admin.TabularInline):
    model = LearningPathArticle
    extra = 1
    ordering = ['order']


@admin.register(LearningPath)
class LearningPathAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'is_active', 'created_at']
    list_filter = ['is_active', 'category', 'created_at']
    search_fields = ['title', 'description']
    inlines = [LearningPathArticleInline]
    ordering = ['title']


@admin.register(UserLearningPathProgress)
class UserLearningPathProgressAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'learning_path', 'is_completed', 'completion_percentage',
        'current_article', 'last_accessed_at'
    ]
    list_filter = ['is_completed', 'completion_percentage', 'started_at', 'completed_at']
    search_fields = ['user__username', 'user__email', 'learning_path__title']
    readonly_fields = ['started_at', 'completed_at', 'last_accessed_at']
    filter_horizontal = ['completed_articles']
    ordering = ['-last_accessed_at']
