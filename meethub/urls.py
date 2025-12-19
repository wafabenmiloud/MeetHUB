from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView, RedirectView
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

# App namespace for URL reversing
app_name = 'meethub'

schema_view = get_schema_view(
   openapi.Info(
      title="MeetHUB API",
      default_version='v1',
      description="API documentation for MeetHUB",
      terms_of_service="https://www.meethub.com/terms/",
      contact=openapi.Contact(email="contact@meethub.com"),
      license=openapi.License(name="MIT License"),
   ),
   public=True,
   permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # API
    path('api/', include(('api.urls', 'api'), namespace='api')),
    
    # Apps - Using consistent include pattern with app_name and namespace
    path('accounts/', include(('accounts.urls', 'accounts'), namespace='accounts')),
    path('courses/', include(('courses.urls', 'courses'), namespace='courses')),
    path('enrollments/', include(('enrollments.urls', 'enrollments'), namespace='enrollments')),
    path('notifications/', include(('notifications.urls', 'notifications'), namespace='notifications')),
    path('dashboard/', include(('dashboard.urls', 'dashboard'), namespace='dashboard')),
    
    # Home
    path('', TemplateView.as_view(template_name='home.html'), name='home'),
    path('home/', RedirectView.as_view(pattern_name='home', permanent=False), name='home_redirect'),
    
    # API Documentation
    path('api/docs/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('api/redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
# In your main urls.py
if settings.DEBUG:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns