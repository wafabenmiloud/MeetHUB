from django.db import models
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver
from .utils import send_notification
from django.utils import timezone  

User = get_user_model()
class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='announcements')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_published = models.BooleanField(default=False)
    publish_date = models.DateTimeField(default=timezone.now)
    target_groups = models.ManyToManyField('auth.Group', blank=True)
    class Meta:
        ordering = ['-publish_date']
    def __str__(self):
        return self.title

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

class UserStatus(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='status')
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(auto_now=True)

class TypingStatus(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='typing_status')
    is_typing = models.BooleanField(default=False)
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='typing_recipient')
    updated_at = models.DateTimeField(auto_now=True)

class Notification(models.Model):
    NOTIFICATION_TYPES = (
     ('enrollment', 'Enrollment'),
    ('announcement', 'Announcement'),
    ('grade', 'Grade'),
    ('message', 'Message'),
    # New types
    ('lesson_available', 'Lesson Available'),
    ('course_completed', 'Course Completed'),
    ('assignment_submitted', 'Assignment Submitted'),
    ('course_review', 'Course Review'),
    ('content_reported', 'Content Reported'),
    ('system_alert', 'System Alert'),
    ('account_activity', 'Account Activity')
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, default='info')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    url = models.URLField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

@receiver(post_save, sender=Notification)
def send_websocket_notification(sender, instance, created, **kwargs):
    if created:
        send_notification(
            user_id=instance.user.id,
            title=instance.title,
            message=instance.message,
            notification_type=instance.notification_type,
            url=instance.url or ''
        )
def get_absolute_url(self):
    if self.url:
        return self.url
    if self.content_object:
        return self.content_object.get_absolute_url()
    return '#'
def mark_as_read(self):
    if not self.is_read:
        self.is_read = True
        self.save(update_fields=['is_read'])