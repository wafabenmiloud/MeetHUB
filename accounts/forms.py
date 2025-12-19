from django import forms
from django.contrib.auth.forms import (
    UserCreationForm, 
    UserChangeForm, 
    PasswordChangeForm, 
    PasswordResetForm as BasePasswordResetForm,
    SetPasswordForm as BaseSetPasswordForm
)
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .models import Student, Teacher
from django.utils.safestring import mark_safe  # Add this import

User = get_user_model()

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(
        max_length=255,
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email', 
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        })
    )
    password1 = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': 'form-control',
            'placeholder': 'Create a password'
        }),
        help_text="Your password must contain at least 8 characters, including letters and numbers.",
    )
    password2 = forms.CharField(
        label=_("Password confirmation"),
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': 'form-control',
            'placeholder': 'Confirm your password'
        }),
        strip=False,
    )
    user_type = forms.ChoiceField(
        choices=User.USER_TYPE_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        initial='student',
        label="I am a"
    )

    terms_accepted = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=mark_safe(
            'I agree to the <a href="/terms/" target="_blank">Terms of Service</a> and '
            '<a href="/privacy/" target="_blank">Privacy Policy</a>'
        ),
        error_messages={
            'required': 'You must accept the terms and conditions to register.'
        }
    )

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'user_type')
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'First Name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Last Name'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove the default help text for password fields
        self.fields['password1'].help_text = None
        self.fields['password2'].help_text = None
        # Make email field required
        self.fields['email'].required = True
        # Remove username field as we're using email
        if 'username' in self.fields:
            del self.fields['username']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with that email already exists.")
        return email.lower()

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            self.add_error('password2', "The two password fields didn't match.")

        return cleaned_data

    def save(self, commit=True):
        # Set username to email before saving
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']  # Use email as username
        if commit:
            user.save()
        return user
class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'profile_picture')
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your first name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your last name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'readonly': True
            }),
            'profile_picture': forms.FileInput(attrs={
                'class': 'd-none',
                'accept': 'image/*',
                'id': 'id_profile_picture'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].disabled = True
        self.fields['profile_picture'].required = False

def clean_profile_picture(self):
    picture = self.cleaned_data.get('profile_picture')
    if picture:  # Check if a new file was uploaded
        # For new uploads, we get a file object
        if hasattr(picture, 'file'):  # It's a new file upload
            # File size validation (2MB max)
            if picture.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Image file too large (max 2MB)")
            
            # File type validation
            valid_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
            if hasattr(picture, 'content_type') and picture.content_type not in valid_types:
                raise forms.ValidationError(
                    "Unsupported image format. Please upload a JPEG, PNG, GIF, or WebP image."
                )
    return picture
    

class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ('student_id',)
        widgets = {
            'student_id': forms.TextInput(attrs={'class': 'form-control'}),
        }

class TeacherProfileForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = ('employee_id', 'department', 'hire_date')
        widgets = {
            'employee_id': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'hire_date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'},
                format='%Y-%m-%d'
            ),
        }

class CustomPasswordChangeForm(PasswordChangeForm):
    old_password = forms.CharField(
        label=_("Current password"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'class': 'form-control'}),
    )
    new_password1 = forms.CharField(
        label=_("New password"),
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
        strip=False,
        help_text="Your password must contain at least 8 characters, including letters and numbers.",
    )
    new_password2 = forms.CharField(
        label=_("New password confirmation"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
    )

class CustomPasswordResetForm(BasePasswordResetForm):
    email = forms.EmailField(
        label=_("Email"),
        max_length=254,
        widget=forms.EmailInput(attrs={'autocomplete': 'email', 'class': 'form-control'})
    )

class CustomSetPasswordForm(BaseSetPasswordForm):
    new_password1 = forms.CharField(
        label=_("New password"),
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
        strip=False,
        help_text="Your password must contain at least 8 characters, including letters and numbers.",
    )
    new_password2 = forms.CharField(
        label=_("New password confirmation"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
    )