def user_profile(request):
    """
    Add user profile to the template context.
    """
    if hasattr(request, 'user') and request.user.is_authenticated:
        return {
            'user_profile': request.user,
            'is_teacher': hasattr(request.user, 'teacher_profile'),
            'is_student': hasattr(request.user, 'student_profile'),
        }
    return {}

def site_info(request):
    """
    Add site information to the template context.
    """
    from django.contrib.sites.shortcuts import get_current_site
    current_site = get_current_site(request)
    return {
        'site_name': current_site.name,
        'site_domain': current_site.domain,
    }