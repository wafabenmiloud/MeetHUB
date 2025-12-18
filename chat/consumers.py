import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from notifications.models import Message, UserStatus, TypingStatus
from datetime import datetime

User = get_user_model()

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        if self.user.is_anonymous:
            await self.close()
            return

        self.user_channel = f"user_{self.user.id}"
        await self.channel_layer.group_add(self.user_channel, self.channel_name)
        await self.accept()
        
        # Update user status to online
        await self.update_user_status(True)

    async def disconnect(self, close_code):
        if hasattr(self, 'user_channel'):
            # Update user status to offline
            await self.update_user_status(False)
            await self.channel_layer.group_discard(self.user_channel, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        message_type = data.get('type')
        
        if message_type == 'message':
            await self.handle_message(data)
        elif message_type == 'typing':
            await self.handle_typing(data)
        elif message_type == 'read_receipt':
            await self.handle_read_receipt(data)

    async def handle_message(self, data):
        recipient_id = data.get('recipient_id')
        content = data.get('content')
        
        if not recipient_id or not content:
            return

        # Save message to database
        message = await self.save_message(recipient_id, content)
        
        # Send message to recipient
        await self.channel_layer.group_send(
            f"user_{recipient_id}",
            {
                'type': 'chat_message',
                'message': {
                    'id': message.id,
                    'sender_id': self.user.id,
                    'content': message.content,
                    'timestamp': message.timestamp.isoformat(),
                    'is_read': False
                }
            }
        )
        
        # Send delivery receipt to sender
        await self.channel_layer.group_send(
            self.user_channel,
            {
                'type': 'message_delivered',
                'message_id': message.id,
                'timestamp': message.timestamp.isoformat()
            }
        )

    async def handle_typing(self, data):
        recipient_id = data.get('recipient_id')
        is_typing = data.get('is_typing', False)
        
        if not recipient_id:
            return
            
        # Update typing status
        await self.update_typing_status(recipient_id, is_typing)
        
        # Notify recipient
        await self.channel_layer.group_send(
            f"user_{recipient_id}",
            {
                'type': 'typing_status',
                'sender_id': self.user.id,
                'is_typing': is_typing
            }
        )

    async def handle_read_receipt(self, data):
        message_id = data.get('message_id')
        if not message_id:
            return
            
        # Update message read status
        message = await self.mark_message_as_read(message_id)
        if message and message.sender_id != self.user.id:
            # Notify sender that their message was read
            await self.channel_layer.group_send(
                f"user_{message.sender_id}",
                {
                    'type': 'message_read',
                    'message_id': message.id,
                    'read_at': message.read_at.isoformat() if message.read_at else None,
                    'reader_id': self.user.id
                }
            )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            **event['message']
        }))

    async def typing_status(self, event):
        await self.send(text_data=json.dumps({
            'type': 'typing',
            'sender_id': event['sender_id'],
            'is_typing': event['is_typing']
        }))

    async def message_delivered(self, event):
        await self.send(text_data=json.dumps({
            'type': 'delivery_receipt',
            'message_id': event['message_id'],
            'timestamp': event['timestamp']
        }))

    async def message_read(self, event):
        await self.send(text_data=json.dumps({
            'type': 'read_receipt',
            'message_id': event['message_id'],
            'read_at': event['read_at'],
            'reader_id': event['reader_id']
        }))

    @database_sync_to_async
    def save_message(self, recipient_id, content):
        recipient = User.objects.get(id=recipient_id)
        return Message.objects.create(
            sender=self.user,
            recipient=recipient,
            content=content
        )

    @database_sync_to_async
    def mark_message_as_read(self, message_id):
        try:
            message = Message.objects.get(id=message_id, recipient=self.user)
            if not message.is_read:
                message.is_read = True
                message.read_at = datetime.now()
                message.save()
            return message
        except Message.DoesNotExist:
            return None

    @database_sync_to_async
    def update_user_status(self, is_online):
        UserStatus.objects.update_or_create(
            user=self.user,
            defaults={'is_online': is_online}
        )

    @database_sync_to_async
    def update_typing_status(self, recipient_id, is_typing):
        recipient = User.objects.get(id=recipient_id)
        TypingStatus.objects.update_or_create(
            user=self.user,
            recipient=recipient,
            defaults={'is_typing': is_typing}
        )
