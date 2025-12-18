from rest_framework import permissions

class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Object-level permission to only allow owners of an object to edit it.
    Assumes the model instance has an `owner` attribute.
    """
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True

        # Instance must have an attribute named `owner`.
        return obj.owner == request.user

class IsStudent(permissions.BasePermission):
    """
    Allows access only to students.
    """
    def has_permission(self, request, view):
        return hasattr(request.user, 'student_profile')

class IsTeacher(permissions.BasePermission):
    """
    Allows access only to teachers.
    """
    def has_permission(self, request, view):
        return hasattr(request.user, 'teacher_profile')

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Allows read-only access to any user, but write access only to admin users.
    """
    def has_permission(self, request, view):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to admin users.
        return request.user and request.user.is_staff

class IsOwner(permissions.BasePermission):
    """
    Object-level permission to only allow owners of an object to access it.
    """
    def has_object_permission(self, request, view, obj):
        # Allow access if the user is the owner of the object
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'owner'):
            return obj.owner == request.user
        elif hasattr(obj, 'student') and hasattr(request.user, 'student_profile'):
            return obj.student == request.user.student_profile
        elif hasattr(obj, 'teacher') and hasattr(request.user, 'teacher_profile'):
            return obj.teacher == request.user.teacher_profile
        return False

class CourseEnrollmentPermission(permissions.BasePermission):
    """
    Custom permission for course enrollments.
    - Students can enroll themselves in courses
    - Teachers can manage enrollments for their own courses
    - Admins can do anything
    """
    def has_permission(self, request, view):
        # Allow anyone to view enrollments (filtering happens in the view)
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Only allow POST for students to enroll themselves
        if request.method == 'POST' and hasattr(request.user, 'student_profile'):
            return True
            
        # Allow teachers and admins to create/update enrollments
        return request.user.is_staff or hasattr(request.user, 'teacher_profile')
    
    def has_object_permission(self, request, view, obj):
        # Allow read access to the student or course teacher
        if request.method in permissions.SAFE_METHODS:
            return (hasattr(request.user, 'student_profile') and 
                    obj.student == request.user.student_profile) or \
                   (hasattr(request.user, 'teacher_profile') and 
                    obj.course.teacher == request.user.teacher_profile)
        
        # Allow updates from the course teacher or admin
        return (hasattr(request.user, 'teacher_profile') and 
                obj.course.teacher == request.user.teacher_profile) or \
               request.user.is_staff

class CoursePermission(permissions.BasePermission):
    """
    Custom permission for courses.
    - Anyone can view courses
    - Only teachers can create courses
    - Only the course owner or admin can update/delete
    """
    def has_permission(self, request, view):
        # Allow read-only access to anyone
        if request.method in permissions.SAFE_METHODS:
            return True
            
        # Only allow creation by teachers or admins
        return request.user.is_authenticated and (
            hasattr(request.user, 'teacher_profile') or 
            request.user.is_staff
        )
    
    def has_object_permission(self, request, view, obj):
        # Allow read access to anyone
        if request.method in permissions.SAFE_METHODS:
            return True
            
        # Allow updates/deletes by the course teacher or admin
        return (hasattr(request.user, 'teacher_profile') and 
                obj.teacher == request.user.teacher_profile) or \
               request.user.is_staff