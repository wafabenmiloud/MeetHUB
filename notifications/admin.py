from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Notification, Announcement, Message, UserStatus, TypingStatus

User = get_user_model()

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user_info', 'notification_type_badge', 'is_read_status', 'created_ago', 'preview_message')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at', 'is_read', 'preview_message')
    list_select_related = ('user',)
    date_hierarchy = 'created_at'
    actions = ['mark_as_read', 'mark_as_unread']
    
    fieldsets = (
        (None, {
            'fields': ('user', 'title', 'message', 'notification_type', 'url')
        }),
        ('Status', {
            'fields': ('is_read', 'created_at', 'preview_message'),
            'classes': ('collapse',)
        }),
    )
    
    def user_info(self, obj):
        return f"{obj.user.get_full_name() or obj.user.email}"
    user_info.short_description = 'User'
    user_info.admin_order_field = 'user__email'
    
    def notification_type_badge(self, obj):
        type_colors = {
            'info': 'blue',
            'success': 'green',
            'warning': 'orange',
            'error': 'red',
        }
        color = type_colors.get(obj.notification_type, 'gray')
        return format_html(
            '<span style="color: white; background-color: {}; padding: 3px 8px; border-radius: 4px;">{}</span>',
            color,
            obj.get_notification_type_display()
        )
    notification_type_badge.short_description = 'Type'
    notification_type_badge.admin_order_field = 'notification_type'
    
    def is_read_status(self, obj):
        return '✅' if obj.is_read else '❌'
    is_read_status.short_description = 'Read'
    is_read_status.admin_order_field = 'is_read'
    
    def created_ago(self, obj):
        delta = timezone.now() - obj.created_at
        if delta.days > 0:
            return f"{delta.days} days ago"
        elif delta.seconds > 3600:
            return f"{delta.seconds // 3600} hours ago"
        elif delta.seconds > 60:
            return f"{delta.seconds // 60} minutes ago"
        return "Just now"
    created_ago.short_description = 'Created'
    created_ago.admin_order_field = 'created_at'
    
    def preview_message(self, obj):
        return obj.message[:100] + ('...' if len(obj.message) > 100 else '')
    preview_message.short_description = 'Message Preview'
    
    # Custom actions
    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)
        self.message_user(request, f"{updated} notification(s) marked as read.")
    mark_as_read.short_description = "Mark selected notifications as read"
    
    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False)
        self.message_user(request, f"{updated} notification(s) marked as unread.")
    mark_as_unread.short_description = "Mark selected notifications as unread"

class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('timestamp', 'is_read', 'preview_content')
    fields = ('sender', 'recipient', 'preview_content', 'timestamp', 'is_read')
    
    def preview_content(self, obj):
        return obj.content[:100] + ('...' if len(obj.content) > 100 else '')
    preview_content.short_description = 'Content Preview'

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'created_by_info', 'publish_status', 'publish_date', 'target_groups_display')
    list_filter = ('is_published', 'publish_date', 'created_at')
    search_fields = ('title', 'content', 'created_by__email', 'created_by__first_name', 'created_by__last_name')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'publish_date'
    filter_horizontal = ('target_groups',)
    
    fieldsets = (
        (None, {
            'fields': ('title', 'content', 'is_published')
        }),
        ('Publishing', {
            'fields': ('publish_date', 'target_groups')
        }),
        ('Metadata', {
            'classes': ('collapse',),
            'fields': ('created_by', 'created_at', 'updated_at'),
        }),
    )
    
    def created_by_info(self, obj):
        return f"{obj.created_by.get_full_name() or obj.created_by.email}"
    created_by_info.short_description = 'Created By'
    
    def publish_status(self, obj):
        now = timezone.now()
        if not obj.is_published:
            return format_html('<span style="color: orange;">Draft</span>')
        elif obj.publish_date > now:
            return format_html('<span style="color: blue;">Scheduled</span>')
        else:
            return format_html('<span style="color: green;">Published</span>')
    publish_status.short_description = 'Status'
    
    def target_groups_display(self, obj):
        return ", ".join([g.name for g in obj.target_groups.all()])
    target_groups_display.short_description = 'Target Groups'
    
    def save_model(self, request, obj, form, change):
        if not obj.pk:  # If this is a new announcement
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('preview_content', 'sender_info', 'recipient_info', 'timestamp_ago', 'is_read_status')
    list_filter = ('is_read', 'timestamp')
    search_fields = (
        'content',
        'sender__email', 'sender__first_name', 'sender__last_name',
        'recipient__email', 'recipient__first_name', 'recipient__last_name'
    )
    readonly_fields = ('timestamp', 'is_read', 'preview_content')
    date_hierarchy = 'timestamp'
    
    def preview_content(self, obj):
        return obj.content[:100] + ('...' if len(obj.content) > 100 else '')
    preview_content.short_description = 'Message'
    
    def sender_info(self, obj):
        return f"{obj.sender.get_full_name() or obj.sender.email}"
    sender_info.short_description = 'From'
    sender_info.admin_order_field = 'sender__email'
    
    def recipient_info(self, obj):
        return f"{obj.recipient.get_full_name() or obj.recipient.email}"
    recipient_info.short_description = 'To'
    recipient_info.admin_order_field = 'recipient__email'
    
    def timestamp_ago(self, obj):
        delta = timezone.now() - obj.timestamp
        if delta.days > 0:
            return f"{delta.days}d ago"
        elif delta.seconds > 3600:
            return f"{delta.seconds // 3600}h ago"
        elif delta.seconds > 60:
            return f"{delta.seconds // 60}m ago"
        return "Just now"
    timestamp_ago.short_description = 'Sent'
    timestamp_ago.admin_order_field = 'timestamp'
    
    def is_read_status(self, obj):
        return '✅' if obj.is_read else '❌'
    is_read_status.short_description = 'Read'
    is_read_status.admin_order_field = 'is_read'

