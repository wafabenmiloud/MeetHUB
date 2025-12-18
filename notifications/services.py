from django.contrib.auth import get_user_model
from .models import Notification

User = get_user_model()

def notify_assignment_graded(submission):
    Notification.create_notification(
        recipient=submission.student.user,
        title="Note reçue",
        message=f"Vous avez reçu une note pour {submission.assignment.title}: {submission.grade}",
        notification_type='grade',
        content_object=submission,
        url=submission.get_absolute_url()
    )

def notify_new_announcement(announcement, course):
    from courses.models import Enrollment
    recipients = User.objects.filter(
        enrollments__course=course,
        enrollments__status='active'
    )
    for recipient in recipients:
        Notification.create_notification(
            recipient=recipient,
            title=f"Nouvelle annonce: {announcement.title}",
            message=announcement.content[:200] + '...',
            notification_type='announcement',
            content_object=announcement,
            url=announcement.get_absolute_url()
        )

def notify_lesson_available(lesson):
    from courses.models import Enrollment
    course = lesson.module.course
    recipients = User.objects.filter(
        enrollments__course=course,
        enrollments__status='active'
    )
    for recipient in recipients:
        Notification.create_notification(
            recipient=recipient,
            title="Nouvelle leçon disponible",
            message=f"La leçon {lesson.title} est maintenant disponible",
            notification_type='lesson_available',
            content_object=lesson,
            url=lesson.get_absolute_url()
        )

def notify_course_review(review):
    Notification.create_notification(
        recipient=review.course.teacher.user,
        title="Nouvel avis reçu",
        message=f"Vous avez reçu un nouvel avis pour {review.course.title}",
        notification_type='course_review',
        content_object=review,
        url=review.get_absolute_url()
    )
# notifications/services.py (add these functions)

def notify_new_enrollment(enrollment):
    """Notify teacher when a new student enrolls in their course"""
    Notification.create_notification(
        recipient=enrollment.course.teacher.user,
        title="Nouvel étudiant inscrit",
        message=f"{enrollment.student.get_full_name()} s'est inscrit à votre cours {enrollment.course.title}",
        notification_type='enrollment',
        content_object=enrollment,
        url=reverse('courses:enrollments', args=[enrollment.course.slug])
    )

def notify_assignment_submitted(submission):
    """Notify teacher when a student submits an assignment"""
    Notification.create_notification(
        recipient=submission.assignment.course.teacher.user,
        title="Devoir soumis",
        message=f"{submission.student.get_full_name()} a soumis le devoir {submission.assignment.title}",
        notification_type='assignment_submitted',
        content_object=submission,
        url=reverse('assignments:submission_detail', args=[submission.id])
    )

def notify_course_pending(course):
    """Notify admins when a new course is submitted for approval"""
    admins = User.objects.filter(is_staff=True)
    
    for admin in admins:
        Notification.create_notification(
            recipient=admin,
            title="Nouveau cours en attente",
            message=f"{course.teacher.get_full_name()} a soumis un nouveau cours: {course.title}",
            notification_type='course_pending',
            content_object=course,
            url=reverse('admin:courses_course_change', args=[course.id])
        )