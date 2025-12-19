# enrollments/views.py
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView, View
from django.urls import reverse_lazy, reverse
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse
import json
from courses.models import Lesson

from .models import Enrollment, Grade
from courses.models import Course
from notifications.models import Notification

class EnrollmentListView(LoginRequiredMixin, ListView):
    model = Enrollment
    template_name = 'enrollments/enrollment_list.html'
    context_object_name = 'enrollments'
    
    def get_queryset(self):
        if hasattr(self.request.user, 'teacher_profile'):
            return Enrollment.objects.filter(course__teacher=self.request.user.teacher_profile)
        return Enrollment.objects.filter(student=self.request.user)

class RequestEnrollmentView(LoginRequiredMixin, CreateView):
    model = Enrollment
    fields = []
    template_name = 'enrollments/enrollment_form.html'
    
    def form_valid(self, form):
        course = get_object_or_404(Course, pk=self.kwargs['course_id'])
        if Enrollment.objects.filter(student=self.request.user, course=course).exists():
            messages.warning(self.request, 'You have already requested enrollment in this course.')
            return super().form_invalid(form)
            
        form.instance.student = self.request.user
        form.instance.course = course
        messages.success(self.request, 'Enrollment request sent successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('courses:detail', kwargs={'pk': self.kwargs['course_id']})

class UpdateEnrollmentView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Enrollment
    fields = ['status']
    template_name = 'enrollments/enrollment_update.html'
    
    def test_func(self):
        enrollment = self.get_object()
        return (self.request.user == enrollment.course.teacher.user or 
                self.request.user.is_staff)
    
    def form_valid(self, form):
        messages.success(self.request, 'Enrollment updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('enrollments:list')

class PendingEnrollmentsView(LoginRequiredMixin, ListView):
    """
    Vue pour afficher les demandes d'inscription en attente pour les enseignants
    """
    model = Enrollment
    template_name = 'enrollments/pending_enrollments.html'
    context_object_name = 'enrollments'
    paginate_by = 10
    
    def get_queryset(self):
        # Ne montrer que les inscriptions en attente pour les cours de l'enseignant
        return Enrollment.objects.filter(
            status='pending',
            course__teacher=self.request.user.teacher_profile
        ).select_related('student', 'course')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Ajouter le nombre total de demandes en attente pour la navbar
        context['pending_count'] = self.get_queryset().count()
        return context

class EnrollmentStatusUpdateView(LoginRequiredMixin, View):
    """
    Vue API pour mettre à jour le statut d'une inscription
    """
    def post(self, request, *args, **kwargs):
        try:
            enrollment = get_object_or_404(Enrollment, id=kwargs.get('pk'))
            
            # Vérifier que l'utilisateur est bien l'enseignant du cours
            if request.user.teacher_profile != enrollment.course.teacher:
                return JsonResponse(
                    {'error': 'Vous n\'avez pas la permission de modifier cette inscription.'}, 
                    status=403
                )
            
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
                self._create_notification(enrollment, new_status)
            
            return JsonResponse({
                'status': 'success',
                'new_status': enrollment.get_status_display(),
                'new_status_class': self._get_status_class(new_status)
            })
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Données JSON invalides'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    def _create_notification(self, enrollment, new_status):
        """Crée une notification pour l'étudiant"""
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
        
        Notification.objects.create(
            user=enrollment.student,
            title=title,
            message=message,
            notification_type=notification_type,
            url=reverse('courses:detail', kwargs={'slug': enrollment.course.slug})
        )
    
    def _get_status_class(self, status):
        """Retourne la classe CSS en fonction du statut"""
        status_classes = {
            'pending': 'warning',
            'active': 'success',
            'rejected': 'danger',
            'completed': 'info',
            'dropped': 'secondary'
        }
        return status_classes.get(status, 'secondary')

class MyCoursesView(LoginRequiredMixin, TemplateView):
    template_name = 'enrollments/my_courses.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if hasattr(user, 'student_profile'):
            # Pour les étudiants, afficher les cours auxquels ils sont inscrits
            context['enrolled_courses'] = user.course_enrollments.select_related('course').filter(
                status='active'  # ou 'approved' selon votre logique
            )
            # Cours disponibles pour s'inscrire
            enrolled_course_ids = user.course_enrollments.values_list('course_id', flat=True)
            context['available_courses'] = Course.objects.exclude(
                id__in=enrolled_course_ids
            ).filter(is_active=True)
            
        elif hasattr(user, 'teacher_profile'):
            # Pour les enseignants, afficher les cours qu'ils enseignent
            context['teaching_courses'] = user.teacher_profile.courses_taught.all()
            # Autres cours disponibles
            context['available_courses'] = Course.objects.filter(
                is_active=True
            ).exclude(teacher=user.teacher_profile)
        
        return context

@login_required
def complete_lesson(request, enrollment_id, lesson_id):
    enrollment = get_object_or_404(
        request.user.enrollments,
        id=enrollment_id,
        status__in=['active', 'pending']  # Only allow active/pending enrollments
    )
    lesson = get_object_or_404(
        'courses.Lesson',
        id=lesson_id,
        module__course=enrollment.course
    )
    
    # Mark lesson as completed
    enrollment.completed_lessons.add(lesson)
    
    # Check if all lessons are completed
    total_lessons = Lesson.objects.filter(module__course=enrollment.course).count()
    completed_lessons = enrollment.completed_lessons.count()
    
    if total_lessons > 0 and completed_lessons >= total_lessons:
        enrollment.status = 'completed'
        enrollment.save()
        messages.success(request, 'Félicitations! Vous avez terminé ce cours!')
    else:
        messages.success(request, 'Leçon marquée comme terminée!')
    
    return redirect('courses:learn_lesson', 
                   course_slug=enrollment.course.slug,
                   module_slug=lesson.module.slug,
                   lesson_slug=lesson.slug)