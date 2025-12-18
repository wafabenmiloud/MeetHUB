from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import User, Student, Teacher

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'profile_picture')
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Enter your first name'),
                'autocomplete': 'given-name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': _('Enter your last name'),
                'autocomplete': 'family-name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'readonly': True,
                'autocomplete': 'email'
            }),
            'profile_picture': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'id': 'profile-picture-upload',
                'onchange': 'previewImage(this)'
            }),
        }
        help_texts = {
            'profile_picture': _('Upload a square image (JPG, PNG, GIF, or WebP) up to 2MB'),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].disabled = True
        self.fields['profile_picture'].required = False
    
    def clean_profile_picture(self):
        picture = self.cleaned_data.get('profile_picture')
        if picture:
            # Validate file size (2MB max)
            max_size = 2 * 1024 * 1024  # 2MB
            if picture.size > max_size:
                raise ValidationError(
                    _('Image file too large. Maximum size is %(max_size)sMB.') % {
                        'max_size': max_size/1024/1024
                    }
                )
            
            # Validate file type
            valid_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
            if picture.content_type not in valid_types:
                raise ValidationError(
                    _('Unsupported image format. Please upload a JPEG, PNG, GIF, or WebP image.')
                )
            
            # Additional validation for image dimensions (optional)
            try:
                from PIL import Image
                from io import BytesIO
                
                # Open the image to check dimensions
                img = Image.open(BytesIO(picture.read()))
                width, height = img.size
                
                # Reset file pointer
                picture.seek(0)
                
                # Check if image is square (optional)
                if abs(width - height) > max(width, height) * 0.1:  # 10% tolerance
                    raise ValidationError(
                        _('Please upload a square image (width and height should be approximately equal).')
                    )
                
                # Check minimum dimensions (optional)
                min_dimension = 100
                if width < min_dimension or height < min_dimension:
                    raise ValidationError(
                        _('Image dimensions should be at least %(size)sx%(size)spx.') % {
                            'size': min_dimension
                        }
                    )
                
            except ImportError:
                # If PIL/Pillow is not available, skip dimension validation
                pass
                
        return picture
