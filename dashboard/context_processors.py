# dashboard/context_processors.py
from django.utils import timezone
from datetime import timedelta

def dashboard_context(request):
    if not request.user.is_authenticated:
        return {}
        
    context = {
        'current_year': timezone.now().year,
    }
    
    if hasattr(request.user, 'student_profile'):
        context.update({
            'dashboard_sidebar': 'student',
            'unread_notifications': request.user.notifications.unread().count(),
        })
    elif hasattr(request.user, 'teacher_profile'):
        context.update({
            'dashboard_sidebar': 'teacher',
            'pending_assignments': request.user.teacher_profile.get_pending_assignments().count(),
        })
    elif request.user.is_superuser:
        context.update({
            'dashboard_sidebar': 'admin',
            'pending_approvals': 0,  # Add your approval logic here
        })
        
    return context