from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import Course, Timetable, Session, Attendance, Enrollment, Room

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for reading user data (password is never exposed)"""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'is_student', 'is_professor', 'is_active', 'date_joined']
        read_only_fields = ['date_joined']
    
    def get_full_name(self, obj):
        """Return the user's full name"""
        return obj.get_full_name()


class CreateUserSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new users with password support.
    Used by UserViewSet for POST /api/users/
    """
    password = serializers.CharField(
        write_only=True, 
        required=True, 
        style={'input_type': 'password'},
        help_text='Password for the new user (will be hashed)'
    )
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'password', 'is_student', 'is_professor', 'is_active']
        read_only_fields = ['id']
        extra_kwargs = {
            'is_active': {'default': True}
        }
    
    def validate_email(self, value):
        """Ensure email is unique"""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value
    
    def validate_password(self, value):
        """Validate password strength using Django's validators"""
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        return value
    
    def create(self, validated_data):
        """
        Create user with properly hashed password.
        Uses the custom UserManager's create_user method which calls set_password().
        """
        password = validated_data.pop('password')
        
        # Use create_user which properly hashes the password
        user = User.objects.create_user(
            email=validated_data['email'],
            password=password,
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            is_student=validated_data.get('is_student', False),
            is_professor=validated_data.get('is_professor', False),
            is_active=validated_data.get('is_active', True),
        )
        return user


class UpdateUserSerializer(serializers.ModelSerializer):
    """
    Serializer for admins to update user information.
    Password is optional - only updated if provided and not empty.
    """
    password = serializers.CharField(
        write_only=True, 
        required=False, 
        allow_blank=True,
        style={'input_type': 'password'},
        help_text='Leave blank to keep current password'
    )
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'password', 'is_student', 'is_professor', 'is_active']
        read_only_fields = ['id']
    
    def validate_email(self, value):
        """Ensure email is unique (excluding current user)"""
        user = self.instance
        if user and User.objects.filter(email__iexact=value).exclude(id=user.id).exists():
            raise serializers.ValidationError("This email is already in use by another user.")
        return value
    
    def validate_password(self, value):
        """Validate password strength if password is provided"""
        if value:  # Only validate if password is not empty
            try:
                validate_password(value)
            except DjangoValidationError as e:
                raise serializers.ValidationError(list(e.messages))
        return value
    
    def update(self, instance, validated_data):
        """
        Update user information.
        Password is only updated if provided and not empty (uses set_password for proper hashing).
        """
        # Handle password separately - must use set_password() for proper hashing
        password = validated_data.pop('password', None)
        if password:  # Only update password if provided and not empty
            instance.set_password(password)
        
        # Update other fields
        instance.email = validated_data.get('email', instance.email)
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.is_student = validated_data.get('is_student', instance.is_student)
        instance.is_professor = validated_data.get('is_professor', instance.is_professor)
        instance.is_active = validated_data.get('is_active', instance.is_active)
        instance.save()
        return instance


class AdminResetPasswordSerializer(serializers.Serializer):
    """
    Serializer for admin password reset endpoint.
    Allows admins to reset any user's password without knowing the old password.
    """
    new_password = serializers.CharField(
        write_only=True, 
        required=True, 
        style={'input_type': 'password'},
        help_text='New password for the user'
    )
    
    def validate_new_password(self, value):
        """Validate password strength"""
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(list(e.messages))
        return value


