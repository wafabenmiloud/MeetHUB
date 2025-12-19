from django.db.models.signals import post_save
from django.dispatch import receiver
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Notification
from enrollments.models import Enrollment
from notifications.services import notify_student_enrollment, notify_teacher_new_enrollment

@receiver(post_save, sender=Enrollment)
def handle_new_enrollment(sender, instance, created, **kwargs):
    if created:
        notify_student_enrollment(instance)
        notify_teacher_new_enrollment(instance)

@receiver(post_save, sender=Notification)
def send_notification(sender, instance, created, **kwargs):
    if not created:
        return
    
    channel_layer = get_channel_layer()
    group_name = f'notifications_{instance.user.id}'
    
    # Get URL safely
    url = getattr(instance, 'url', '')
    if not url and hasattr(instance, 'get_absolute_url'):
        url = instance.get_absolute_url()
    
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': 'send_notification',
            'notification': {
                'id': instance.id,
                'title': instance.title,
                'message': instance.message,
                'url': url or '#',
                'is_read': instance.is_read,
                'created_at': instance.created_at.isoformat(),
                'notification_type': getattr(instance, 'notification_type', 'info')
            }
        }
    )