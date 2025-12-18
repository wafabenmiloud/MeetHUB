from django import template

register = template.Library()

@register.filter
def status_badge(status):
    status_map = {
        'pending': 'warning',
        'active': 'primary',
        'completed': 'success',
        'dropped': 'danger'
    }
    return status_map.get(status, 'secondary')