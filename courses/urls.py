# courses/urls.py
from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    # Course URLs
    path('cours/', views.CourseListView.as_view(), name='list'),
    path('mes-cours/', views.MyCoursesView.as_view(), name='my_courses'),
    path('cours/creer/', views.CourseCreateView.as_view(), name='create'),
    path('cours/<slug:slug>/', views.CourseDetailView.as_view(), name='detail'),
    path('cours/<slug:slug>/sinscrire/', views.enroll_course, name='enroll'),
    path('cours/<slug:slug>/apprendre/', views.CourseLearnView.as_view(), name='learn'),
    path('cours/<slug:slug>/apprendre/<slug:module_slug>/<slug:lesson_slug>/', 
         views.CourseLearnView.as_view(), name='learn_lesson'),
    path('cours/<slug:slug>/modifier/', views.CourseUpdateView.as_view(), name='update'),
    path('cours/<slug:slug>/gerer/', views.CourseManageView.as_view(), name='manage'),
    path('cours/<slug:slug>/supprimer/', views.CourseDeleteView.as_view(), name='delete'),
    
    # Module URLs
    path('cours/<slug:course_slug>/module/ajouter/', 
         views.ModuleCreateView.as_view(), name='module_create'),
    path('module/<int:pk>/modifier/', 
         views.ModuleUpdateView.as_view(), name='module_edit'),
    path('module/<int:pk>/supprimer/', 
         views.ModuleDeleteView.as_view(), name='module_delete'),
    path('api/modules/organiser/', 
         views.update_module_order, name='update_module_order'),
    
    # Lesson URLs
    path('module/<int:module_pk>/lecon/ajouter/', 
         views.LessonCreateView.as_view(), name='lesson_create'),
    path('lecon/<int:pk>/modifier/', 
         views.LessonUpdateView.as_view(), name='lesson_edit'),
    path('lecon/<int:pk>/supprimer/', 
         views.LessonDeleteView.as_view(), name='lesson_delete'),
    path('api/lecons/organiser/', 
         views.update_lesson_order, name='update_lesson_order'),
    path('lecon/<int:lesson_id>/terminee/', 
         views.mark_lesson_complete, name='mark_lesson_complete'),
    
    # API endpoints
    path('api/inscriptions/<int:enrollment_id>/statut/', 
         views.update_enrollment_status, name='update_enrollment_status'),
]