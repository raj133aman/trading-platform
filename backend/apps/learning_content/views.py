from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count, Avg
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import timedelta

from .models import (
    Category, NewsArticle, UserProgress, UserBookmark, UserLike,
    LearningPath, LearningPathArticle, UserLearningPathProgress
)
from .serializers import (
    CategorySerializer, NewsArticleSerializer, NewsArticleListSerializer,
    UserProgressSerializer, UserBookmarkSerializer, UserLikeSerializer,
    LearningPathSerializer, UserLearningPathProgressSerializer,
    CreateUserProgressSerializer, CreateUserBookmarkSerializer, CreateUserLikeSerializer
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for categories"""
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    @action(detail=True, methods=['get'])
    def articles(self, request, pk=None):
        """Get articles for a specific category"""
        category = self.get_object()
        articles = category.articles.filter(status='published')
        
        # Apply filters
        difficulty = request.query_params.get('difficulty')
        if difficulty:
            articles = articles.filter(difficulty_level=difficulty)
        
        featured = request.query_params.get('featured')
        if featured == 'true':
            articles = articles.filter(is_featured=True)
        
        # Apply search
        search = request.query_params.get('search')
        if search:
            articles = articles.filter(
                Q(title__icontains=search) | 
                Q(summary__icontains=search) |
                Q(content__icontains=search)
            )
        
        serializer = NewsArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)


class NewsArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for news articles"""
    queryset = NewsArticle.objects.filter(status='published')
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'difficulty_level', 'is_featured', 'is_trending', 'source']
    search_fields = ['title', 'summary', 'content', 'tags']
    ordering_fields = ['published_at', 'created_at', 'views_count', 'likes_count', 'reading_time']
    ordering = ['-published_at']
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return NewsArticleSerializer
        return NewsArticleListSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """Get article detail and increment view count"""
        article = self.get_object()
        article.views_count += 1
        article.save()
        
        serializer = self.get_serializer(article)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured articles"""
        articles = self.queryset.filter(is_featured=True)
        serializer = NewsArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def trending(self, request):
        """Get trending articles"""
        articles = self.queryset.filter(is_trending=True)
        serializer = NewsArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent articles"""
        days = int(request.query_params.get('days', 7))
        cutoff_date = timezone.now() - timedelta(days=days)
        articles = self.queryset.filter(published_at__gte=cutoff_date)
        serializer = NewsArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get popular articles based on views and likes"""
        articles = self.queryset.order_by('-views_count', '-likes_count')[:10]
        serializer = NewsArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        """Like an article"""
        article = self.get_object()
        user = request.user
        
        if UserLike.objects.filter(user=user, article=article).exists():
            return Response({'message': 'Article already liked'}, status=status.HTTP_400_BAD_REQUEST)
        
        UserLike.objects.create(user=user, article=article)
        article.likes_count += 1
        article.save()
        
        return Response({'message': 'Article liked successfully'}, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def unlike(self, request, pk=None):
        """Unlike an article"""
        article = self.get_object()
        user = request.user
        
        try:
            like = UserLike.objects.get(user=user, article=article)
            like.delete()
            article.likes_count = max(0, article.likes_count - 1)
            article.save()
            return Response({'message': 'Article unliked successfully'})
        except UserLike.DoesNotExist:
            return Response({'message': 'Article not liked'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def bookmark(self, request, pk=None):
        """Bookmark an article"""
        article = self.get_object()
        user = request.user
        
        if UserBookmark.objects.filter(user=user, article=article).exists():
            return Response({'message': 'Article already bookmarked'}, status=status.HTTP_400_BAD_REQUEST)
        
        UserBookmark.objects.create(user=user, article=article)
        return Response({'message': 'Article bookmarked successfully'}, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def unbookmark(self, request, pk=None):
        """Remove bookmark from an article"""
        article = self.get_object()
        user = request.user
        
        try:
            bookmark = UserBookmark.objects.get(user=user, article=article)
            bookmark.delete()
            return Response({'message': 'Bookmark removed successfully'})
        except UserBookmark.DoesNotExist:
            return Response({'message': 'Article not bookmarked'}, status=status.HTTP_400_BAD_REQUEST)


class UserProgressViewSet(viewsets.ModelViewSet):
    """ViewSet for user progress tracking"""
    serializer_class = UserProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserProgress.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def update_progress(self, request):
        """Update user progress for an article"""
        serializer = CreateUserProgressSerializer(data=request.data)
        if serializer.is_valid():
            article = serializer.validated_data['article']
            user = request.user
            
            progress, created = UserProgress.objects.get_or_create(
                user=user,
                article=article,
                defaults={
                    'is_completed': serializer.validated_data.get('is_completed', False),
                    'completion_percentage': serializer.validated_data.get('completion_percentage', 0),
                    'time_spent': serializer.validated_data.get('time_spent', 0)
                }
            )
            
            if not created:
                progress.is_completed = serializer.validated_data.get('is_completed', progress.is_completed)
                progress.completion_percentage = serializer.validated_data.get('completion_percentage', progress.completion_percentage)
                progress.time_spent = serializer.validated_data.get('time_spent', progress.time_spent)
                progress.save()
            
            return Response(UserProgressSerializer(progress).data, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def completed(self, request):
        """Get completed articles"""
        progress = self.get_queryset().filter(is_completed=True)
        serializer = self.get_serializer(progress, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def in_progress(self, request):
        """Get articles in progress"""
        progress = self.get_queryset().filter(is_completed=False).exclude(completion_percentage=0)
        serializer = self.get_serializer(progress, many=True)
        return Response(serializer.data)


class UserBookmarkViewSet(viewsets.ModelViewSet):
    """ViewSet for user bookmarks"""
    serializer_class = UserBookmarkSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserBookmark.objects.filter(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Create a bookmark"""
        serializer = CreateUserBookmarkSerializer(data=request.data)
        if serializer.is_valid():
            article = serializer.validated_data['article']
            user = request.user
            
            if UserBookmark.objects.filter(user=user, article=article).exists():
                return Response({'message': 'Article already bookmarked'}, status=status.HTTP_400_BAD_REQUEST)
            
            bookmark = UserBookmark.objects.create(user=user, article=article)
            return Response(UserBookmarkSerializer(bookmark).data, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserLikeViewSet(viewsets.ModelViewSet):
    """ViewSet for user likes"""
    serializer_class = UserLikeSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserLike.objects.filter(user=self.request.user)


class LearningPathViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for learning paths"""
    queryset = LearningPath.objects.filter(is_active=True)
    serializer_class = LearningPathSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['category']
    search_fields = ['title', 'description']
    
    @action(detail=True, methods=['get'])
    def start(self, request, pk=None):
        """Start a learning path"""
        learning_path = self.get_object()
        user = request.user
        
        # Create or get user progress
        progress, created = UserLearningPathProgress.objects.get_or_create(
            user=user,
            learning_path=learning_path
        )
        
        # Set current article to first article if not set
        if not progress.current_article:
            first_article = learning_path.articles.filter(status='published').first()
            if first_article:
                progress.current_article = first_article
                progress.save()
        
        return Response(UserLearningPathProgressSerializer(progress).data)
    
    @action(detail=True, methods=['post'])
    def complete_article(self, request, pk=None):
        """Mark an article as completed in a learning path"""
        learning_path = self.get_object()
        user = request.user
        article_id = request.data.get('article_id')
        
        if not article_id:
            return Response({'error': 'article_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            article = learning_path.articles.get(id=article_id)
        except NewsArticle.DoesNotExist:
            return Response({'error': 'Article not found in learning path'}, status=status.HTTP_404_NOT_FOUND)
        
        progress, created = UserLearningPathProgress.objects.get_or_create(
            user=user,
            learning_path=learning_path
        )
        
        # Add to completed articles
        progress.completed_articles.add(article)
        
        # Update completion percentage
        total_articles = learning_path.articles.filter(status='published').count()
        completed_count = progress.completed_articles.count()
        progress.completion_percentage = int((completed_count / total_articles) * 100) if total_articles > 0 else 0
        
        # Check if learning path is completed
        if progress.completion_percentage >= 100:
            progress.is_completed = True
            progress.completed_at = timezone.now()
        
        # Set next article as current
        next_article = learning_path.articles.filter(
            status='published',
            learningpatharticle__order__gt=article.learningpatharticle_set.first().order
        ).first()
        
        if next_article:
            progress.current_article = next_article
        elif progress.is_completed:
            progress.current_article = None
        
        progress.save()
        
        return Response(UserLearningPathProgressSerializer(progress).data)


class UserLearningPathProgressViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for user learning path progress"""
    serializer_class = UserLearningPathProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserLearningPathProgress.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def completed(self, request):
        """Get completed learning paths"""
        progress = self.get_queryset().filter(is_completed=True)
        serializer = self.get_serializer(progress, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def in_progress(self, request):
        """Get learning paths in progress"""
        progress = self.get_queryset().filter(is_completed=False)
        serializer = self.get_serializer(progress, many=True)
        return Response(serializer.data)
