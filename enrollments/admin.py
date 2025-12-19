from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Enrollment, Grade

class GradeInline(admin.StackedInline):
    model = Grade
    extra = 0
    can_delete = False
    readonly_fields = ('graded_at', 'graded_by')
    fields = ('score', 'letter_grade', 'feedback', 'graded_at', 'graded_by')
    
    def has_add_permission(self, request, obj=None):
        return False

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student_info', 'course_info', 'status_badge', 'enrolled_at', 'days_since_enrollment', 'progress_display')
    list_filter = ('status', 'is_active', 'course', 'enrolled_at')
    search_fields = (
        'student__email', 
        'student__first_name', 
        'student__last_name',
        'course__title',
        'course__teacher__user__email',
        'course__teacher__user__first_name',
        'course__teacher__user__last_name'
    )
    list_select_related = ('student', 'course', 'course__teacher__user')
    readonly_fields = ('enrolled_at', 'completed_at', 'days_since_enrollment')
    date_hierarchy = 'enrolled_at'
    raw_id_fields = ('student', 'course')
    inlines = [GradeInline]
    actions = ['approve_enrollments', 'reject_enrollments', 'mark_as_completed']
    
    fieldsets = (
        ('Enrollment Information', {
            'fields': ('student', 'course', 'status', 'is_active')
        }),
        ('Dates', {
            'fields': ('enrolled_at', 'completed_at', 'days_since_enrollment'),
            'classes': ('collapse',)
        }),
    )
    
    def student_info(self, obj):
        return f"{obj.student.get_full_name()} ({obj.student.email})"
    student_info.short_description = 'Student'
    student_info.admin_order_field = 'student__email'
    
    def course_info(self, obj):
        return f"{obj.course.title} (by {obj.course.teacher.user.get_full_name()})"
    course_info.short_description = 'Course'
    course_info.admin_order_field = 'course__title'
    
    def status_badge(self, obj):
        status_colors = {
            'pending': 'orange',
            'active': 'green',
            'rejected': 'red',
            'completed': 'blue',
            'dropped': 'gray',
        }
        color = status_colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: white; background-color: {}; padding: 3px 8px; border-radius: 4px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    status_badge.admin_order_field = 'status'
    
    def days_since_enrollment(self, obj):
        delta = timezone.now().date() - obj.enrolled_at.date()
        return f"{delta.days} days"
    days_since_enrollment.short_description = 'Days Enrolled'
    
    def progress_display(self, obj):
    # If you have a way to track progress, use that instead of 0
    # For example: return f"{obj.calculate_progress()}%"
        return "0%"  # Default value for now
    progress_display.short_description = 'Progress'
    
    # Custom actions
    def approve_enrollments(self, request, queryset):
        updated = queryset.filter(status='pending').update(status='active')
        self.message_user(request, f"{updated} enrollment(s) approved successfully.")
    approve_enrollments.short_description = "Approve selected enrollments"
    
    def reject_enrollments(self, request, queryset):
        updated = queryset.filter(status='pending').update(status='rejected')
        self.message_user(request, f"{updated} enrollment(s) rejected.")
    reject_enrollments.short_description = "Reject selected enrollments"
    
    def mark_as_completed(self, request, queryset):
        updated = queryset.update(status='completed', completed_at=timezone.now())
        self.message_user(request, f"{updated} enrollment(s) marked as completed.")
    mark_as_completed.short_description = "Mark selected as completed"

@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('enrollment_info', 'score_display', 'letter_grade', 'graded_by_info', 'graded_at')
    list_filter = ('letter_grade', 'graded_at')
    search_fields = (
        'enrollment__student__email',
        'enrollment__student__first_name',
        'enrollment__student__last_name',
        'enrollment__course__title',
        'graded_by__email',
        'graded_by__first_name',
        'graded_by__last_name',
    )
    readonly_fields = ('graded_at',)
    date_hierarchy = 'graded_at'
    raw_id_fields = ('enrollment', 'graded_by')
    
    fieldsets = (
        (None, {
            'fields': ('enrollment', 'score', 'letter_grade', 'feedback')
        }),
        ('Grading Information', {
            'fields': ('graded_by', 'graded_at'),
            'classes': ('collapse',)
        }),
    )
    
    def enrollment_info(self, obj):
        return f"{obj.enrollment.student.get_full_name()} - {obj.enrollment.course.title}"
    enrollment_info.short_description = 'Enrollment'
    
    def score_display(self, obj):
        if obj.score is not None:
            return f"{obj.score}%"
        return "-"
    score_display.short_description = 'Score'
    score_display.admin_order_field = 'score'
    
    def graded_by_info(self, obj):
        if obj.graded_by:
            return obj.graded_by.get_full_name() or obj.graded_by.email
        return "-"
    graded_by_info.short_description = 'Graded By'
