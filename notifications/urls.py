from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'notifications'

# API Router
router = DefaultRouter()
router.register(r'api/notifications', views.NotificationViewSet, basename='notification')

urlpatterns = [
    # API Endpoints
    path('', include(router.urls)),
    
    # WebSocket Endpoint (handled by routing.py)
    
    # Template Views
    path('inbox/', views.NotificationTemplateView.as_view(), name='inbox'),
    
    # Legacy endpoints (keep for backward compatibility)
    path('mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('<int:pk>/mark-read/', views.mark_as_read, name='mark_read'),
]