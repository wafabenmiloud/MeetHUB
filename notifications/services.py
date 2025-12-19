from django.contrib.auth import get_user_model
from .models import Notification

User = get_user_model()

# 1. Inscription à un cours
def notify_student_enrollment(enrollment):
    """
    Notify student about their enrollment in a course
    """
    Notification.objects.create(
        user=enrollment.student,
        title="Enrollment Confirmed",
        message=f"You have been enrolled in {enrollment.course.title}",
        notification_type='enrollment_confirmed'
    )

def notify_teacher_new_enrollment(enrollment):
    """Notification pour le professeur quand un étudiant s'inscrit"""
    Notification.objects.create(
        user=enrollment.course.teacher.user,  # Access the user through the teacher's user field
        title="Nouvel étudiant inscrit",
        message=f"{enrollment.student.get_full_name()} s'est inscrit à votre cours {enrollment.course.title}",
        notification_type='new_student'
    )

# 2. Publication d'un cours
def notify_admins_course_published(course):
    """Notification pour les administrateurs quand un cours est publié"""
    admins = User.objects.filter(is_staff=True)
    for admin in admins:
        Notification.objects.create(
            recipient=admin,
            title="Nouveau cours publié",
            message=f"Le cours {course.title} a été publié par {course.teacher.get_full_name()}",
            notification_type='new_course',
            content_object=course
        )

# 3. Ajout d'une nouvelle leçon
def notify_students_new_lesson(lesson):
    """Notification pour les étudiants quand une nouvelle leçon est ajoutée"""
    from enrollments.models import Enrollment
    course = lesson.module.course
    enrollments = Enrollment.objects.filter(
        course=course,
        status='active'
    ).select_related('student__user')
    
    for enrollment in enrollments:
        Notification.objects.create(
            recipient=enrollment.student.user,
            title="Nouvelle leçon disponible",
            message=f"Une nouvelle leçon est disponible : {lesson.title}",
            notification_type='new_lesson',
            content_object=lesson
        )

# 4. Ajout de matériel de cours
def notify_students_new_material(course, material):
    """Notification pour les étudiants quand du nouveau matériel est ajouté"""
    from enrollments.models import Enrollment
    enrollments = Enrollment.objects.filter(
        course=course,
        status='active'
    ).select_related('student__user')
    
    for enrollment in enrollments:
        Notification.objects.create(
            recipient=enrollment.student.user,
            title="Nouveau matériel de cours",
            message=f"Du nouveau matériel a été ajouté au cours {course.title}",
            notification_type='new_material',
            content_object=material
        )