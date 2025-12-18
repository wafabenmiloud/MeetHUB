from rest_framework import serializers
from django.contrib.auth import get_user_model
from accounts.models import User, Student, Teacher
from courses.models import Course, Module, Lesson, LessonMaterial
from enrollments.models import Enrollment, Grade
from notifications.models import Notification, Announcement
import os

User = get_user_model()

# User Serializers
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'user_type']
        read_only_fields = ['user_type']

class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    user_type = serializers.ChoiceField(choices=User.USER_TYPE_CHOICES)
    
    class Meta:
        model = User
        fields = ['email', 'password', 'first_name', 'last_name', 'user_type']
        extra_kwargs = {'password': {'write_only': True}}
    
    def create(self, validated_data):
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            user_type=validated_data['user_type']
        )
        return user

class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'user_type', 'date_joined']
        read_only_fields = ['email', 'user_type', 'date_joined']

# Account Serializers
class StudentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Student
        fields = '__all__'

class TeacherSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Teacher
        fields = '__all__'

# Course Serializers
class CourseListSerializer(serializers.ModelSerializer):
    teacher = serializers.StringRelatedField()
    thumbnail = serializers.ImageField(use_url=True, required=False, allow_null=True)
    
    class Meta:
        model = Course
        fields = ['id', 'title', 'slug', 'description', 'teacher', 'thumbnail', 'start_date', 'end_date', 'is_active', 'created_at']
        read_only_fields = ['slug', 'created_at']

class CourseDetailSerializer(CourseListSerializer):
    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + ['objectives', 'requirements', 'target_audience']

class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

class LessonMaterialSerializer(serializers.ModelSerializer):
    file = serializers.FileField(use_url=True)
    file_type = serializers.ChoiceField(choices=LessonMaterial.MATERIAL_TYPES)
    filename = serializers.SerializerMethodField()
    filesize = serializers.SerializerMethodField()
    
    class Meta:
        model = LessonMaterial
        fields = ['id', 'title', 'file', 'file_type', 'description', 'created_at', 'filename', 'filesize']
        read_only_fields = ['created_at', 'filename', 'filesize']
    
    def get_filename(self, obj):
        return os.path.basename(obj.file.name) if obj.file else None
    
    def get_filesize(self, obj):
        try:
            return obj.file.size if obj.file else 0
        except (ValueError, FileNotFoundError):
            return 0

class LessonSerializer(serializers.ModelSerializer):
    lesson_materials = LessonMaterialSerializer(many=True, read_only=True)
    
    class Meta:
        model = Lesson
        fields = ['id', 'module', 'title', 'content', 'video_url', 'duration', 'order', 'lesson_materials', 'materials']
        read_only_fields = ['created_at', 'updated_at']

# Enrollment Serializers
class EnrollmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = ['course']
        read_only_fields = ['student', 'status', 'enrolled_at']

class EnrollmentSerializer(serializers.ModelSerializer):
    student = serializers.StringRelatedField()
    course = CourseListSerializer(read_only=True)
    
    class Meta:
        model = Enrollment
        fields = '__all__'
        read_only_fields = ['enrolled_at', 'completed_at']

class GradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = '__all__'
        read_only_fields = ['graded_at']

# Notification Serializers
class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['is_read', 'created_at']

class AnnouncementSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField()
    
    class Meta:
        model = Announcement
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']
