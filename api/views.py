from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
import os
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from accounts.models import Student, Teacher
from courses.models import Course, Module, Lesson, LessonMaterial
from enrollments.models import Enrollment, Grade
from notifications.models import Notification, Announcement
from .serializers import (
    UserSerializer, UserCreateSerializer, StudentSerializer, TeacherSerializer,
    CourseListSerializer, CourseDetailSerializer, ModuleSerializer, LessonSerializer, LessonMaterialSerializer,
    EnrollmentSerializer, EnrollmentCreateSerializer, GradeSerializer,
    NotificationSerializer, AnnouncementSerializer, UserProfileSerializer
)
from rest_framework.permissions import IsAuthenticated
from notifications.models import Notification
from .serializers import NotificationSerializer
User = get_user_model()

# Authentication Views
class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)

# ViewSets
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]

class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]

class TeacherViewSet(viewsets.ModelViewSet):
    queryset = Teacher.objects.all()
    serializer_class = TeacherSerializer
    permission_classes = [IsAuthenticated]

class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CourseDetailSerializer
        return CourseListSerializer
    
    def get_queryset(self):
        if self.request.user.is_teacher:
            return Course.objects.filter(teacher=self.request.user.teacher)
        return Course.objects.filter(is_active=True)
    
    @action(detail=True, methods=['post'])
    def upload_thumbnail(self, request, pk=None):
        course = self.get_object()
        if 'thumbnail' not in request.FILES:
            return Response(
                {'error': 'No thumbnail provided'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        course.thumbnail = request.FILES['thumbnail']
        course.save()
        
        serializer = self.get_serializer(course)
        return Response(serializer.data, status=status.HTTP_200_OK)

class ModuleViewSet(viewsets.ModelViewSet):
    serializer_class = ModuleSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Module.objects.filter(course_id=self.kwargs['course_pk'])
    
    def perform_create(self, serializer):
        course = get_object_or_404(Course, pk=self.kwargs['course_pk'])
        serializer.save(course=course)

class LessonViewSet(viewsets.ModelViewSet):
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Lesson.objects.filter(module__course__teacher=self.request.user.teacher)
    
    def perform_create(self, serializer):
        module = get_object_or_404(Module, id=self.request.data.get('module'), course__teacher=self.request.user.teacher)
        serializer.save(module=module)
    
    @action(detail=True, methods=['post'])
    def upload_material(self, request, pk=None):
        lesson = self.get_object()
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No file provided'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
        file_obj = request.FILES['file']
        file_type = self._get_file_type(file_obj.name)
        
        material = LessonMaterial.objects.create(
            lesson=lesson,
            title=request.data.get('title', file_obj.name),
            file=file_obj,
            file_type=file_type,
            description=request.data.get('description', '')
        )
        
        serializer = LessonMaterialSerializer(material)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def _get_file_type(self, filename):
        ext = os.path.splitext(filename)[1].lower()
        if ext in ['.pdf']:
            return 'pdf'
        elif ext in ['.doc', '.docx']:
            return 'doc'
        elif ext in ['.ppt', '.pptx']:
            return 'ppt'
        elif ext in ['.jpg', '.jpeg', '.png', '.gif']:
            return 'image'
        return 'other'

class EnrollmentViewSet(viewsets.ModelViewSet):
    queryset = Enrollment.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return EnrollmentCreateSerializer
        return EnrollmentSerializer
    
    def get_queryset(self):
        if self.request.user.user_type == 'student':
            return Enrollment.objects.filter(student__user=self.request.user)
        return Enrollment.objects.all()
    
    def perform_create(self, serializer):
        if self.request.user.user_type != 'student':
            raise PermissionDenied("Only students can enroll in courses")
        serializer.save(student=self.request.user.student_profile)

class GradeViewSet(viewsets.ModelViewSet):
    queryset = Grade.objects.all()
    serializer_class = GradeSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.user_type == 'teacher':
            return Grade.objects.filter(enrollment__course__teacher__user=self.request.user)
        return Grade.objects.filter(enrollment__student__user=self.request.user)



class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        Return notifications for the current user, ordered by creation date (newest first).
        """
        return self.request.user.notifications.all().order_by('-created_at')
    
    def list(self, request, *args, **kwargs):
        """
        List all notifications for the current user with pagination.
        """
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """
        Get the count of unread notifications for the current user.
        """
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'count': count})
    
    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """
        Mark a specific notification as read.
        """
        notification = self.get_object()
        if not notification.is_read:
            notification.mark_as_read()
        return Response(
            {'status': 'notification marked as read'},
            status=status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """
        Mark all notifications as read for the current user.
        """
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response(
            {'status': f'{updated} notifications marked as read'},
            status=status.HTTP_200_OK
        )
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """
        Get recent unread notifications (for dropdown display).
        """
        recent_notifications = self.get_queryset().filter(is_read=False)[:10]
        serializer = self.get_serializer(recent_notifications, many=True)
        return Response(serializer.data)
    
    def perform_create(self, serializer):
        """
        Set the recipient of the notification to the current user.
        """
        serializer.save(recipient=self.request.user)
class AnnouncementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Announcement.objects.all().order_by('-created_at')
    serializer_class = AnnouncementSerializer
    permission_classes = [IsAuthenticated]