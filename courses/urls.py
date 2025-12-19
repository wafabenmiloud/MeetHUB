# courses/urls.py
from django.urls import path, include
from . import views

app_name = 'courses'

# Course URLs
course_patterns = [
    path('', views.CourseListView.as_view(), name='list'),
    path('creer/', views.CourseCreateView.as_view(), name='create'),
    path('<slug:slug>/', views.CourseDetailView.as_view(), name='detail'),
    path('<slug:slug>/sinscrire/', views.enroll_course, name='enroll'),
    path('<slug:slug>/apprendre/', views.CourseLearnView.as_view(), name='learn'),
    path('<slug:slug>/modifier/', views.CourseUpdateView.as_view(), name='update'),
    path('<slug:slug>/gerer/', views.CourseManageView.as_view(), name='manage'),
    path('<slug:slug>/supprimer/', views.CourseDeleteView.as_view(), name='delete'),
]

# Module URLs
module_patterns = [
    path('ajouter/<slug:course_slug>/', views.ModuleCreateView.as_view(), name='module_create'),
    path('modifier/<int:pk>/', views.ModuleUpdateView.as_view(), name='module_edit'),
    path('supprimer/<int:pk>/', views.ModuleDeleteView.as_view(), name='module_delete'),
]

# Lesson URLs
lesson_patterns = [
    path('ajouter/<int:module_pk>/', views.LessonCreateView.as_view(), name='lesson_create'),
    path('modifier/<int:pk>/', views.LessonUpdateView.as_view(), name='lesson_edit'),
    path('supprimer/<int:pk>/', views.LessonDeleteView.as_view(), name='lesson_delete'),
]

# Material URLs
material_patterns = [
    path('ajouter/<int:lesson_id>/', views.MaterialCreateView.as_view(), name='add_material'),
    path('supprimer/<int:pk>/', views.MaterialDeleteView.as_view(), name='delete_material'),
]

# API Endpoints
api_patterns = [
    path('enrollments/<int:enrollment_id>/status/', 
         views.update_enrollment_status, 
         name='update_enrollment_status'),
    path('modules/organiser/', 
         views.update_module_order, 
         name='update_module_order'),
    path('lecons/organiser/', 
         views.update_lesson_order, 
         name='update_lesson_order'),
    path('lecon/<int:lesson_id>/terminee/', 
         views.mark_lesson_complete, 
         name='mark_lesson_complete'),
]

# User-specific patterns
user_patterns = [
    path('mes-cours/', views.MyCoursesView.as_view(), name='my_courses'),
    path('mes-cours/en-attente/', 
         views.PendingEnrollmentsView.as_view(), 
         name='pending_enrollments'),
]

# Combine all URL patterns
urlpatterns = [
    path('cours/', include(course_patterns)),
    path('module/', include(module_patterns)),
    path('lecon/', include(lesson_patterns)),
    path('material/', include(material_patterns)),
    path('api/', include(api_patterns)),
] + user_patterns