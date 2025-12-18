from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views import (
    RegisterView, UserProfileView, UserViewSet, StudentViewSet, TeacherViewSet,
    CourseViewSet, ModuleViewSet, LessonViewSet, EnrollmentViewSet, GradeViewSet,
    NotificationViewSet, AnnouncementViewSet
)
from django.conf import settings
from django.conf.urls.static import static

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'students', StudentViewSet)
router.register(r'teachers', TeacherViewSet)
router.register(r'courses', CourseViewSet)
router.register(r'enrollments', EnrollmentViewSet, basename='enrollment')
router.register(r'grades', GradeViewSet)
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'announcements', AnnouncementViewSet)

# Nested routes for modules and lessons
courses_router = DefaultRouter()
courses_router.register(r'modules', ModuleViewSet, basename='course-module')

modules_router = DefaultRouter()
modules_router.register(r'lessons', LessonViewSet, basename='module-lesson')

urlpatterns = [
    # Authentication
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/me/', UserProfileView.as_view(), name='user_profile'),
    
    # Main API routes
    path('', include(router.urls)),
    
    # Nested routes
    path('courses/<int:course_pk>/', include(courses_router.urls)),
    path('courses/<int:course_pk>/modules/<int:module_pk>/', include(modules_router.urls)),
]