from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages

class RoleBasedAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        
    def __call__(self, request):
        response = self.get_response(request)
        return response
        
    def process_view(self, request, view_func, view_args, view_kwargs):
        # Skip middleware for static files and admin
        if request.path.startswith('/static/') or request.path.startswith('/admin/'):
            return None
            
        # Define role-based access rules
        access_rules = {
            # Student-only views
            'student_dashboard': {
                'allowed_roles': ['student', 'admin'],
                'redirect': 'home',
                'message': 'You must be a student to access this page.'
            },
            # Teacher-only views
            'teacher_dashboard': {
                'allowed_roles': ['teacher', 'admin'],
                'redirect': 'home',
                'message': 'You must be a teacher to access this page.'
            },
            # Admin-only views
            'admin_dashboard': {
                'allowed_roles': ['admin'],
                'redirect': 'home',
                'message': 'You must be an administrator to access this page.'
            },
        }
        
        # Get the current view name
        view_name = request.resolver_match.view_name if hasattr(request, 'resolver_match') else None
        
        # Check if the current view has access rules
        if view_name in access_rules:
            rules = access_rules[view_name]
            user_role = None
            
            # Determine user role
            if not request.user.is_authenticated:
                messages.error(request, 'Please log in to access this page.')
                return redirect('accounts:login')
                
            if hasattr(request.user, 'student_profile'):
                user_role = 'student'
            elif hasattr(request.user, 'teacher_profile'):
                user_role = 'teacher'
            elif request.user.is_superuser:
                user_role = 'admin'
                
            # Check if user has required role
            if user_role not in rules['allowed_roles']:
                messages.error(request, rules['message'])
                return redirect(rules['redirect'])
                
        return None