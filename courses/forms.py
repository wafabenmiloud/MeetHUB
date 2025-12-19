# courses/forms.py
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
import os
from .models import Course, Module, Lesson

from .models import LessonMaterial

class LessonMaterialForm(forms.ModelForm):
    class Meta:
        model = LessonMaterial
        fields = ['title', 'file', 'file_type', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'description', 'thumbnail', 'start_date', 'end_date', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter course title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter course description'
            }),
            'thumbnail': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'start_date': forms.DateInput(
                format=('%Y-%m-%d'),
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                    'min': timezone.now().strftime('%Y-%m-%d')
                }
            ),
            'end_date': forms.DateInput(
                format=('%Y-%m-%d'),
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                    'min': timezone.now().strftime('%Y-%m-%d')
                }
            ),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise ValidationError({
                'end_date': 'End date must be after start date.'
            })
        
        return cleaned_data
    
    def clean_thumbnail(self):
        thumbnail = self.cleaned_data.get('thumbnail')
        if thumbnail:
            # Vérifier la taille du fichier (max 5MB)
            if thumbnail.size > 5 * 1024 * 1024:
                raise ValidationError('Image file too large (max 5MB)')
            
            # Vérifier le type de fichier
            valid_extensions = ['.jpg', '.jpeg', '.png', '.gif']
            ext = os.path.splitext(thumbnail.name)[1].lower()
            if ext not in valid_extensions:
                raise ValidationError('Unsupported file type. Please upload a valid image file.')
        
        return thumbnail

class ModuleForm(forms.ModelForm):
    class Meta:
        model = Module
        fields = ['title', 'description', 'order']

class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ['title', 'content', 'video_url', 'duration', 'order']