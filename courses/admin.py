from django.contrib import admin
from django.utils.html import format_html
from .models import Course, Module, Lesson, LessonMaterial

class ModuleInline(admin.StackedInline):
    model = Module
    extra = 1
    show_change_link = True
    classes = ('collapse',)

class LessonInline(admin.StackedInline):
    model = Lesson
    extra = 1
    show_change_link = True
    classes = ('collapse',)
    raw_id_fields = ('materials',)

class LessonMaterialInline(admin.TabularInline):
    model = LessonMaterial
    extra = 1
    readonly_fields = ('filesize_display',)
    
    def filesize_display(self, obj):
        return f"{obj.filesize / (1024 * 1024):.2f} MB" if obj.filesize > 0 else "0 MB"
    filesize_display.short_description = 'File Size'

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'teacher', 'start_date', 'end_date', 'duration_weeks', 'is_active', 'created_at')
    list_filter = ('is_active', 'start_date', 'end_date', 'created_at', 'teacher')
    search_fields = ('title', 'description', 'teacher__user__email', 'teacher__user__first_name', 'teacher__user__last_name')
    readonly_fields = ('created_at', 'updated_at', 'duration_weeks', 'total_duration_hours')
    date_hierarchy = 'created_at'
    prepopulated_fields = {'slug': ('title',)}
    raw_id_fields = ('teacher',)
    inlines = [ModuleInline]
    
    fieldsets = (
        (None, {
            'fields': ('title', 'slug', 'description', 'teacher', 'thumbnail')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Metadata', {
            'classes': ('collapse',),
            'fields': ('created_at', 'updated_at', 'duration_weeks', 'total_duration_hours'),
        }),
    )

@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order', 'lesson_count')
    list_filter = ('course',)
    search_fields = ('title', 'description', 'course__title')
    list_editable = ('order',)
    raw_id_fields = ('course',)
    inlines = [LessonInline]
    
    def lesson_count(self, obj):
        return obj.lessons.count()
    lesson_count.short_description = 'Lessons'

@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'module_display', 'duration_minutes', 'materials_count', 'order')
    list_filter = ('module__course',)
    search_fields = ('title', 'content', 'module__title')
    list_editable = ('order',)
    raw_id_fields = ('module', 'materials')
    inlines = [LessonMaterialInline]
    
    def module_display(self, obj):
        return f"{obj.module.course.title} - {obj.module.title}"
    module_display.short_description = 'Module'
    
    def duration_minutes(self, obj):
        return f"{obj.duration} min"
    duration_minutes.short_description = 'Duration'
    
    def materials_count(self, obj):
        return obj.lesson_materials.count()
    materials_count.short_description = 'Materials'

@admin.register(LessonMaterial)
class LessonMaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'lesson_display', 'file_type', 'filesize_display', 'created_at')
    list_filter = ('file_type', 'created_at')
    search_fields = ('title', 'description', 'lesson__title')
    readonly_fields = ('filesize_display', 'created_at')
    date_hierarchy = 'created_at'
    
    def lesson_display(self, obj):
        return f"{obj.lesson.module.course.title} - {obj.lesson.title}"
    lesson_display.short_description = 'Lesson'
    
    def filesize_display(self, obj):
        if not obj.file:
            return "No file"
        try:
            filesize = obj.file.size
            if filesize == 0:
                return "0 MB"
            size_in_mb = filesize / (1024 * 1024)
            return f"{size_in_mb:.2f} MB"
        except (ValueError, OSError):
            return "N/A"
    filesize_display.short_description = 'File Size'
