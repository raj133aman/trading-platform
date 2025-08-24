from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Category, NewsArticle, UserProgress, UserBookmark, UserLike,
    LearningPath, LearningPathArticle, UserLearningPathProgress
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class CategorySerializer(serializers.ModelSerializer):
    article_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'description', 'icon', 'color', 'is_active',
            'created_at', 'updated_at', 'article_count'
        ]
    
    def get_article_count(self, obj):
        return obj.articles.filter(status='published').count()


class NewsArticleSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    author = UserSerializer(read_only=True)
    is_bookmarked = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()
    
    class Meta:
        model = NewsArticle
        fields = [
            'id', 'title', 'slug', 'summary', 'content', 'featured_image',
            'external_url', 'category', 'author', 'source', 'status',
            'reading_time', 'difficulty_level', 'tags', 'views_count',
            'likes_count', 'is_featured', 'is_trending', 'published_at',
            'created_at', 'updated_at', 'is_bookmarked', 'is_liked',
            'user_progress'
        ]
        read_only_fields = ['views_count', 'likes_count', 'created_at', 'updated_at']
    
    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.bookmarked_by.filter(user=request.user).exists()
        return False
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.liked_by.filter(user=request.user).exists()
        return False
    
    def get_user_progress(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                progress = obj.user_progress.get(user=request.user)
                return {
                    'is_completed': progress.is_completed,
                    'completion_percentage': progress.completion_percentage,
                    'time_spent': progress.time_spent,
                    'last_read_at': progress.last_read_at
                }
            except UserProgress.DoesNotExist:
                return None
        return None


class NewsArticleListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    author = UserSerializer(read_only=True)
    is_bookmarked = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = NewsArticle
        fields = [
            'id', 'title', 'slug', 'summary', 'featured_image',
            'category', 'author', 'reading_time', 'difficulty_level',
            'views_count', 'likes_count', 'is_featured', 'is_trending',
            'published_at', 'is_bookmarked', 'is_liked'
        ]
    
    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.bookmarked_by.filter(user=request.user).exists()
        return False
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.liked_by.filter(user=request.user).exists()
        return False


class UserProgressSerializer(serializers.ModelSerializer):
    article = NewsArticleListSerializer(read_only=True)
    
    class Meta:
        model = UserProgress
        fields = [
            'id', 'article', 'is_completed', 'completion_percentage',
            'time_spent', 'last_read_at', 'created_at'
        ]


class UserBookmarkSerializer(serializers.ModelSerializer):
    article = NewsArticleListSerializer(read_only=True)
    
    class Meta:
        model = UserBookmark
        fields = ['id', 'article', 'created_at']


class UserLikeSerializer(serializers.ModelSerializer):
    article = NewsArticleListSerializer(read_only=True)
    
    class Meta:
        model = UserLike
        fields = ['id', 'article', 'created_at']


class LearningPathArticleSerializer(serializers.ModelSerializer):
    article = NewsArticleListSerializer(read_only=True)
    
    class Meta:
        model = LearningPathArticle
        fields = ['id', 'article', 'order']


class LearningPathSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    articles = LearningPathArticleSerializer(source='learningpatharticle_set', many=True, read_only=True)
    article_count = serializers.SerializerMethodField()
    user_progress = serializers.SerializerMethodField()
    
    class Meta:
        model = LearningPath
        fields = [
            'id', 'title', 'description', 'category', 'articles',
            'is_active', 'created_at', 'updated_at', 'article_count',
            'user_progress'
        ]
    
    def get_article_count(self, obj):
        return obj.articles.filter(status='published').count()
    
    def get_user_progress(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                progress = obj.user_progress.get(user=request.user)
                return {
                    'is_completed': progress.is_completed,
                    'completion_percentage': progress.completion_percentage,
                    'current_article_id': progress.current_article.id if progress.current_article else None,
                    'started_at': progress.started_at,
                    'completed_at': progress.completed_at,
                    'last_accessed_at': progress.last_accessed_at
                }
            except UserLearningPathProgress.DoesNotExist:
                return None
        return None


class UserLearningPathProgressSerializer(serializers.ModelSerializer):
    learning_path = LearningPathSerializer(read_only=True)
    completed_articles = NewsArticleListSerializer(many=True, read_only=True)
    current_article = NewsArticleListSerializer(read_only=True)
    
    class Meta:
        model = UserLearningPathProgress
        fields = [
            'id', 'learning_path', 'completed_articles', 'current_article',
            'is_completed', 'completion_percentage', 'started_at',
            'completed_at', 'last_accessed_at'
        ]


class CreateUserProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProgress
        fields = ['article', 'is_completed', 'completion_percentage', 'time_spent']


class CreateUserBookmarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserBookmark
        fields = ['article']


class CreateUserLikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserLike
        fields = ['article'] 