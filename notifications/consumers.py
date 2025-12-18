import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Notification, UserStatus

User = get_user_model()

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if self.scope["user"].is_anonymous:
            await self.close()
            return

        self.user = self.scope["user"]
        self.user_group = f'user_{self.user.id}'

        # Add to user group
        await self.channel_layer.group_add(self.user_group, self.channel_name)
        await self.accept()

        # Update user status to online
        await self.update_user_status(True)

    async def disconnect(self, close_code):
        if hasattr(self, 'user_group'):
            # Update user status to offline
            await self.update_user_status(False)
            # Remove from user group
            await self.channel_layer.group_discard(
                self.user_group,
                self.channel_name
            )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            action = data.get('action')
            
            if action == 'mark_as_read':
                await self.mark_notifications_as_read(data.get('notification_ids', []))
            elif action == 'mark_all_read':
                await self.mark_all_notifications_read()
                
        except json.JSONDecodeError:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON'
            }))

    async def notification_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'notification': event['notification']
        }))

    async def notification_update(self, event):
        # Send update about notification count
        await self.send(text_data=json.dumps({
            'type': 'update_count',
            'unread_count': event['unread_count']
        }))

    @database_sync_to_async
    def update_user_status(self, is_online):
        UserStatus.objects.update_or_create(
            user=self.user,
            defaults={'is_online': is_online}
        )

    @database_sync_to_async
    def mark_notifications_as_read(self, notification_ids):
        if notification_ids:
            Notification.objects.filter(
                id__in=notification_ids,
                user=self.user,
                is_read=False
            ).update(is_read=True)
            
    @database_sync_to_async
    def mark_all_notifications_read(self):
        Notification.objects.filter(
            user=self.user,
            is_read=False
        ).update(is_read=True)
