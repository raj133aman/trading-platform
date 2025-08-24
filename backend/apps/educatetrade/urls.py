from django.urls import path, include
from django.contrib import admin
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

def dashboard_view(request):
    """Simple dashboard endpoint for testing."""
    return JsonResponse({
        'message': 'Dashboard loaded successfully',
        'status': 'authenticated'
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.authentication.urls')),
    path('api/v1/portfolio/', include('apps.portfolio.urls')),
    path('api/v1/trading/', include('apps.trading.urls')),
    path('api/v1/analytics/', include('apps.analytics.urls')),
    path('api/v1/market-data/', include('apps.market_data.urls')),
    path('api/v1/learning/', include('apps.learning_content.urls')),
    path('api/v1/dashboard/', dashboard_view, name='dashboard'),
] 