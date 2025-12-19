# courses/views.py
from django.db import models  # Add this import at the top with other imports

from django.db.models import Q

from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView, View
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
from django.views.generic import CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .models import Lesson, LessonMaterial
from .forms import LessonMaterialForm
# In courses/views.py
from django.template.defaulttags import register

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, None)
# Course Views
class MyCoursesView(LoginRequiredMixin, ListView):
    model = Enrollment
    template_name = 'courses/my_courses.html'
    context_object_name = 'enrollments'
    paginate_by = 10
    
    def get_queryset(self):
        # Get student's enrollments with course details
        return Enrollment.objects.filter(
            student=self.request.user,
            status__in=['active', 'completed']
        ).select_related('course').order_by('-enrolled_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add statistics for the dashboard
        enrollments = self.get_queryset()
        context['active_courses'] = enrollments.filter(status='active').count()
        context['completed_courses'] = enrollments.filter(status='completed').count()
        return context
class CourseListView(ListView):
    model = Course
    template_name = 'courses/course_list.html'
    context_object_name = 'courses'
    paginate_by = 10

    def get_queryset(self):
        queryset = Course.objects.filter(is_active=True).select_related('teacher__user').prefetch_related('modules')
        
        # Add annotations for better performance
        if self.request.user.is_authenticated:
            # Add enrollment status for the current user
            from django.db.models import Case, When, Value, CharField
            from django.db.models.functions import Coalesce
            
            queryset = queryset.annotate(
                user_enrollment_status=Coalesce(
                    Enrollment.objects.filter(
                        student=self.request.user,
                        course=models.OuterRef('pk')  # Now models is imported
                    ).values('status')[:1],
                    Value('not_enrolled')
                )
            )
        
        # Rest of the method remains the same
        search_query = self.request.GET.get('search', '')
        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(teacher__user__username__icontains=search_query)
            )
        return queryset
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        context['is_teacher'] = hasattr(self.request.user, 'teacher_profile')
        
        # Add enrollment status for the current user
        if self.request.user.is_authenticated:
            enrollments = {
                e.course_id: e.status 
                for e in Enrollment.objects.filter(
                    student=self.request.user,
                    course__in=context['object_list']
                ).only('course_id', 'status')
            }
            context['user_enrollments'] = enrollments
        # Add to CourseListView's get_context_data
        if hasattr(self.request.user, 'teacher_profile'):
            from django.db.models import Count, Q
            from collections import defaultdict
            
            # Get pending enrollments count for each course
            pending_counts = defaultdict(int)
            for course_id, count in Enrollment.objects.filter(
                course__in=context['object_list'],
                status='pending'
            ).values_list('course').annotate(count=Count('id')):
                pending_counts[course_id] = count
            
            context['pending_enrollments'] = dict(pending_counts)
        return context
class CourseDetailView(DetailView):
    model = Course
    template_name = 'courses/course_detail.html'
    context_object_name = 'course'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = self.get_object()
        
        if self.request.user.is_authenticated:
            if hasattr(self.request.user, 'student_profile'):
                context['is_enrolled'] = course.enrollments.filter(
                    student=self.request.user,
                    status__in=['active', 'completed']
                ).exists()
        
        return context

class CourseLearnView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Course
    template_name = 'courses/learn.html'
    context_object_name = 'course'
    
    def test_func(self):
        course = self.get_object()
        return (hasattr(self.request.user, 'student_profile') and
                course.enrollments.filter(
                    student=self.request.user,
                    status__in=['active', 'completed']
                ).exists())
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = self.get_object()
        
        # Get the requested module and lesson from GET parameters
        module_id = self.request.GET.get('module')
        lesson_id = self.request.GET.get('lesson')
        
        if module_id and lesson_id:
            # Get specific lesson using IDs
            context['module'] = get_object_or_404(Module, id=module_id, course=course)
            context['current_lesson'] = get_object_or_404(Lesson, id=lesson_id, module=context['module'])
        else:
            # Default to first module and first lesson
            context['module'] = course.modules.first()
            context['current_lesson'] = context['module'].lessons.first() if context['module'] else None
        
        # Get user's enrollment
        context['enrollment'] = get_object_or_404(
            Enrollment,
            student=self.request.user,
            course=course
        )
        
        # Get completed lessons for the current user
        context['completed_lessons'] = context['enrollment'].completed_lessons.all() if hasattr(context['enrollment'], 'completed_lessons') else []
        
        # Get next and previous lessons for navigation
        if context['current_lesson']:
            all_lessons = list(Lesson.objects.filter(module__course=course).order_by('module__order', 'order'))
            current_index = all_lessons.index(context['current_lesson'])
            
            if current_index > 0:
                prev_lesson = all_lessons[current_index - 1]
                context['previous_lesson'] = f"?module={prev_lesson.module.id}&lesson={prev_lesson.id}"
            
            if current_index < len(all_lessons) - 1:
                next_lesson = all_lessons[current_index + 1]
                context['next_lesson'] = f"?module={next_lesson.module.id}&lesson={next_lesson.id}"
        
        # Calculate progress
        progress = 0
        if course.modules.exists():
            total_lessons = Lesson.objects.filter(module__course=course).count()
            if total_lessons > 0:
                progress = int((len(context['completed_lessons']) / total_lessons) * 100)
        
        context['progress'] = progress
        context['total_lessons'] = Lesson.objects.filter(module__course=course).count()
        
        return context
