from rest_framework import serializers
from .models import Notification

class NotificationSerializer(serializers.ModelSerializer):
    time_ago = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = [
            'id', 'title', 'message', 'notification_type', 
            'is_read', 'created_at', 'url', 'time_ago'
        ]
        read_only_fields = ['created_at', 'is_read']
    
    def get_time_ago(self, obj):
        from django.utils import timezone
        from django.utils.timesince import timesince
        
        now = timezone.now()
        if obj.created_at > now - timezone.timedelta(days=1):
            return timesince(obj.created_at, now) + ' ago'
        return obj.created_at.strftime('%b %d, %Y')

class NotificationCountSerializer(serializers.Serializer):
    unread_count = serializers.IntegerField()

class MarkAsReadSerializer(serializers.Serializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False
    )
    all = serializers.BooleanField(default=False)
