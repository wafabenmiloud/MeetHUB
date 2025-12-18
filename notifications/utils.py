from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json
# notifications/utils.py
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

def send_websocket_notification(notification):
    channel_layer = get_channel_layer()
    group_name = f"notifications_{notification.user.id}"
    
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': 'notification.message',
            'message': {
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'type': notification.notification_type,
                'url': notification.get_absolute_url(),
                'is_read': notification.is_read,
                'timestamp': notification.timestamp.isoformat(),
            }
        }
    )
def send_notification(user_id, title, message, notification_type='info', url=''):
    """
    Send real-time notification to a specific user
    """
    channel_layer = get_channel_layer()
    group_name = f'notifications_{user_id}'
    
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': 'notification_message',
            'message': json.dumps({
                'title': title,
                'message': message,
                'type': notification_type,
                'url': url
            })
        }
    )