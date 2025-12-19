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
        # Safely handle notifications if the notifications app is installed
        unread_count = 0
        if hasattr(request.user, 'notifications'):
            try:
                unread_count = request.user.notifications.filter(is_read=False).count()
            except (AttributeError, TypeError):
                pass
                
        context.update({
            'dashboard_sidebar': 'student',
            'unread_notifications': unread_count,
        })
    elif hasattr(request.user, 'teacher_profile'):
        # Safely get pending assignments count, default to 0 if method doesn't exist
        pending_assignments = 0
        teacher = request.user.teacher_profile
        if hasattr(teacher, 'get_pending_assignments'):
            try:
                pending_assignments = teacher.get_pending_assignments().count()
            except (AttributeError, TypeError):
                pass
                
        context.update({
            'dashboard_sidebar': 'teacher',
            'pending_assignments': pending_assignments,
        })
    elif request.user.is_superuser:
        context.update({
            'dashboard_sidebar': 'admin',
            'pending_approvals': 0,  # Add your approval logic here
        })
        
    return context