class RoomSerializer(serializers.ModelSerializer):
    """Serializer for Room model with embedded beacon configuration"""
    has_beacon = serializers.SerializerMethodField()
    
    class Meta:
        model = Room
        fields = ['id', 'room_number', 'beacon_uuid', 'beacon_major', 'beacon_minor',
                  'is_active', 'has_beacon', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_has_beacon(self, obj):
        """Return whether room has complete beacon configuration"""
        return obj.has_beacon()
    
    def validate_beacon_uuid(self, value):
        """Validate UUID format if provided, accepts with or without dashes"""
        if not value:
            return value
        
        # Remove any existing dashes and whitespace
        cleaned = value.replace('-', '').replace(' ', '').upper()
        
        # Check if it's a valid 32-character hex string
        if len(cleaned) != 32:
            raise serializers.ValidationError(
                "UUID must be 32 characters (without dashes) or 36 characters (with dashes). "
                f"Got {len(cleaned)} characters after removing dashes."
            )
        
        # Validate it's a valid hex string
        try:
            int(cleaned, 16)
        except ValueError:
            raise serializers.ValidationError("UUID must contain only hexadecimal characters (0-9, A-F).")
        
        # Format with dashes: XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX (8-4-4-4-12)
        formatted_uuid = f"{cleaned[0:8]}-{cleaned[8:12]}-{cleaned[12:16]}-{cleaned[16:20]}-{cleaned[20:32]}"
        
        return formatted_uuid
    
    def validate_beacon_major(self, value):
        """Validate major value range if provided"""
        if value is not None and (value < 0 or value > 65535):
            raise serializers.ValidationError("Major must be between 0 and 65535.")
        return value
    
    def validate_beacon_minor(self, value):
        """Validate minor value range if provided"""
        if value is not None and (value < 0 or value > 65535):
            raise serializers.ValidationError("Minor must be between 0 and 65535.")
        return value
    
    def validate(self, data):
        """Ensure beacon configuration is complete or empty"""
        beacon_uuid = data.get('beacon_uuid')
        beacon_major = data.get('beacon_major')
        beacon_minor = data.get('beacon_minor')
        
        # If any beacon field is provided, all must be provided
        beacon_fields = [beacon_uuid, beacon_major, beacon_minor]
        has_any = any(f is not None for f in beacon_fields)
        has_all = all(f is not None for f in beacon_fields)
        
        if has_any and not has_all:
            raise serializers.ValidationError(
                "If beacon configuration is provided, all fields (uuid, major, minor) must be filled."
            )
        
        # Check uniqueness of beacon configuration (if provided)
        if has_all:
            queryset = Room.objects.filter(
                beacon_uuid=beacon_uuid,
                beacon_major=beacon_major,
                beacon_minor=beacon_minor
            )
            if self.instance:
                queryset = queryset.exclude(id=self.instance.id)
            
            if queryset.exists():
                raise serializers.ValidationError(
                    f"A room with this beacon configuration already exists: {queryset.first().room_number}"
                )
        
        return data


class CourseSerializer(serializers.ModelSerializer):
    professor_name = serializers.CharField(source='professor.get_full_name', read_only=True)
    
    class Meta:
        model = Course
        fields = ['id', 'name', 'code', 'professor', 'professor_name', 
                  'semester_start_date', 'semester_end_date', 'created_at', 'updated_at',
                  'beacon_uuid', 'beacon_major', 'beacon_minor', 'beacon_required',
                  'beacon_verification_enabled']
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
    room_info = RoomSerializer(source='room', read_only=True)
    room_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Timetable
        fields = ['id', 'course', 'course_name', 'course_code', 'professor_id', 'professor_name',
                  'day_of_week', 'day_of_week_display', 'start_time', 'end_time',
                  'room', 'room_info', 'room_display', 'active_session', 'scheduled_sessions_count',
                  'semester_start_date', 'semester_end_date', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
    
    def get_room_display(self, obj):
        """Return formatted room display string"""
        # #region agent log
        import json;open(r'c:\Users\L U K A\PycharmProjects\pythonProject\.cursor\debug.log','a').write(json.dumps({'location':'serializers.py:273','message':'get_room_display called','data':{'timetable_id':obj.id,'has_room':bool(obj.room),'room_id':obj.room.id if obj.room else None},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'post-fix','hypothesisId':'H1'})+'\n')
        # #endregion
        if obj.room:
            # #region agent log
            import json;open(r'c:\Users\L U K A\PycharmProjects\pythonProject\.cursor\debug.log','a').write(json.dumps({'location':'serializers.py:278','message':'returning room_number','data':{'room_id':obj.room.id,'room_number':obj.room.room_number},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'post-fix','hypothesisId':'H1'})+'\n')
            # #endregion
            return obj.room.room_number
        return None
    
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
        room_display = None
        # Safe access to room - handle case where room is deleted but timetable.room_id still references it
        try:
            if obj.timetable.room:
                room_display = obj.timetable.room.room_number
        except Exception:
            # Room reference is orphaned - gracefully handle by returning None
            room_display = None
        
        return {
            'id': obj.timetable.id,
            'day_of_week': obj.timetable.day_of_week,
            'day_of_week_display': obj.timetable.get_day_of_week_display(),
            'start_time': obj.timetable.start_time,
            'end_time': obj.timetable.end_time,
            'room': room_display,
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
        read_only_fields = ['scanned_at', 'ip_address', 'beacon_monitoring_started_at']


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for student enrollments"""
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    professor_name = serializers.CharField(source='course.professor.get_full_name', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'course', 'enrolled_at', 
                  'student_name', 'student_email', 
                  'course_code', 'course_name', 'professor_name']
        read_only_fields = ['enrolled_at']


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
                room_display = tt.room.room_number if tt.room else None
                
                next_class = {
                    'day': tt.get_day_of_week_display(),
                    'start_time': str(tt.start_time),
                    'end_time': str(tt.end_time),
                    'room': room_display,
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

