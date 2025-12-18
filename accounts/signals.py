from django.db import models
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db import transaction
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

def get_next_teacher_id():
    from .models import Teacher
    max_id = Teacher.objects.aggregate(models.Max('id'))['id__max'] or 0
    return f"EMP{max_id + 1:04d}"

def get_next_student_id():
    from .models import Student
    max_id = Student.objects.aggregate(models.Max('id'))['id__max'] or 0
    return f"STU{max_id + 1:04d}"

@receiver(pre_save, sender=User)
def store_old_user_type(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = User.objects.get(pk=instance.pk)
            instance._old_user_type = old_instance.user_type
        except User.DoesNotExist:
            instance._old_user_type = None

@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    try:
        with transaction.atomic():
            if created:
                # Handle new user creation
                if instance.user_type == 'student':
                    from .models import Student
                    Student.objects.create(
                        user=instance,
                        student_id=get_next_student_id(),
                        enrollment_date=instance.date_joined.date()
                    )
                elif instance.user_type == 'teacher':
                    from .models import Teacher
                    Teacher.objects.create(
                        user=instance,
                        employee_id=get_next_teacher_id(),
                        department='General',
                        hire_date=instance.date_joined.date()
                    )
            else:
                # Handle user updates
                old_type = getattr(instance, '_old_user_type', None)
                if old_type != instance.user_type:
                    # User type changed - update profile
                    if hasattr(instance, 'student_profile'):
                        instance.student_profile.delete()
                    if hasattr(instance, 'teacher_profile'):
                        instance.teacher_profile.delete()

                    # Create new profile based on updated type
                    if instance.user_type == 'student':
                        from .models import Student
                        Student.objects.create(
                            user=instance,
                            student_id=get_next_student_id(),
                            enrollment_date=instance.date_joined.date()
                        )
                    elif instance.user_type == 'teacher':
                        from .models import Teacher
                        Teacher.objects.create(
                            user=instance,
                            employee_id=get_next_teacher_id(),
                            department='General',
                            hire_date=instance.date_joined.date()
                        )

    except Exception as e:
        logger.error(f"Error in user profile management: {e}", exc_info=True)
        raise