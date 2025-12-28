from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Course, Timetable, Session, Attendance, Enrollment

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'is_student', 'is_professor', 'is_active', 'date_joined']
        read_only_fields = ['date_joined']
    
    def get_full_name(self, obj):
        """Return the user's full name"""
        return obj.get_full_name()


class UpdateUserSerializer(serializers.ModelSerializer):
    """Serializer for admins to update user information"""
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'is_student', 'is_professor', 'is_active']
        read_only_fields = ['id']
    
    def validate_email(self, value):
        """Ensure email is unique (excluding current user)"""
        user = self.instance
        if user and User.objects.filter(email=value).exclude(id=user.id).exists():
            raise serializers.ValidationError("This email is already in use by another user.")
        return value
    
    def update(self, instance, validated_data):
        """Update user information"""
        instance.email = validated_data.get('email', instance.email)
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.is_student = validated_data.get('is_student', instance.is_student)
        instance.is_professor = validated_data.get('is_professor', instance.is_professor)
        instance.is_active = validated_data.get('is_active', instance.is_active)
        instance.save()
        return instance


class CourseSerializer(serializers.ModelSerializer):
    professor_name = serializers.CharField(source='professor.get_full_name', read_only=True)
    
    class Meta:
        model = Course
        fields = ['id', 'name', 'code', 'professor', 'professor_name', 
                  'semester_start_date', 'semester_end_date', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class TimetableSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source='course.name', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    professor_id = serializers.IntegerField(source='course.professor.id', read_only=True)
    professor_name = serializers.CharField(source='course.professor.get_full_name', read_only=True)
    day_of_week_display = serializers.CharField(source='get_day_of_week_display', read_only=True)
    active_session = serializers.SerializerMethodField()
    scheduled_sessions_count = serializers.SerializerMethodField()
    semester_start_date = serializers.DateField(source='course.semester_start_date', read_only=True)
    semester_end_date = serializers.DateField(source='course.semester_end_date', read_only=True)
    
    class Meta:
        model = Timetable
        fields = '__all__'
    
    def get_scheduled_sessions_count(self, obj):
        """Return count of scheduled sessions for this timetable"""
        return obj.sessions.count()
    
    def get_active_session(self, obj):
        """
        Return active session info if there's a currently active session for this timetable.
        Also auto-expires sessions that have passed their expiration time.
        """
        from django.utils import timezone
        
        # Get active sessions for this timetable (most recent first)
        active_sessions = obj.sessions.filter(is_active=True).order_by('-started_at')
        
        if not active_sessions.exists():
            return None
        
        # Check the most recent active session
        session = active_sessions.first()
        
        # Check if it should be expired based on expires_at timestamp
        now = timezone.now()
        
        # If current time has passed the expiration time, expire the session
        if now > session.expires_at:
            session.is_active = False
            session.save(update_fields=['is_active'])
            return None
        
        # Return active session info
        return {
            'id': session.id,
            'started_at': session.started_at,
            'expires_at': session.expires_at,
            'qr_code': session.qr_code,
            'attendance_count': session.attendances.count()
        }


class StartSessionSerializer(serializers.Serializer):
    """Serializer for starting a new session"""
    timetable_id = serializers.IntegerField(required=True)
    
    def validate_timetable_id(self, value):
        """Validate that timetable exists"""
        try:
            Timetable.objects.get(id=value)
        except Timetable.DoesNotExist:
            raise serializers.ValidationError("Timetable with this ID does not exist.")
        return value


class SessionSerializer(serializers.ModelSerializer):
    """Serializer for Session objects (QR and attendance data)"""
    timetable_info = serializers.SerializerMethodField()
    course_info = serializers.SerializerMethodField()
    attendance_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Session
        fields = '__all__'
        read_only_fields = ['started_at', 'qr_code', 'qr_secret', 'nonce', 'scheduled_date']
    
    def get_timetable_info(self, obj):
        """Return timetable details"""
        return {
            'id': obj.timetable.id,
            'day_of_week': obj.timetable.day_of_week,
            'day_of_week_display': obj.timetable.get_day_of_week_display(),
            'start_time': obj.timetable.start_time,
            'end_time': obj.timetable.end_time,
            'room': obj.timetable.room,
        }
    
    def get_course_info(self, obj):
        """Return course details"""
        return {
            'id': obj.timetable.course.id,
            'name': obj.timetable.course.name,
            'code': obj.timetable.course.code,
        }
    
    def get_attendance_count(self, obj):
        """Return count of attendance records for this session"""
        return obj.attendances.count()


class ScanAttendanceSerializer(serializers.Serializer):
    """Serializer for scanning QR code and recording attendance"""
    qr_code = serializers.CharField(required=True, max_length=500)
    
    def validate_qr_code(self, value):
        """Validate QR code format"""
        if not value or value.strip() == '':
            raise serializers.ValidationError("QR code cannot be empty.")
        return value


class AttendanceSerializer(serializers.ModelSerializer):
    """Serializer for Attendance records"""
    student_email = serializers.CharField(source='student.email', read_only=True)
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_code = serializers.CharField(source='session.timetable.course.code', read_only=True)
    course_name = serializers.CharField(source='session.timetable.course.name', read_only=True)
    session_date = serializers.DateTimeField(source='session.started_at', read_only=True)
    
    class Meta:
        model = Attendance
        fields = '__all__'
        read_only_fields = ['scanned_at', 'ip_address']


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for student enrollments"""
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    professor_name = serializers.CharField(source='course.professor.get_full_name', read_only=True)
    timetables = serializers.SerializerMethodField()
    
    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'course', 'enrolled_at', 
                  'student_name', 'student_email', 
                  'course_code', 'course_name', 'professor_name', 'timetables']
        read_only_fields = ['enrolled_at']
    
    def get_timetables(self, obj):
        """Return all timetables (schedule) for the enrolled course"""
        timetables = obj.course.timetables.all().order_by('day_of_week', 'start_time')
        return [{
            'id': tt.id,
            'day_of_week': tt.day_of_week,
            'day_of_week_display': tt.get_day_of_week_display(),
            'start_time': str(tt.start_time),
            'end_time': str(tt.end_time),
            'room': tt.room
        } for tt in timetables]


class EnrollStudentSerializer(serializers.Serializer):
    """Serializer for enrolling a student in a course"""
    course_id = serializers.IntegerField(required=True)
    
    def validate_course_id(self, value):
        """Validate that course exists"""
        try:
            Course.objects.get(id=value)
        except Course.DoesNotExist:
            raise serializers.ValidationError("Course with this ID does not exist.")
        return value


class StudentCourseSerializer(serializers.ModelSerializer):
    """Serializer for student's enrolled courses with additional info"""
    professor_name = serializers.CharField(source='professor.get_full_name', read_only=True)
    professor_email = serializers.CharField(source='professor.email', read_only=True)
    next_class = serializers.SerializerMethodField()
    attendance_stats = serializers.SerializerMethodField()
    
    class Meta:
        model = Course
        fields = ['id', 'name', 'code', 'professor_name', 'professor_email', 
                  'next_class', 'attendance_stats', 'created_at']
    
    def get_next_class(self, obj):
        """Get the next scheduled class for this course"""
        from django.utils import timezone
        from datetime import datetime, timedelta
        
        today = timezone.now()
        day_map = {'MON': 0, 'TUE': 1, 'WED': 2, 'THU': 3, 'FRI': 4, 'SAT': 5, 'SUN': 6}
        
        timetables = obj.timetables.all()
        if not timetables:
            return None
        
        next_class = None
        min_days = 8  # More than a week
        
        for tt in timetables:
            tt_day = day_map.get(tt.day_of_week, 0)
            current_day = today.weekday()
            
            # Calculate days until this class
            days_until = (tt_day - current_day) % 7
            if days_until == 0:
                # Same day - check if class is still upcoming
                class_time = datetime.combine(today.date(), tt.start_time)
                class_time = timezone.make_aware(class_time) if timezone.is_naive(class_time) else class_time
                if class_time < today:
                    days_until = 7  # Next week
            
            if days_until < min_days:
                min_days = days_until
                next_class = {
                    'day': tt.get_day_of_week_display(),
                    'start_time': str(tt.start_time),
                    'end_time': str(tt.end_time),
                    'room': tt.room,
                    'days_until': days_until
                }
        
        return next_class
    
    def get_attendance_stats(self, obj):
        """Get attendance statistics for the current user in this course"""
        request = self.context.get('request')
        if not request or not request.user:
            return None
        
        # Count total sessions for this course
        total_sessions = Session.objects.filter(
            timetable__course=obj,
            is_active=False  # Only count completed sessions
        ).count()
        
        # Count attended sessions
        attended = Attendance.objects.filter(
            student=request.user,
            session__timetable__course=obj
        ).count()
        
        return {
            'total_sessions': total_sessions,
            'attended': attended,
            'percentage': round((attended / total_sessions * 100), 1) if total_sessions > 0 else 0
        }

