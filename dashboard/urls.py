# dashboard/urls.py
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.DashboardHomeView.as_view(), name='home'),
    path('teacher/', views.TeacherDashboardView.as_view(), name='teacher_dashboard'),
    path('student/', views.StudentDashboardView.as_view(), name='student_dashboard'),
]