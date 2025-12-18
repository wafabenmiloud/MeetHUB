# notifications/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from enrollments.models import Enrollment
from assignments.models import Submission
from courses.models import Course
# notifications/signals.py
from django.db.models.signals import post_save
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Notification

@receiver(post_save, sender=Notification)
def send_notification_websocket(sender, instance, created, **kwargs):
    if not created:
        return
        
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"notifications_{instance.recipient.id}",
        {
            "type": "send_notification",
            "content": {
                "id": instance.id,
                "title": instance.title,
                "message": instance.message,
                "url": instance.get_absolute_url(),
                "type": instance.notification_type,
                "created_at": instance.created_at.isoformat(),
                "is_read": instance.is_read
            }
        }
    )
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