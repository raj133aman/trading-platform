from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class Category(models.Model):
    """Categories for learning content (e.g., Market News, Trading Tips, etc.)"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="FontAwesome icon class")
    color = models.CharField(max_length=7, default="#3B82F6", help_text="Hex color code")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def __str__(self):
        return self.name


class NewsArticle(models.Model):
    """News articles for learning content"""
    SOURCE_CHOICES = [
        ('internal', 'Internal'),
        ('external', 'External'),
        ('user_generated', 'User Generated'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    summary = models.TextField(blank=True)
    content = models.TextField()
    featured_image = models.URLField(blank=True, null=True)
    external_url = models.URLField(blank=True, null=True)
    
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='articles')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='authored_articles')
    
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='internal')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    reading_time = models.PositiveIntegerField(default=5, help_text="Estimated reading time in minutes")
    difficulty_level = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        default=1,
        help_text="1=Beginner, 5=Expert"
    )
    
    tags = models.JSONField(default=list, blank=True)
    views_count = models.PositiveIntegerField(default=0)
    likes_count = models.PositiveIntegerField(default=0)
    
    is_featured = models.BooleanField(default=False)
    is_trending = models.BooleanField(default=False)
    
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-published_at', '-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.status == 'published' and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)


class UserProgress(models.Model):
    """Track user progress on learning content"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='learning_progress')
    article = models.ForeignKey(NewsArticle, on_delete=models.CASCADE, related_name='user_progress')
    
    is_completed = models.BooleanField(default=False)
    completion_percentage = models.PositiveIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    time_spent = models.PositiveIntegerField(default=0, help_text="Time spent in seconds")
    
    last_read_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'article']
        verbose_name_plural = "User Progress"

    def __str__(self):
        return f"{self.user.username} - {self.article.title}"


class UserBookmark(models.Model):
    """User bookmarks for articles"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarks')
    article = models.ForeignKey(NewsArticle, on_delete=models.CASCADE, related_name='bookmarked_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'article']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} bookmarked {self.article.title}"


class UserLike(models.Model):
    """User likes for articles"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes')
    article = models.ForeignKey(NewsArticle, on_delete=models.CASCADE, related_name='liked_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'article']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} liked {self.article.title}"


class LearningPath(models.Model):
    """Learning paths to organize content"""
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='learning_paths')
    
    articles = models.ManyToManyField(NewsArticle, through='LearningPathArticle')
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class LearningPathArticle(models.Model):
    """Ordered articles within a learning path"""
    learning_path = models.ForeignKey(LearningPath, on_delete=models.CASCADE)
    article = models.ForeignKey(NewsArticle, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
        unique_together = ['learning_path', 'article']


class UserLearningPathProgress(models.Model):
    """Track user progress on learning paths"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='path_progress')
    learning_path = models.ForeignKey(LearningPath, on_delete=models.CASCADE, related_name='user_progress')
    
    completed_articles = models.ManyToManyField(NewsArticle, blank=True)
    current_article = models.ForeignKey(NewsArticle, on_delete=models.SET_NULL, null=True, blank=True)
    
    is_completed = models.BooleanField(default=False)
    completion_percentage = models.PositiveIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=0
    )
    
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'learning_path']
        verbose_name_plural = "User Learning Path Progress"

    def __str__(self):
        return f"{self.user.username} - {self.learning_path.title}"
