# dashboard/views.py
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from courses.models import Course

# dashboard/views.py
class DashboardHomeView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        if hasattr(request.user, 'teacher_profile'):
            return redirect('dashboard:teacher_dashboard')
        elif hasattr(request.user, 'student_profile'):
            return redirect('dashboard:student_dashboard')
        elif request.user.is_superuser:
            return redirect('dashboard:admin_dashboard')
        return redirect('home')

# dashboard/views.py
class StudentDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'dashboard/student_dashboard.html'
    
    def test_func(self):
        return hasattr(self.request.user, 'student_profile')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student = self.request.user.student_profile
        context['enrolled_courses'] = student.enrollments.all()
        context['upcoming_assignments'] = Assignment.get_upcoming_assignments(student)
        return context


class TeacherDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'dashboard/teacher_dashboard.html'
    
    def test_func(self):
        return hasattr(self.request.user, 'teacher_profile')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['courses'] = Course.objects.filter(teacher=self.request.user.teacher_profile)
        return context

# views.py


class AdminDashboardView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'dashboard/admin_dashboard.html'
    
    def test_func(self):
        return self.request.user.is_superuser
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        User = get_user_model()
        
        # User statistics
        total_users = User.objects.count()
        new_users_this_month = User.objects.filter(
            date_joined__month=timezone.now().month
        ).count()
        
        # Course statistics
        total_courses = Course.objects.count()
        active_courses = Course.objects.filter(is_active=True).count()
        
        # Recent activity
        recent_enrollments = (
            Enrollment.objects
            .select_related('student', 'course')
            .order_by('-enrolled_at')[:5]
        )
        
        context.update({
            'total_users': total_users,
            'new_users_this_month': new_users_this_month,
            'total_courses': total_courses,
            'active_courses': active_courses,
            'recent_enrollments': recent_enrollments,
        })
        return context