from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from .models import User, Student, Teacher
from .forms import (
    UserRegistrationForm, 
    UserProfileForm, 
    StudentProfileForm, 
    TeacherProfileForm,
    CustomPasswordChangeForm,
    CustomPasswordResetForm,
    CustomSetPasswordForm
)
from django.db import transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView
class SettingsView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/settings.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['active_tab'] = 'settings'
        return context
class UserListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = get_user_model()
    template_name = 'accounts/user_list.html'
    context_object_name = 'users'
    
    def test_func(self):
        return self.request.user.is_staff  # Only staff can view the user list
# Authentication Views
class LoginView(TemplateView):
    template_name = 'accounts/login.html'
    
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return super().get(request, *args, **kwargs)
    
    def post(self, request, *args, **kwargs):
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.get_full_name() or user.email}!")
            
            # Redirect based on user type
            next_url = request.GET.get('next', 'home')
            if next_url == 'home':
                if hasattr(user, 'student_profile'):
                    next_url = 'courses:list'
                elif hasattr(user, 'teacher_profile'):
                    next_url = 'dashboard:teacher_dashboard'
                
            return redirect(next_url)
        return render(request, self.template_name, {'form': form})

def logout_view(request):
    if request.user.is_authenticated:
        logout(request)
        messages.info(request, "You have been logged out successfully.")
    return redirect('home')


class RegisterView(CreateView):
    model = User
    form_class = UserRegistrationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('home')
    
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        # Use transaction to ensure data consistency
        with transaction.atomic():
            # Save the user first
            self.object = form.save(commit=False)
            self.object.username = self.object.email  # Set username to email
            self.object.save()
            # Get the user type
            user_type = form.cleaned_data['user_type']
            
            # Create the appropriate profile if it doesn't exist
            try:
                if user_type == 'student' and not hasattr(self.object, 'student_profile'):
                    # Generate student ID
                    last_student = Student.objects.order_by('-id').first()
                    last_id = last_student.id if last_student else 0
                    student_id = f"STU{last_id + 1:04d}"
                    Student.objects.create(user=self.object, student_id=student_id)
                    messages.success(self.request, f"Registration successful! Your student ID is {student_id}")
                    
                elif user_type == 'teacher' and not hasattr(self.object, 'teacher_profile'):
                    # Generate teacher ID
                    last_teacher = Teacher.objects.order_by('-id').first()
                    last_id = last_teacher.id if last_teacher else 0
                    employee_id = f"TEA{last_id + 1:04d}"
                    Teacher.objects.create(
                        user=self.object, 
                        employee_id=employee_id, 
                        department='General',
                        hire_date=timezone.now().date()
                    )
                    messages.success(self.request, f"Registration successful! Your employee ID is {employee_id}")
                
                # Log the user in after successful registration
                login(self.request, self.object)
                return super().form_valid(form)
                
            except Exception as e:
                # If anything goes wrong, delete the user to maintain data consistency
                self.object.delete()
                messages.error(self.request, "An error occurred during registration. Please try again.")
                return self.form_invalid(form)

# Profile Views
@method_decorator(login_required, name='dispatch')
class ProfileView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = 'accounts/profile.html'
    
    def get_success_url(self):
        return reverse_lazy('accounts:profile', kwargs={'pk': self.object.pk}) if 'pk' in self.kwargs else reverse_lazy('accounts:my_profile')
    
    def get_object(self, queryset=None):
        if 'pk' in self.kwargs:
            return User.objects.get(pk=self.kwargs['pk'])
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        
        # Check if the current user is viewing their own profile
        is_own_profile = (user == self.request.user)
        context['is_own_profile'] = is_own_profile
        
        # Only show the profile form if it's the user's own profile
        if is_own_profile:
            if hasattr(user, 'student_profile'):
                context['profile_form'] = StudentProfileForm(
                    instance=user.student_profile,
                    prefix='student'
                )
            elif hasattr(user, 'teacher_profile'):
                context['profile_form'] = TeacherProfileForm(
                    instance=user.teacher_profile,
                    prefix='teacher'
                )
        
        return context
    
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        
        # Handle profile form based on user type
        profile_form = None
        if hasattr(request.user, 'student_profile'):
            profile_form = StudentProfileForm(
                request.POST,
                request.FILES,
                instance=request.user.student_profile,
                prefix='student'
            )
        elif hasattr(request.user, 'teacher_profile'):
            profile_form = TeacherProfileForm(
                request.POST,
                request.FILES,
                instance=request.user.teacher_profile,
                prefix='teacher'
            )
        
        if form.is_valid() and (profile_form is None or profile_form.is_valid()):
            return self.form_valid(form, profile_form)
        else:
            return self.form_invalid(form, profile_form)
    
    def form_valid(self, form, profile_form=None):
        response = super().form_valid(form)
        if profile_form:
            profile_form.save()
        messages.success(self.request, "Profile updated successfully!")
        return response
    
    def form_invalid(self, form, profile_form=None):
        context = self.get_context_data(form=form)
        if profile_form:
            context['profile_form'] = profile_form
        return self.render_to_response(context)

# Password Management
class CustomPasswordChangeView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/password_change.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = CustomPasswordChangeForm(user=self.request.user)
        return context
    
    def post(self, request, *args, **kwargs):
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            messages.success(request, "Your password has been updated successfully!")
            return redirect('accounts:my_profile')
        return render(request, self.template_name, {'form': form})

class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/emails/password_reset_email.html'
    subject_template_name = 'accounts/emails/password_reset_subject.txt'
    form_class = CustomPasswordResetForm
    success_url = reverse_lazy('accounts:password_reset_done')

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    form_class = CustomSetPasswordForm
    success_url = reverse_lazy('accounts:password_reset_complete')

# Email Verification
class EmailVerificationView(TemplateView):
    template_name = 'accounts/email_verification.html'
    
    def get(self, request, *args, **kwargs):
        token = kwargs.get('token')
        email = request.GET.get('email')
        
        try:
            user = User.objects.get(email=email)
            if user.email_verification_token == token:
                user.is_email_verified = True
                user.save()
                messages.success(request, "Your email has been verified successfully!")
                return redirect('accounts:email_verification_success')
        except (User.DoesNotExist, ValueError):
            pass
        
        messages.error(request, "Invalid verification link.")
        return redirect('home')

class EmailVerificationSuccessView(TemplateView):
    template_name = 'accounts/email_verification_success.html'

# Role-based Views
class StudentRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return hasattr(self.request.user, 'student_profile') or self.request.user.is_superuser

class TeacherRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return hasattr(self.request.user, 'teacher_profile') or self.request.user.is_superuser

class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser

# Example of a view that requires student role
@method_decorator(login_required, name='dispatch')
class StudentDashboardView(StudentRequiredMixin, TemplateView):
    template_name = 'dashboard/student.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['enrolled_courses'] = self.request.user.student_profile.enrollments.all()
        return context

# Example of a view that requires teacher role
@method_decorator(login_required, name='dispatch')
class TeacherDashboardView(TeacherRequiredMixin, TemplateView):
    template_name = 'dashboard/teacher.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['courses_taught'] = self.request.user.teacher_profile.courses.all()
        return context