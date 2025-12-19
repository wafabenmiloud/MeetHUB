from django.db import models
from accounts.models import Teacher, Student
from django.utils.text import slugify
import os

def course_directory_path(instance, filename):
    # File will be uploaded to MEDIA_ROOT/courses/course_<id>/<filename>
    return f'courses/course_{instance.id}/{filename}'

def lesson_material_path(instance, filename):
    """
    Returns the file path for lesson materials
    Format: courses/{course_slug}/module_{module_id}/lesson_{lesson_id}/{filename}
    """
    return f"courses/{instance.lesson.module.course.slug}/module_{instance.lesson.module.id}/lesson_{instance.lesson.id}/{filename}"
    
class Course(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=200)
    description = models.TextField()
    teacher = models.ForeignKey(
        'accounts.Teacher',
        on_delete=models.CASCADE,
        related_name='courses_taught'
    )
    thumbnail = models.ImageField(upload_to='course_thumbnails/', null=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.title
    @property
    def duration_weeks(self):
        if self.start_date and self.end_date:
            duration = self.end_date - self.start_date
            return max(1, duration.days // 7)  # Au moins 1 semaine
        return 0
    
    @property
    def total_duration_hours(self):
        return self.duration_weeks * 3

class Module(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField()
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"

class Lesson(models.Model):
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    content = models.TextField()
    video_url = models.URLField(blank=True)
    duration = models.PositiveIntegerField(help_text="Duration in minutes")
    order = models.PositiveIntegerField()
    materials = models.ManyToManyField('self', blank=True, symmetrical=False, related_name='related_lessons')
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.module} - {self.title}"

class LessonMaterial(models.Model):
    MATERIAL_TYPES = [
        ('pdf', 'PDF'),
        ('doc', 'Word Document'),
        ('ppt', 'PowerPoint'),
        ('image', 'Image'),
        ('other', 'Other'),
    ]
    
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='lesson_materials')
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=lesson_material_path)
    file_type = models.CharField(max_length=10, choices=MATERIAL_TYPES)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} ({self.get_file_type_display()})"
    
    def filename(self):
        return os.path.basename(self.file.name)
    
    def filesize(self):
        try:
            return self.file.size
        except (ValueError, FileNotFoundError):
            return 0

# Le modèle Enrollment a été déplacé vers l'application enrollments