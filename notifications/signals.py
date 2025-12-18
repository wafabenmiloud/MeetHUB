# notifications/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from enrollments.models import Enrollment
from assignments.models import Submission
from courses.models import Course

@receiver(post_save, sender=Enrollment)
def handle_new_enrollment(sender, instance, created, **kwargs):
    if created:
        from .services import notify_new_enrollment
        notify_new_enrollment(instance)

@receiver(post_save, sender=Submission)
def handle_assignment_submitted(sender, instance, created, **kwargs):
    if created:
        from .services import notify_assignment_submitted
        notify_assignment_submitted(instance)

@receiver(post_save, sender=Course)
def handle_course_status_change(sender, instance, created, **kwargs):
    # Notify admins when a new course is submitted for approval
    if (created or 'status' in instance.get_dirty_fields()) and instance.status == 'pending':
        from .services import notify_course_pending
        notify_course_pending(instance)