# courses/views.py
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView, View
from django.db.models import Q
from django.urls import reverse_lazy, reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
import json
from django.core.exceptions import PermissionDenied
from notifications.models import Notification
from .models import Course, Module, Lesson
from enrollments.models import Enrollment
from .forms import CourseForm, ModuleForm, LessonForm

class CourseListView(LoginRequiredMixin, ListView):
    model = Course
    template_name = 'courses/course_list.html'
    context_object_name = 'courses'
    paginate_by = 10

    def get_queryset(self):
        # Récupérer tous les cours actifs avec le nombre d'inscriptions
        queryset = Course.objects.filter(is_active=True).annotate(
            num_enrollments=Count('enrollments')
        )
        
        # Filtrer par recherche si un terme est fourni
        search_query = self.request.GET.get('search', '')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(teacher__user__first_name__icontains=search_query) |
                Q(teacher__user__last_name__icontains=search_query)
            )
            
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        return context

class MyCoursesView(LoginRequiredMixin, ListView):
    model = Course
    template_name = 'courses/my_courses.html'
    context_object_name = 'enrollments'
    paginate_by = 10
    
    def get_queryset(self):
        # Récupérer les inscriptions de l'étudiant avec les détails du cours
        return Enrollment.objects.filter(
            student=self.request.user,
            status__in=['active', 'completed']
        ).select_related('course').order_by('-enrolled_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Ajouter des statistiques pour le tableau de bord
        enrollments = self.get_queryset()
        context['active_courses'] = enrollments.filter(status='active').count()
        context['completed_courses'] = enrollments.filter(status='completed').count()
        return context

class CourseDetailView(DetailView):
    model = Course
    template_name = 'courses/course_detail.html'
    context_object_name = 'course'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = self.get_object()
        context['modules'] = course.modules.all().prefetch_related('lessons')
        return context

class CourseCreateView(LoginRequiredMixin, CreateView):
    model = Course
    form_class = CourseForm
    template_name = 'courses/course_form.html'
    
    def form_valid(self, form):
        form.instance.teacher = self.request.user.teacher_profile
        messages.success(self.request, 'Course created successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('dashboard:teacher_dashboard')

class CourseUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Course
    form_class = CourseForm
    template_name = 'courses/course_form.html'
    
    def test_func(self):
        course = self.get_object()
        return self.request.user.teacher_profile == course.teacher
    
    def form_valid(self, form):
        messages.success(self.request, 'Course updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('dashboard:teacher_dashboard')

class CourseManageView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'courses/course_manage.html'
    
    def test_func(self):
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        return self.request.user.teacher_profile == course.teacher
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = get_object_or_404(Course, slug=self.kwargs['slug'])
        context['course'] = course
        context['modules'] = course.modules.all().prefetch_related('lessons')
        context['enrollments'] = course.enrollments.filter(status='active')
        return context

# Update the enroll_course view in courses/views.py
def enroll_course(request, slug):
    """
    View to handle course enrollment for students
    """
    course = get_object_or_404(Course, slug=slug)
    
    if not request.user.is_authenticated:
        messages.warning(request, 'Please log in to enroll in this course.')
        return redirect('accounts:login')
    
    if not hasattr(request.user, 'student_profile'):
        messages.error(request, 'Only students can enroll in courses.')
        return redirect('courses:detail', slug=slug)
    
    # Check if already enrolled
    enrollment_exists = Enrollment.objects.filter(
        student=request.user.student_profile,  # Updated to use student_profile
        course=course
    ).exists()
    
    if enrollment_exists:
        messages.info(request, 'You are already enrolled in this course.')
        return redirect('courses:detail', slug=slug)
    
    # Create new enrollment
    Enrollment.objects.create(
        student=request.user.student_profile,  # Updated to use student_profile
        course=course,
        status='pending'  # Or 'active' if no approval needed
    )
    
    messages.success(request, 'Successfully enrolled in the course!')
    return redirect('courses:detail', slug=slug)

class CourseLearnView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Course
    template_name = 'courses/learn.html'
    context_object_name = 'course'
    
    def test_func(self):
        course = self.get_object()
        return (hasattr(self.request.user, 'student_profile') and
                course.enrollments.filter(
                    student=self.request.user.student_profile,
                    status__in=['active', 'completed']
                ).exists())
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = self.get_object()
        
        # Get the requested module and lesson, or default to first ones
        module_slug = self.kwargs.get('module_slug')
        lesson_slug = self.kwargs.get('lesson_slug')
        
        if module_slug and lesson_slug:
            # Get specific lesson
            context['module'] = get_object_or_404(Module, course=course, slug=module_slug)
            context['current_lesson'] = get_object_or_404(Lesson, module=context['module'], slug=lesson_slug)
        else:
            # Default to first module and first lesson
            context['module'] = course.modules.first()
            context['current_lesson'] = context['module'].lessons.first() if context['module'] else None
        
        # Get user's enrollment
        context['enrollment'] = get_object_or_404(
            Enrollment,
            student=self.request.user.student_profile,
            course=course
        )
        
        # Get completed lessons for the current user
        context['completed_lessons'] = context['enrollment'].completed_lessons.all() if hasattr(context['enrollment'], 'completed_lessons') else []
        
        # Get next and previous lessons for navigation
        if context['current_lesson']:
            all_lessons = list(Lesson.objects.filter(module__course=course).order_by('module__order', 'order'))
            current_index = all_lessons.index(context['current_lesson'])
            
            if current_index > 0:
                context['previous_lesson'] = all_lessons[current_index - 1]
            if current_index < len(all_lessons) - 1:
                context['next_lesson'] = all_lessons[current_index + 1]
        progress = 0
        if course.modules.exists():
            total_lessons = Lesson.objects.filter(module__course=course).count()
            if total_lessons > 0:
                progress = int((len(context['completed_lessons']) / total_lessons) * 100)
        context['progress'] = progress
        context['total_lessons'] = total_lessons
        return context
class CourseDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Course
    template_name = 'courses/course_confirm_delete.html'
    success_url = reverse_lazy('dashboard:teacher_dashboard')
    
    def test_func(self):
        course = self.get_object()
        return self.request.user.teacher_profile == course.teacher
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Course deleted successfully!')
        return super().delete(request, *args, **kwargs)

# Module Views
class ModuleCreateView(LoginRequiredMixin, CreateView):
    model = Module
    form_class = ModuleForm
    template_name = 'courses/module_form.html'
    
    def form_valid(self, form):
        course = get_object_or_404(Course, slug=self.kwargs['course_slug'])
        form.instance.course = course
        form.instance.order = course.modules.count() + 1
        messages.success(self.request, 'Module created successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('courses:manage', kwargs={'slug': self.kwargs['course_slug']})

class ModuleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Module
    form_class = ModuleForm
    template_name = 'courses/module_form.html'
    
    def test_func(self):
        module = self.get_object()
        return self.request.user.teacher_profile == module.course.teacher
    
    def get_success_url(self):
        return reverse('courses:manage', kwargs={'slug': self.object.course.slug})

class ModuleDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Module
    template_name = 'courses/module_confirm_delete.html'
    
    def test_func(self):
        module = self.get_object()
        return self.request.user.teacher_profile == module.course.teacher
    
    def get_success_url(self):
        return reverse('courses:manage', kwargs={'slug': self.object.course.slug})

def update_module_order(request):
    if request.method == 'POST':
        order = json.loads(request.body).get('order')
        for item in order:
            Module.objects.filter(id=item['id']).update(order=item['order'])
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

# Lesson Views
class LessonCreateView(LoginRequiredMixin, CreateView):
    model = Lesson
    form_class = LessonForm
    template_name = 'courses/lesson_form.html'
    
    def form_valid(self, form):
        module = get_object_or_404(Module, id=self.kwargs['module_id'])
        form.instance.module = module
        form.instance.order = module.lessons.count() + 1
        messages.success(self.request, 'Lesson created successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('courses:manage', kwargs={'slug': self.object.module.course.slug})

class LessonUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Lesson
    form_class = LessonForm
    template_name = 'courses/lesson_form.html'
    
    def test_func(self):
        lesson = self.get_object()
        return self.request.user.teacher_profile == lesson.module.course.teacher
    
    def get_success_url(self):
        return reverse('courses:manage', kwargs={'slug': self.object.module.course.slug})

class LessonDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Lesson
    template_name = 'courses/lesson_confirm_delete.html'
    
    def test_func(self):
        lesson = self.get_object()
        return self.request.user.teacher_profile == lesson.module.course.teacher
    
    def get_success_url(self):
        return reverse('courses:manage', kwargs={'slug': self.object.module.course.slug})

def update_lesson_order(request):
    if request.method == 'POST':
        order = json.loads(request.body).get('order')
        for item in order:
            Lesson.objects.filter(id=item['id']).update(order=item['order'])
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@require_http_methods(["POST"])
@login_required
def update_enrollment_status(request, enrollment_id):
    """
    Vue API pour mettre à jour le statut d'une inscription
    Utilisé pour accepter/refuser les demandes d'inscription
    """
    try:
        enrollment = get_object_or_404(Enrollment, id=enrollment_id)
        
        # Vérifier que l'utilisateur est bien l'enseignant du cours
        if request.user.teacher_profile != enrollment.course.teacher:
            raise PermissionDenied("Vous n'avez pas la permission de modifier cette inscription.")
        
        data = json.loads(request.body)
        new_status = data.get('status')
        
        # Valider le statut
        valid_statuses = dict(Enrollment.ENROLLMENT_STATUS).keys()
        if new_status not in valid_statuses:
            return JsonResponse(
                {'error': 'Statut invalide'}, 
                status=400
            )
        
        # Mettre à jour le statut
        old_status = enrollment.status
        enrollment.status = new_status
        enrollment.save()
        
        # Créer une notification pour l'étudiant
        if old_status != new_status:
            if new_status == 'active':
                title = f"Inscription acceptée - {enrollment.course.title}"
                message = f"Votre demande d'inscription au cours '{enrollment.course.title}' a été acceptée."
                notification_type = 'success'
            elif new_status == 'rejected':
                title = f"Inscription refusée - {enrollment.course.title}"
                message = f"Votre demande d'inscription au cours '{enrollment.course.title}' a été refusée."
                notification_type = 'warning'
            else:
                title = f"Mise à jour de votre inscription"
                message = f"Le statut de votre inscription au cours '{enrollment.course.title}' a été mis à jour."
                notification_type = 'info'
            
            # Créer la notification
            Notification.objects.create(
                user=enrollment.student,
                title=title,
                message=message,
                notification_type=notification_type,
                url=reverse('courses:detail', kwargs={'slug': enrollment.course.slug})
            )
        
        return JsonResponse({
            'status': 'success',
            'new_status': enrollment.get_status_display(),
            'new_status_class': 'success' if new_status == 'active' else 'warning' if new_status == 'pending' else 'danger'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Données JSON invalides'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

# Add to courses/views.py
@login_required
def mark_lesson_complete(request, lesson_id):
    """Mark a lesson as completed for the current student"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    if not hasattr(request.user, 'student_profile'):
        return HttpResponseForbidden("Only students can complete lessons")
    
    enrollment = get_object_or_404(
        Enrollment,
        student=request.user.student_profile,
        course=lesson.module.course
    )
    
    # Add the lesson to completed_lessons if not already there
    if not enrollment.completed_lessons.filter(id=lesson_id).exists():
        enrollment.completed_lessons.add(lesson)
        messages.success(request, f'Marked "{lesson.title}" as completed!')
    else:
        messages.info(request, 'This lesson is already marked as completed')
    
    return redirect('courses:learn_lesson', 
                   course_slug=lesson.module.course.slug,
                   module_slug=lesson.module.slug,
                   lesson_slug=lesson.slug)