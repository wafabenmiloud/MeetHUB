# enrollments/urls.py
from django.urls import path
from . import views

app_name = 'enrollments'

urlpatterns = [
    # Vues existantes
    path('', views.EnrollmentListView.as_view(), name='list'),
    path('mes-cours/', views.MyCoursesView.as_view(), name='my_courses'),
    path('demande/<int:course_id>/', views.RequestEnrollmentView.as_view(), name='request'),
    path('<int:pk>/modifier/', views.UpdateEnrollmentView.as_view(), name='update'),
    
    # Nouvelles vues pour la gestion des inscriptions
    path('en-attente/', views.PendingEnrollmentsView.as_view(), name='pending_enrollments'),
    path('api/<int:pk>/statut/', views.EnrollmentStatusUpdateView.as_view(), name='update_status'),
]