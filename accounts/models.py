from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('admin', 'Admin'),
    )
    
    email = models.EmailField(_('email address'), unique=True)
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    @property
    def is_student(self):
        return hasattr(self, 'student_profile')
    
    @property
    def is_teacher(self):
        return hasattr(self, 'teacher_profile')
    
    @property
    def user_type_icon(self):
        if self.is_teacher:
            return 'chalkboard-teacher'
        elif self.is_student:
            return 'user-graduate'
        return 'user'
    
    @property
    def get_user_type_display(self):
        if self.is_teacher:
            return 'Teacher'
        elif self.is_student:
            return 'Student'
        return 'User'
    
    def send_verification_email(self, request=None):
        from django.contrib.sites.shortcuts import get_current_site
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        from django.template.loader import render_to_string
        from django.core.mail import send_mail
        from django.conf import settings
        
        current_site = get_current_site(request)
        site_name = current_site.name
        domain = current_site.domain
        uid = urlsafe_base64_encode(force_bytes(self.pk))
        token = self.email_verification_token
        
        context = {
            'user': self,
            'domain': domain,
            'site_name': site_name,
            'uid': uid,
            'token': token,
            'protocol': 'https' if request and request.is_secure() else 'http',
        }
        
        subject = f'Verify your email address for {site_name}'
        message = render_to_string('accounts/emails/email_verification.txt', context)
        html_message = render_to_string('accounts/emails/email_verification.html', context)
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[self.email],
            html_message=html_message,
            fail_silently=False,
        )
    
    def generate_email_verification_token(self):
        import secrets
        import string
        import hashlib
        import time
        
        # Generate a random token
        alphabet = string.ascii_letters + string.digits
        token = ''.join(secrets.choice(alphabet) for _ in range(32))
        
        # Add timestamp to the token
        timestamp = str(int(time.time()))
        token_with_timestamp = f"{token}:{timestamp}"
        
        # Hash the token for storage
        self.email_verification_token = hashlib.sha256(token_with_timestamp.encode()).hexdigest()
        self.save(update_fields=['email_verification_token'])
        
        return token_with_timestamp
    
    def verify_email_token(self, token):
        import hashlib
        import time
        
        try:
            # Split token and timestamp
            token_part, timestamp = token.split(':')
            token_with_timestamp = f"{token_part}:{timestamp}"
            
            # Check if token is expired (24 hours)
            if int(time.time()) - int(timestamp) > 24 * 60 * 60:
                return False
                
            # Verify the token
            if hashlib.sha256(token_with_timestamp.encode()).hexdigest() == self.email_verification_token:
                self.is_email_verified = True
                self.save(update_fields=['is_email_verified'])
                return True
            return False
        except (ValueError, AttributeError):
            return False
    # Make email the default username field
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    def __str__(self):
        return self.email

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField(max_length=20, unique=True)
    enrollment_date = models.DateField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.student_id})"

class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    employee_id = models.CharField(max_length=20, unique=True)
    hire_date = models.DateField()
    department = models.CharField(max_length=100)
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.employee_id})"