class CourseManageView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Course
    template_name = 'courses/manage_course.html'
    context_object_name = 'course'
    
    def test_func(self):
        course = self.get_object()
        return self.request.user == course.teacher.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        course = self.get_object()
        
        # Get all modules with their lessons
        modules = course.modules.all().prefetch_related('lessons').order_by('order')
        context['modules'] = modules
        
        # Get pending enrollments
        context['pending_enrollments'] = course.enrollments.filter(
            status='pending'
        ).select_related('student')
        
        # Get active students
        context['active_students'] = course.enrollments.filter(
            status='active'
        ).select_related('student')
        
        # Add statistics
        context['total_students'] = course.enrollments.count()
        context['total_lessons'] = Lesson.objects.filter(module__course=course).count()
        context['completed_lessons'] = LessonCompletion.objects.filter(
            enrollment__course=course,
            completed=True
        ).count()
        
        return context
class CourseCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Course
    form_class = CourseForm
    template_name = 'courses/course_form.html'

    def test_func(self):
        return hasattr(self.request.user, 'teacher_profile')

    def form_valid(self, form):
        form.instance.teacher = self.request.user.teacher_profile
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.slug})

class CourseUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Course
    form_class = CourseForm
    template_name = 'courses/course_form.html'

    def test_func(self):
        course = self.get_object()
        return self.request.user == course.teacher.user

    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'slug': self.object.slug})

class CourseDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Course
    template_name = 'courses/course_confirm_delete.html'
    success_url = reverse_lazy('courses:list')

    def test_func(self):
        course = self.get_object()
        return self.request.user == course.teacher.user

# Enrollment Views
class PendingEnrollmentsView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = Enrollment
    template_name = 'courses/pending_enrollments.html'
    context_object_name = 'enrollments'
    
    def test_func(self):
        return hasattr(self.request.user, 'teacher_profile')
    
    def get_queryset(self):
        return Enrollment.objects.filter(
            course__teacher__user=self.request.user,
            status='pending'
        ).select_related('student', 'course')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_tab'] = 'pending_enrollments'
        return context

@require_http_methods(["POST"])
@login_required
def update_enrollment_status(request, enrollment_id):
    try:
        # Get the enrollment
        enrollment = get_object_or_404(
            Enrollment.objects.select_related('student', 'course', 'course__teacher__user'),
            id=enrollment_id,
            course__teacher__user=request.user
        )
        
        # Parse JSON data
        try:
            data = json.loads(request.body)
            new_status = data.get('status')
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
        
        # Validate status
        if new_status not in ['active', 'rejected']:
            return JsonResponse({'status': 'error', 'message': 'Invalid status'}, status=400)
        
        # Update enrollment status
        enrollment.status = new_status
        enrollment.save()
        
        # Create notification for student if approved
        if new_status == 'active':
            Notification.objects.create(
                user=enrollment.student,  # The student who gets notified
                title="Enrollment Approved",
                message=f"Your enrollment for {enrollment.course.title} has been approved!",
                notification_type='enrollment_approved',
                content_type=ContentType.objects.get_for_model(enrollment),
                object_id=enrollment.id
        )
        
        return JsonResponse({'status': 'success'})
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@login_required
def enroll_course(request, slug):
    course = get_object_or_404(Course, slug=slug)
    
    # Check if user is a student
    if not hasattr(request.user, 'student_profile'):
        messages.error(request, "Seuls les étudiants peuvent s'inscrire aux cours.")
        return redirect('courses:detail', slug=slug)
    
    # Check if already enrolled
    existing_enrollment = Enrollment.objects.filter(
        student=request.user,
        course=course
    ).first()
    
    if existing_enrollment:
        if existing_enrollment.status == 'pending':
            messages.info(request, "Votre demande d'inscription est en attente d'approbation.")
        elif existing_enrollment.status == 'active':
            messages.info(request, "Vous êtes déjà inscrit à ce cours.")
        elif existing_enrollment.status == 'rejected':
            messages.warning(request, "Votre demande d'inscription a été refusée.")
        return redirect('courses:detail', slug=slug)
    
    # Create new enrollment
    enrollment = Enrollment.objects.create(
        student=request.user,
        course=course,
        status='pending'
    )
    
    # Create notification for teacher
    Notification.objects.create(
        user=course.teacher.user,  # The recipient of the notification
        title=f"New Enrollment Request",
        message=f"{request.user.get_full_name()} wants to enroll in your course: {course.title}",
        notification_type='enrollment_request',
        content_type=ContentType.objects.get_for_model(Enrollment),
        object_id=enrollment.id
    )
    
    messages.success(request, "Votre demande d'inscription a été envoyée à l'enseignant.")
    return redirect('courses:detail', slug=slug)
