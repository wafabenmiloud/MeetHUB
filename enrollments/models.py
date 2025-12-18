# enrollments/models.py
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from courses.models import Course
from accounts.models import User

class Enrollment(models.Model):
    ENROLLMENT_STATUS = [
        ('pending', 'Pending Approval'),
        ('active', 'Enrolled'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
        ('dropped', 'Dropped'),
    ]
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='course_enrollments',
        limit_choices_to={'user_type': 'student'}
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=ENROLLMENT_STATUS,
        default='pending'
    )
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ('student', 'course')
        ordering = ['-enrolled_at']
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'
    
    def __str__(self):
        return f"{self.student.email} - {self.course.title} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        # If status is changed to completed, set completed_at
        if self.status == 'completed' and not self.completed_at:
            self.completed_at = timezone.now()
        super().save(*args, **kwargs)
    
    @property
    def progress_percentage(self):
        total_lessons = self.course.lessons.count()
        if total_lessons == 0:
            return 0
        return int((self.completed_lessons.count() / total_lessons) * 100)

class Grade(models.Model):
    """
    Model to store student grades for courses
    """
    GRADE_CHOICES = [
        ('A+', 'A+ (90-100)'),
        ('A', 'A (80-89)'),
        ('B+', 'B+ (75-79)'),
        ('B', 'B (70-74)'),
        ('C+', 'C+ (65-69)'),
        ('C', 'C (60-64)'),
        ('D', 'D (50-59)'),
        ('F', 'F (0-49)'),
        ('I', 'Incomplete'),
        ('W', 'Withdrawn'),
    ]
    
    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='grade'
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        null=True,
        blank=True
    )
    letter_grade = models.CharField(
        max_length=2,
        choices=GRADE_CHOICES,
        null=True,
        blank=True
    )
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='grades_given',
        limit_choices_to={'user_type': 'teacher'}
    )
    graded_at = models.DateTimeField(auto_now=True)
    is_final = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-graded_at']
        verbose_name = 'Grade'
        verbose_name_plural = 'Grades'
    
    def __str__(self):
        return f"{self.enrollment} - {self.letter_grade or 'Ungraded'}"
    
    def save(self, *args, **kwargs):
        # Auto-calculate letter grade based on score if not set
        if self.score is not None and not self.letter_grade:
            self.letter_grade = self.calculate_letter_grade()
        super().save(*args, **kwargs)
    
    def calculate_letter_grade(self):
        """Calculate letter grade based on score"""
        if self.score is None:
            return None
            
        if self.score >= 90:
            return 'A+'
        elif self.score >= 80:
            return 'A'
        elif self.score >= 75:
            return 'B+'
        elif self.score >= 70:
            return 'B'
        elif self.score >= 65:
            return 'C+'
        elif self.score >= 60:
            return 'C'
        elif self.score >= 50:
            return 'D'
        else:
            return 'F'