@admin.register(UserStatus)
class UserStatusAdmin(admin.ModelAdmin):
    list_display = ('user_info', 'online_status', 'last_seen_ago')
    list_filter = ('is_online', 'last_seen')
    search_fields = ('user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('last_seen', 'online_status')
    
    def user_info(self, obj):
        return f"{obj.user.get_full_name() or obj.user.email}"
    user_info.short_description = 'User'
    user_info.admin_order_field = 'user__email'
    
    def online_status(self, obj):
        if obj.is_online:
            return format_html('<span style="color: green;">Online</span>')
        return format_html('<span style="color: gray;">Offline</span>')
    online_status.short_description = 'Status'
    
    def last_seen_ago(self, obj):
        if not obj.last_seen:
            return "Never"
        delta = timezone.now() - obj.last_seen
        if delta.days > 0:
            return f"{delta.days} days ago"
        elif delta.seconds > 3600:
            return f"{delta.seconds // 3600} hours ago"
        elif delta.seconds > 60:
            return f"{delta.seconds // 60} minutes ago"
        return "Just now"
    last_seen_ago.short_description = 'Last Seen'
    last_seen_ago.admin_order_field = 'last_seen'

@admin.register(TypingStatus)
class TypingStatusAdmin(admin.ModelAdmin):
    list_display = ('user_info', 'typing_to_recipient', 'typing_status', 'updated_ago')
    list_filter = ('is_typing', 'updated_at')
    search_fields = (
        'user__email', 'user__first_name', 'user__last_name',
        'recipient__email', 'recipient__first_name', 'recipient__last_name'
    )
    readonly_fields = ('updated_at', 'typing_status')
    
    def user_info(self, obj):
        return f"{obj.user.get_full_name() or obj.user.email}"
    user_info.short_description = 'User'
    
    def typing_to_recipient(self, obj):
        return f"{obj.recipient.get_full_name() or obj.recipient.email}"
    typing_to_recipient.short_description = 'Typing To'
    
    def typing_status(self, obj):
        if obj.is_typing:
            return format_html('<span style="color: green;">Typing...</span>')
        return format_html('<span style="color: gray;">Not typing</span>')
    typing_status.short_description = 'Status'
    
    def updated_ago(self, obj):
        delta = timezone.now() - obj.updated_at
        if delta.days > 0:
            return f"{delta.days}d ago"
        elif delta.seconds > 3600:
            return f"{delta.seconds // 3600}h ago"
        elif delta.seconds > 60:
            return f"{delta.seconds // 60}m ago"
        return "Just now"
    updated_ago.short_description = 'Last Activity'