# Module Views
class ModuleCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Module
    form_class = ModuleForm
    template_name = 'courses/module_form.html'

    def test_func(self):
        course = get_object_or_404(Course, slug=self.kwargs['course_slug'])
        return self.request.user == course.teacher.user

    def form_valid(self, form):
        course = get_object_or_404(Course, slug=self.kwargs['course_slug'])
        form.instance.course = course
        form.instance.order = course.modules.count() + 1
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.course.slug})

class ModuleUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Module
    form_class = ModuleForm
    template_name = 'courses/module_form.html'

    def test_func(self):
        module = self.get_object()
        return self.request.user == module.course.teacher.user

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.course.slug})

class ModuleDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Module
    template_name = 'courses/module_confirm_delete.html'

    def test_func(self):
        module = self.get_object()
        return self.request.user == module.course.teacher.user

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.course.slug})

# Lesson Views
class LessonCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Lesson
    form_class = LessonForm
    template_name = 'courses/lesson_form.html'

    def test_func(self):
        module = get_object_or_404(Module, pk=self.kwargs['module_pk'])
        return self.request.user == module.course.teacher.user

    def form_valid(self, form):
        module = get_object_or_404(Module, pk=self.kwargs['module_pk'])
        form.instance.module = module
        form.instance.order = module.lessons.count() + 1
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.module.course.slug})

class LessonUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Lesson
    form_class = LessonForm
    template_name = 'courses/lesson_form.html'

    def test_func(self):
        lesson = self.get_object()
        return self.request.user == lesson.module.course.teacher.user

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.module.course.slug})

class LessonDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Lesson
    template_name = 'courses/lesson_confirm_delete.html'

    def test_func(self):
        lesson = self.get_object()
        return self.request.user == lesson.module.course.teacher.user

    def get_success_url(self):
        return reverse_lazy('courses:manage', kwargs={'slug': self.object.module.course.slug})

# Lesson Material Views
class MaterialCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = LessonMaterial
    form_class = LessonMaterialForm
    template_name = 'courses/material_form.html'

    def test_func(self):
        lesson = get_object_or_404(Lesson, pk=self.kwargs['lesson_id'])
        return self.request.user == lesson.module.course.teacher.user

    def form_valid(self, form):
        lesson = get_object_or_404(Lesson, pk=self.kwargs['lesson_id'])
        form.instance.lesson = lesson
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('courses:lesson_detail', kwargs={'pk': self.object.lesson.id})

class MaterialDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = LessonMaterial
    template_name = 'courses/material_confirm_delete.html'

    def test_func(self):
        material = self.get_object()
        return self.request.user == material.lesson.module.course.teacher.user

    def get_success_url(self):
        return reverse_lazy('courses:lesson_detail', kwargs={'pk': self.object.lesson.id})

# API Views
@login_required
@require_http_methods(["POST"])
def update_lesson_order(request):
    try:
        data = json.loads(request.body)
        order_data = data.get('order', [])
        
        for item in order_data:
            lesson = get_object_or_404(
                Lesson,
                id=item.get('id'),
                module__course__teacher__user=request.user
            )
            lesson.order = item.get('order', 0)
            lesson.save()
        
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def update_module_order(request):
    try:
        data = json.loads(request.body)
        order_data = data.get('order', [])
        
        for item in order_data:
            module = get_object_or_404(
                Module,
                id=item.get('id'),
                course__teacher__user=request.user
            )
            module.order = item.get('order', 0)
            module.save()
        
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

@login_required
def mark_lesson_complete(request, lesson_id):
    """Mark a lesson as completed for the current student"""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    if not hasattr(request.user, 'student_profile'):
        return JsonResponse({'status': 'error', 'message': 'Only students can complete lessons'}, status=403)
    
    enrollment = get_object_or_404(
        Enrollment,
        student=request.user,
        course=lesson.module.course,
        status='active'
    )
    
    # Add the lesson to completed_lessons if not already there
    if lesson not in enrollment.completed_lessons.all():
        enrollment.completed_lessons.add(lesson)
        return JsonResponse({'status': 'success', 'completed': True})
    
    return JsonResponse({'status': 'success', 'completed': False})