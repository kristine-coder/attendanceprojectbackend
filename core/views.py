from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
import secrets
import hmac
import hashlib
import uuid
from .models import Course, Timetable, Session, Attendance, Enrollment, Room
from .serializers import (
    UserSerializer, CreateUserSerializer, UpdateUserSerializer, AdminResetPasswordSerializer,
    CourseSerializer, TimetableSerializer, 
    SessionSerializer, StartSessionSerializer, ScanAttendanceSerializer,
    AttendanceSerializer, EnrollmentSerializer, EnrollStudentSerializer,
    StudentCourseSerializer, RoomSerializer
)
from .utils import (
    generate_unique_email, 
    generate_recurring_sessions, 
    regenerate_sessions_for_timetable,
    cleanup_orphaned_sessions_for_timetable
)

User = get_user_model()


def compute_sig(session_id, nonce, expires_at, qr_secret):
    """
    Compute HMAC signature for QR code using session_id + nonce + expires_at.
    
    Args:
        session_id: Session ID (integer)
        nonce: Random nonce string
        expires_at: Expiration datetime
        qr_secret: Secret key for HMAC signing
    
    Returns:
        HMAC signature (hex string)
    """
    # Convert expires_at to timestamp string
    expires_timestamp = str(int(expires_at.timestamp()))
    
    # Create data string: session_id:nonce:expires_at
    data = f"{session_id}:{nonce}:{expires_timestamp}"
    
    # Compute HMAC-SHA256 signature
    signature = hmac.new(
        qr_secret.encode('utf-8'),
        data.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return signature

class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing users (admin only).
    
    List: GET /api/users/
    Create: POST /api/users/ (with password - properly hashed)
    Retrieve: GET /api/users/{id}/
    Update: PUT/PATCH /api/users/{id}/ (password optional - omit to keep current)
    Delete: DELETE /api/users/{id}/
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def get_serializer_class(self):
        """Use different serializers for different actions"""
        if self.action == 'create':
            return CreateUserSerializer
        if self.action in ['update', 'partial_update']:
            return UpdateUserSerializer
        return UserSerializer
    
    def get_queryset(self):
        """
        Allow filtering by role and search.
        Query params:
        - role: 'student' or 'professor'
        - search: search by email, first_name, or last_name
        - is_active: filter by active status
        """
        queryset = User.objects.all().order_by('-date_joined')
        
        # Filter by role
        role = self.request.query_params.get('role', None)
        if role == 'student':
            queryset = queryset.filter(is_student=True)
        elif role == 'professor':
            queryset = queryset.filter(is_professor=True)
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            is_active_bool = is_active.lower() in ('true', '1', 'yes')
            queryset = queryset.filter(is_active=is_active_bool)
        
        # Search
        search = self.request.query_params.get('search', None)
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(email__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )
        
        return queryset
    
    def destroy(self, request, *args, **kwargs):
        """Prevent deletion of superusers"""
        instance = self.get_object()
        if instance.is_superuser and not request.user.is_superuser:
            return Response(
                {'error': 'You cannot delete a superuser.'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class RoomViewSet(viewsets.ModelViewSet):
    """CRUD operations for room management with embedded beacon configuration"""
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def get_queryset(self):
        queryset = Room.objects.all()
        
        # Filter by active status
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            is_active_bool = is_active.lower() in ('true', '1', 'yes')
            queryset = queryset.filter(is_active=is_active_bool)
        
        # Filter by has_beacon (rooms with complete beacon configuration)
        has_beacon = self.request.query_params.get('has_beacon', None)
        if has_beacon is not None:
            if has_beacon.lower() in ('true', '1', 'yes'):
                queryset = queryset.filter(
                    beacon_uuid__isnull=False,
                    beacon_major__isnull=False,
                    beacon_minor__isnull=False
                ).exclude(beacon_uuid='')
            else:
                # Rooms without complete beacon configuration
                from django.db.models import Q
                queryset = queryset.filter(
                    Q(beacon_uuid__isnull=True) | Q(beacon_uuid='') |
                    Q(beacon_major__isnull=True) | Q(beacon_minor__isnull=True)
                )
        
        return queryset


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.AllowAny]


class TimetableViewSet(viewsets.ModelViewSet):
    """
    ViewSet for CRUD operations on Timetable records (admin side).
    """
    queryset = Timetable.objects.all().select_related('course')
    serializer_class = TimetableSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        """Override create to add logging"""
        try:
            response = super().create(request, *args, **kwargs)
            return response
        except Exception as e:
            raise
    
    def get_queryset(self):
        """
        Filter timetables based on user role:
        - Professors: only see their own courses
        - Students: see courses they're enrolled in
        - Admins: see all
        """
        user = self.request.user
        queryset = Timetable.objects.all().select_related('course')
        
        if user.is_staff:
            # Admins see everything
            pass
        elif user.is_professor:
            # Professors only see their own courses
            queryset = queryset.filter(course__professor=user)
        elif user.is_student:
            # Students see courses they're enrolled in
            enrolled_courses = Enrollment.objects.filter(student=user).values_list('course_id', flat=True)
            queryset = queryset.filter(course_id__in=enrolled_courses)
        else:
            # Unknown role, return empty
            return Timetable.objects.none()
        
        # Apply filter from query params if provided
        course_id = self.request.query_params.get('course_id', None)
        if course_id is not None:
            queryset = queryset.filter(course_id=course_id)
        
        return queryset
    
    def perform_create(self, serializer):
        """
        Create timetable and automatically generate recurring sessions
        until the end of the semester.
        """
        try:
            timetable = serializer.save()
        except Exception as e:
            raise
        
        # Generate recurring sessions for this timetable
        try:
            created_sessions = generate_recurring_sessions(timetable)
        except Exception as e:
            raise
        
        # Log the number of sessions created
        if created_sessions:
            print(f"Generated {len(created_sessions)} recurring sessions for {timetable}")
    
    def perform_update(self, serializer):
        """
        Update timetable and regenerate sessions if necessary.
        Also cleans up orphaned sessions if the day_of_week was changed.
        """
        timetable = serializer.save()
        
        # Clean up sessions that are on the wrong day (in case day_of_week changed)
        deleted_count = cleanup_orphaned_sessions_for_timetable(timetable)
        
        if deleted_count > 0:
            print(f"Deleted {deleted_count} orphaned sessions for updated timetable {timetable}")
        
        # Regenerate sessions for the new schedule
        result = regenerate_sessions_for_timetable(timetable)
        
        if result['new_sessions_count'] > 0:
            print(f"Generated {result['new_sessions_count']} new sessions for updated timetable {timetable}")


class SessionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing Session objects (for QR and attendance data).
    Read-only to view session information, QR codes, and attendance records.
    """
    queryset = Session.objects.all().select_related('timetable', 'timetable__course', 'timetable__room')
    serializer_class = SessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filter sessions by various query parameters:
        - timetable_id: Filter by specific timetable
        - course_id: Filter by course (through timetable)
        - is_active: Filter by active status
        - qr_code: Find specific session by QR code
        """
        queryset = Session.objects.all().select_related('timetable', 'timetable__course', 'timetable__room')
        
        timetable_id = self.request.query_params.get('timetable_id', None)
        if timetable_id is not None:
            queryset = queryset.filter(timetable_id=timetable_id)
        
        course_id = self.request.query_params.get('course_id', None)
        if course_id is not None:
            queryset = queryset.filter(timetable__course_id=course_id)
        
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            is_active_bool = is_active.lower() in ('true', '1', 'yes')
            queryset = queryset.filter(is_active=is_active_bool)
        
        qr_code = self.request.query_params.get('qr_code', None)
        if qr_code is not None:
            queryset = queryset.filter(qr_code=qr_code)
        
        return queryset


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def start_session(request):
    """
    Start a new session for a timetable.
    Can either start a scheduled session or create a new ad-hoc session.
    Automatically generates QR code and secret using HMAC.
    Only one active session is allowed per timetable at a time.
    
    Request body:
    {
        "timetable_id": 1,
        "session_id": 123  // Optional: ID of scheduled session to start
    }
    """
    serializer = StartSessionSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    timetable_id = serializer.validated_data['timetable_id']
    session_id = request.data.get('session_id', None)  # Optional scheduled session ID
    user = request.user
    
    # Only professors can start sessions
    if not user.is_professor:
        return Response(
            {'error': 'Only professors can start sessions.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        timetable = Timetable.objects.select_related('course').get(id=timetable_id)
    except Timetable.DoesNotExist:
        return Response(
            {'error': 'Timetable not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if user is the professor of this course
    if timetable.course.professor != user:
        return Response(
            {'error': 'You can only start sessions for your own courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check if there's already an active session for this timetable
    existing_active_session = Session.objects.filter(
        timetable=timetable,
        is_active=True
    ).first()
    
    if existing_active_session:
        # Check if it should be auto-expired based on expires_at timestamp
        now = timezone.now()
        
        if existing_active_session.expires_at and now > existing_active_session.expires_at:
            # Auto-expire the old session
            existing_active_session.is_active = False
            existing_active_session.save(update_fields=['is_active'])
        else:
            # There's still an active session
            return Response(
                {
                    'error': 'There is already an active session for this timetable.',
                    'active_session': SessionSerializer(existing_active_session).data
                },
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Calculate expiration time based on timetable's end_time (for today)
    from datetime import datetime
    now = timezone.now()
    today = now.date()
    scheduled_end_datetime = datetime.combine(today, timetable.end_time)
    scheduled_end_datetime = timezone.make_aware(scheduled_end_datetime) if timezone.is_naive(scheduled_end_datetime) else scheduled_end_datetime
    
    # Use the scheduled end time or 2 hours from now, whichever is sooner
    two_hours_from_now = now + timedelta(hours=2)
    expires_at = min(scheduled_end_datetime, two_hours_from_now)
    
    # Generate QR secret (random secure string)
    qr_secret = secrets.token_urlsafe(32)
    
    # Generate random nonce for security
    nonce = secrets.token_urlsafe(32)
    
    # Check if we're starting a scheduled session or creating a new one
    if session_id:
        try:
            session = Session.objects.get(id=session_id, timetable=timetable)
            
            # Update the scheduled session with QR code and make it active
            session.qr_secret = qr_secret
            session.nonce = nonce
            session.expires_at = expires_at
            session.is_started = True
            session.is_active = True
            
            # Generate temporary QR code
            temp_qr_code = f"temp_{uuid.uuid4().hex}"
            session.qr_code = temp_qr_code
            session.save()
            
        except Session.DoesNotExist:
            return Response(
                {'error': 'Scheduled session not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
    else:
        # Create new ad-hoc session
        temp_qr_code = f"temp_{uuid.uuid4().hex}"
        session = Session.objects.create(
            timetable=timetable,
            scheduled_date=today,
            qr_code=temp_qr_code,
            qr_secret=qr_secret,
            nonce=nonce,
            is_active=True,
            is_started=True,
            expires_at=expires_at
        )
    
    # Compute HMAC signature using session_id + nonce + expires_at
    hmac_signature = compute_sig(
        session_id=session.id,
        nonce=nonce,
        expires_at=expires_at,
        qr_secret=qr_secret
    )
    
    # Generate QR code: session_id:nonce:expires_timestamp:signature
    expires_timestamp = str(int(expires_at.timestamp()))
    qr_code = f"{session.id}:{nonce}:{expires_timestamp}:{hmac_signature}"
    
    # Update session with the generated QR code
    session.qr_code = qr_code
    session.save(update_fields=['qr_code'])
    
    # Return created session with full details
    response_serializer = SessionSerializer(session)
    return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def scan_attendance(request):
    """
    Scan QR code and record attendance.
    Validates QR signature, expiration, enrollment, and prevents duplicates.
    """
    serializer = ScanAttendanceSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    qr_code = serializer.validated_data['qr_code']
    student = request.user
    
    # Check if user is a student
    if not student.is_student:
        return Response(
            {'error': 'Only students can scan attendance.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Parse QR code: session_id:nonce:expires_timestamp:signature
    try:
        parts = qr_code.split(':')
        if len(parts) != 4:
            return Response(
                {'error': 'Invalid QR code format.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session_id = int(parts[0])
        nonce = parts[1]
        expires_timestamp = parts[2]
        provided_signature = parts[3]
        
    except (ValueError, IndexError):
        return Response(
            {'error': 'Invalid QR code format.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Fetch session from database
    try:
        session = Session.objects.select_related(
            'timetable',
            'timetable__course'
        ).get(id=session_id)
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if session is active
    if not session.is_active:
        return Response(
            {'error': 'This session is no longer active.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if session should be expired based on expires_at timestamp
    now = timezone.now()
    
    # If current time has passed the expiration time, expire the session
    if now > session.expires_at:
        session.is_active = False
        session.save(update_fields=['is_active'])
        return Response(
            {'error': 'This session has expired.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if QR code has expired
    try:
        from datetime import datetime
        expires_dt = datetime.fromtimestamp(int(expires_timestamp), tz=timezone.get_current_timezone())
    except (ValueError, OSError):
        return Response(
            {'error': 'Invalid expiration timestamp.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if now > expires_dt:
        return Response(
            {'error': 'QR code has expired.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Verify HMAC signature
    expected_signature = compute_sig(
        session_id=session.id,
        nonce=nonce,
        expires_at=expires_dt,
        qr_secret=session.qr_secret
    )
    
    if provided_signature != expected_signature:
        return Response(
            {'error': 'Invalid QR code signature. QR code may be tampered.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if student is enrolled in the course
    course = session.timetable.course
    is_enrolled = Enrollment.objects.filter(
        student=student,
        course=course
    ).exists()
    
    if not is_enrolled:
        return Response(
            {'error': f'You are not enrolled in {course.code}.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check for duplicate attendance
    existing_attendance = Attendance.objects.filter(
        student=student,
        session=session
    ).first()
    
    if existing_attendance:
        return Response(
            {
                'error': 'You have already marked attendance for this session.',
                'attendance': AttendanceSerializer(existing_attendance).data
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get client IP address (optional)
    ip_address = request.META.get('REMOTE_ADDR', None)
    
    # Record attendance
    attendance = Attendance.objects.create(
        student=student,
        session=session,
        ip_address=ip_address,
        beacon_monitoring_started_at=timezone.now()
    )
    
    # Get beacon configuration from room (through timetable)
    course = session.timetable.course
    timetable = session.timetable
    beacon_config = None
    
    # Check if timetable has a room with beacon configuration (beacon monitoring is room-driven)
    if timetable.room and timetable.room.has_beacon():
        room = timetable.room
        
        # Calculate lecture duration
        from datetime import datetime, timedelta
        now = timezone.now()
        today = now.date()
        start_dt = datetime.combine(today, timetable.start_time)
        end_dt = datetime.combine(today, timetable.end_time)
        if end_dt <= start_dt:
            end_dt += timedelta(days=1)
        duration_minutes = int((end_dt - start_dt).total_seconds() / 60)
        
        beacon_config = {
            'uuid': room.beacon_uuid,
            'major': room.beacon_major,
            'minor': room.beacon_minor,
            'required': True,
            'check_interval_seconds': 10,
            'lecture_duration_minutes': duration_minutes,
            'required_presence_percent': 75,
            'room_number': room.room_number
        }
    
    return Response(
        {
            'success': True,
            'message': 'Attendance initiated.' + (' Start beacon monitoring.' if beacon_config else ''),
            'attendance': AttendanceSerializer(attendance).data,
            'beacon_config': beacon_config,
            'monitoring_required': bool(beacon_config)
        },
        status=status.HTTP_201_CREATED
    )


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def attendance_history(request):
    """
    Get attendance history for the authenticated user.
    Supports filtering by course_id, student_id, and date range.
    
    Query Parameters:
    - course_id: Filter by specific course (optional)
    - student_id: Filter by specific student (optional, professors/admins only)
    - start_date: Filter by start date YYYY-MM-DD (optional)
    - end_date: Filter by end date YYYY-MM-DD (optional)
    """
    user = request.user
    
    # Get base queryset
    if user.is_student:
        # Students see their own attendance
        queryset = Attendance.objects.filter(student=user).select_related(
            'session',
            'session__timetable',
            'session__timetable__course'
        )
    elif user.is_professor:
        # Professors see attendance for their courses
        queryset = Attendance.objects.filter(
            session__timetable__course__professor=user
        ).select_related(
            'student',
            'session',
            'session__timetable',
            'session__timetable__course'
        )
    else:
        # Admin or other users see all
        queryset = Attendance.objects.all().select_related(
            'student',
            'session',
            'session__timetable',
            'session__timetable__course'
        )
    
    # Filter by course_id if provided
    course_id = request.query_params.get('course_id', None)
    if course_id:
        queryset = queryset.filter(session__timetable__course_id=course_id)
    
    # Filter by date range if provided
    start_date = request.query_params.get('start_date', None)
    if start_date:
        queryset = queryset.filter(scanned_at__date__gte=start_date)
    
    end_date = request.query_params.get('end_date', None)
    if end_date:
        queryset = queryset.filter(scanned_at__date__lte=end_date)
    
    # Filter by student_id if provided (professors and admins only)
    student_id = request.query_params.get('student_id', None)
    if student_id:
        queryset = queryset.filter(student_id=student_id)
    
    # Serialize and return
    serializer = AttendanceSerializer(queryset, many=True)
    
    return Response({
        'count': queryset.count(),
        'results': serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def attendance_grouped(request):
    """
    Get student's attendance history pre-grouped by course and timetable.
    Returns a nested structure for easy frontend display.
    
    Query Parameters:
    - course_id: Filter by specific course (optional)
    - start_date: Filter from date YYYY-MM-DD (optional)
    - end_date: Filter to date YYYY-MM-DD (optional)
    """
    user = request.user
    
    # Only students can access their own grouped attendance
    if not user.is_student:
        return Response(
            {'error': 'Only students can access this endpoint.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get attendance with related data (single query with joins)
    queryset = Attendance.objects.filter(student=user).select_related(
        'session',
        'session__timetable',
        'session__timetable__course',
        'session__timetable__course__professor',
        'session__timetable__room'
    ).order_by('-scanned_at')
    
    # Apply filters
    course_id = request.query_params.get('course_id', None)
    if course_id:
        queryset = queryset.filter(session__timetable__course_id=course_id)
    
    start_date = request.query_params.get('start_date', None)
    if start_date:
        queryset = queryset.filter(scanned_at__date__gte=start_date)
    
    end_date = request.query_params.get('end_date', None)
    if end_date:
        queryset = queryset.filter(scanned_at__date__lte=end_date)
    
    # Group attendance by course and timetable
    grouped_data = {}
    total_attendance_count = 0
    
    for attendance in queryset:
        course = attendance.session.timetable.course
        timetable = attendance.session.timetable
        course_code = course.code
        
        # Initialize course group if not exists
        if course_code not in grouped_data:
            grouped_data[course_code] = {
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course_code,
                'professor_name': course.professor.get_full_name(),
                'professor_email': course.professor.email,
                'timetables': {},
                'total_sessions_attended': 0
            }
        
        # Create timetable key (e.g., "Monday 09:00-11:00")
        timetable_key = f"{timetable.get_day_of_week_display()} {timetable.start_time.strftime('%H:%M')}-{timetable.end_time.strftime('%H:%M')}"
        
        # Initialize timetable group if not exists
        if timetable_key not in grouped_data[course_code]['timetables']:
            grouped_data[course_code]['timetables'][timetable_key] = {
                'timetable_id': timetable.id,
                'day': timetable.get_day_of_week_display(),
                'day_of_week': timetable.day_of_week,
                'start_time': timetable.start_time,
                'end_time': timetable.end_time,
                'room': timetable.room.room_number if timetable.room else None,
                'attendances': [],
                'attendance_count': 0
            }
        
        # Add attendance record to this timetable
        grouped_data[course_code]['timetables'][timetable_key]['attendances'].append({
            'attendance_id': attendance.id,
            'session_id': attendance.session.id,
            'date': attendance.session.scheduled_date or attendance.scanned_at.date(),
            'scanned_at': attendance.scanned_at,
            'is_beacon_verified': attendance.is_beacon_verified,
            'presence_percent': attendance.presence_percent,
            'beacon_monitoring_started_at': attendance.beacon_monitoring_started_at,
            'currently_detecting_beacon': attendance.currently_detecting_beacon
        })
        
        # Update counters
        grouped_data[course_code]['timetables'][timetable_key]['attendance_count'] += 1
        grouped_data[course_code]['total_sessions_attended'] += 1
        total_attendance_count += 1
    
    # Calculate statistics for each course
    for course_code, course_data in grouped_data.items():
        # Count total timetables
        course_data['timetable_count'] = len(course_data['timetables'])
        
        # Sort attendances by date within each timetable (most recent first)
        for timetable_key, timetable_data in course_data['timetables'].items():
            timetable_data['attendances'].sort(
                key=lambda x: x['date'] if x['date'] else x['scanned_at'],
                reverse=True
            )
    
    # Build summary
    summary = {
        'total_courses': len(grouped_data),
        'total_attendance_records': total_attendance_count,
    }
    
    return Response({
        'summary': summary,
        'courses': grouped_data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def professor_student_attendance(request, student_id):
    """
    Get a specific student's attendance history pre-grouped by course and timetable.
    Only accessible by professors for students enrolled in their courses.
    
    URL Parameters:
    - student_id: The ID of the student to view
    
    Query Parameters:
    - course_id: Filter by specific course (optional, must be taught by this professor)
    - start_date: Filter from date YYYY-MM-DD (optional)
    - end_date: Filter to date YYYY-MM-DD (optional)
    """
    user = request.user
    
    # Only professors can access this endpoint
    if not user.is_professor:
        return Response(
            {'error': 'Only professors can access this endpoint.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get the student
    try:
        student = User.objects.get(id=student_id, is_student=True)
    except User.DoesNotExist:
        return Response(
            {'error': 'Student not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Get courses taught by this professor
    professor_course_ids = Course.objects.filter(professor=user).values_list('id', flat=True)
    
    # Check if student is enrolled in at least one course taught by this professor
    student_enrolled_in_professor_courses = Enrollment.objects.filter(
        student=student,
        course_id__in=professor_course_ids
    ).exists()
    
    if not student_enrolled_in_professor_courses:
        return Response(
            {'error': 'This student is not enrolled in any of your courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get attendance with related data - only for courses taught by this professor
    queryset = Attendance.objects.filter(
        student=student,
        session__timetable__course__professor=user  # Only professor's courses
    ).select_related(
        'session',
        'session__timetable',
        'session__timetable__course',
        'session__timetable__course__professor',
        'session__timetable__room'
    ).order_by('-scanned_at')
    
    # Apply filters
    course_id = request.query_params.get('course_id', None)
    if course_id:
        # Verify professor teaches this course
        if int(course_id) not in professor_course_ids:
            return Response(
                {'error': 'You do not teach this course.'},
                status=status.HTTP_403_FORBIDDEN
            )
        queryset = queryset.filter(session__timetable__course_id=course_id)
    
    start_date = request.query_params.get('start_date', None)
    if start_date:
        queryset = queryset.filter(scanned_at__date__gte=start_date)
    
    end_date = request.query_params.get('end_date', None)
    if end_date:
        queryset = queryset.filter(scanned_at__date__lte=end_date)
    
    # Group attendance by course and timetable (same logic as student endpoint)
    grouped_data = {}
    total_attendance_count = 0
    
    for attendance in queryset:
        course = attendance.session.timetable.course
        timetable = attendance.session.timetable
        course_code = course.code
        
        # Initialize course group if not exists
        if course_code not in grouped_data:
            grouped_data[course_code] = {
                'course_id': course.id,
                'course_name': course.name,
                'course_code': course_code,
                'timetables': {},
                'total_sessions_attended': 0
            }
        
        # Create timetable key (e.g., "Monday 09:00-11:00")
        timetable_key = f"{timetable.get_day_of_week_display()} {timetable.start_time.strftime('%H:%M')}-{timetable.end_time.strftime('%H:%M')}"
        
        # Initialize timetable group if not exists
        if timetable_key not in grouped_data[course_code]['timetables']:
            grouped_data[course_code]['timetables'][timetable_key] = {
                'timetable_id': timetable.id,
                'day': timetable.get_day_of_week_display(),
                'day_of_week': timetable.day_of_week,
                'start_time': timetable.start_time,
                'end_time': timetable.end_time,
                'room': timetable.room.room_number if timetable.room else None,
                'attendances': [],
                'attendance_count': 0
            }
        
        # Add attendance record to this timetable
        grouped_data[course_code]['timetables'][timetable_key]['attendances'].append({
            'attendance_id': attendance.id,
            'session_id': attendance.session.id,
            'date': attendance.session.scheduled_date or attendance.scanned_at.date(),
            'scanned_at': attendance.scanned_at,
            'is_beacon_verified': attendance.is_beacon_verified,
            'presence_percent': attendance.presence_percent,
            'beacon_monitoring_started_at': attendance.beacon_monitoring_started_at,
            'currently_detecting_beacon': attendance.currently_detecting_beacon
        })
        
        # Update counters
        grouped_data[course_code]['timetables'][timetable_key]['attendance_count'] += 1
        grouped_data[course_code]['total_sessions_attended'] += 1
        total_attendance_count += 1
    
    # Calculate statistics for each course
    for course_code, course_data in grouped_data.items():
        # Count total timetables
        course_data['timetable_count'] = len(course_data['timetables'])
        
        # Sort attendances by date within each timetable (most recent first)
        for timetable_key, timetable_data in course_data['timetables'].items():
            timetable_data['attendances'].sort(
                key=lambda x: x['date'] if x['date'] else x['scanned_at'],
                reverse=True
            )
    
    # Build response with student info
    return Response({
        'student': {
            'id': student.id,
            'name': student.get_full_name(),
            'email': student.email
        },
        'summary': {
            'total_courses': len(grouped_data),
            'total_attendance_records': total_attendance_count,
        },
        'courses': grouped_data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def my_timetables(request):
    """
    Get timetables (schedule) for the authenticated professor.
    Shows their courses and schedule so they can start sessions.
    """
    user = request.user
    
    # Only professors can access this
    if not user.is_professor:
        return Response(
            {'error': 'Only professors can access this endpoint.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get all timetables for courses taught by this professor
    timetables = Timetable.objects.filter(
        course__professor=user
    ).select_related('course').order_by('day_of_week', 'start_time')
    
    # Serialize the data
    serializer = TimetableSerializer(timetables, many=True)
    
    return Response({
        'count': timetables.count(),
        'timetables': serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def my_courses(request):
    """
    Get enrolled courses for the authenticated student.
    Includes next class info and attendance statistics.
    """
    user = request.user
    
    # Only students can access this
    if not user.is_student:
        return Response(
            {'error': 'Only students can access this endpoint.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get all courses the student is enrolled in
    enrollments = Enrollment.objects.filter(student=user).select_related('course', 'course__professor')
    courses = [enrollment.course for enrollment in enrollments]
    
    # Serialize the data with request context for attendance stats
    serializer = StudentCourseSerializer(courses, many=True, context={'request': request})
    
    return Response({
        'count': len(courses),
        'courses': serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def enroll_in_course(request):
    """
    Enroll the authenticated student in a course.
    
    Request body:
    {
        "course_id": 1
    }
    """
    user = request.user
    
    # Only students can enroll
    if not user.is_student:
        return Response(
            {'error': 'Only students can enroll in courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    serializer = EnrollStudentSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    course_id = serializer.validated_data['course_id']
    
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response(
            {'error': 'Course not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if already enrolled
    if Enrollment.objects.filter(student=user, course=course).exists():
        return Response(
            {'error': 'You are already enrolled in this course.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Create enrollment
    enrollment = Enrollment.objects.create(student=user, course=course)
    
    return Response({
        'success': True,
        'message': f'Successfully enrolled in {course.code} - {course.name}',
        'enrollment': EnrollmentSerializer(enrollment).data
    }, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated])
def unenroll_from_course(request, course_id):
    """
    Unenroll the authenticated student from a course.
    """
    user = request.user
    
    # Only students can unenroll
    if not user.is_student:
        return Response(
            {'error': 'Only students can unenroll from courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        enrollment = Enrollment.objects.get(student=user, course_id=course_id)
    except Enrollment.DoesNotExist:
        return Response(
            {'error': 'You are not enrolled in this course.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    course_code = enrollment.course.code
    course_name = enrollment.course.name
    enrollment.delete()
    
    return Response({
        'success': True,
        'message': f'Successfully unenrolled from {course_code} - {course_name}'
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def end_session(request, session_id):
    """
    End an active session. Only the professor who owns the course can end it.
    """
    user = request.user
    
    # Only professors can end sessions
    if not user.is_professor:
        return Response(
            {'error': 'Only professors can end sessions.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        session = Session.objects.select_related(
            'timetable', 'timetable__course', 'timetable__course__professor'
        ).get(id=session_id)
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if user is the professor of this course
    if session.timetable.course.professor != user:
        return Response(
            {'error': 'You can only end sessions for your own courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check if session is already ended
    if not session.is_active:
        return Response(
            {'error': 'This session has already ended.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # End the session
    session.is_active = False
    session.save(update_fields=['is_active'])
    
    # Get attendance count
    attendance_count = session.attendances.count()
    
    return Response({
        'success': True,
        'message': 'Session ended successfully.',
        'session': SessionSerializer(session).data,
        'total_attendance': attendance_count
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def start_session_for_timetable(request, timetable_id):
    """
    Start a new session for a timetable (frontend-compatible URL).
    This is a wrapper around the existing start_session view.
    Supports configurable duration_minutes and qr_refresh_interval.
    """
    # Add timetable_id to request data
    data = request.data.copy()
    data['timetable_id'] = timetable_id
    
    # Create a new request with modified data
    request._full_data = data
    
    # Call the existing start_session logic
    return start_session(request)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def refresh_qr_code(request, session_id):
    """
    Regenerate QR code for an active session.
    Only the professor who owns the course can refresh the QR code.
    """
    user = request.user
    
    # Only professors can refresh QR
    if not user.is_professor:
        return Response(
            {'error': 'Only professors can refresh QR codes.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        session = Session.objects.select_related(
            'timetable', 'timetable__course'
        ).get(id=session_id)
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if user is the professor of this course
    if session.timetable.course.professor != user:
        return Response(
            {'error': 'You can only refresh QR codes for your own courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check if session is active
    if not session.is_active:
        return Response(
            {'error': 'Cannot refresh QR code for inactive session.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if session has expired
    now = timezone.now()
    if now > session.expires_at:
        session.is_active = False
        session.save(update_fields=['is_active'])
        return Response(
            {'error': 'Session has expired.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Generate new nonce
    new_nonce = secrets.token_urlsafe(32)
    
    # Compute new signature
    new_signature = compute_sig(
        session_id=session.id,
        nonce=new_nonce,
        expires_at=session.expires_at,
        qr_secret=session.qr_secret
    )
    
    # Generate new QR code
    expires_timestamp = str(int(session.expires_at.timestamp()))
    new_qr_code = f"{session.id}:{new_nonce}:{expires_timestamp}:{new_signature}"
    
    # Update session
    session.nonce = new_nonce
    session.qr_code = new_qr_code
    session.save(update_fields=['nonce', 'qr_code'])
    
    return Response({
        'session_id': session.id,
        'qr_code': new_qr_code,
        'generated_at': now
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def resume_session(request, session_id):
    """
    Resume an expired or ended session.
    Only the professor who owns the course can resume it.
    The session must be for today's date and not already active.
    
    Request body (optional):
    {
        "duration_minutes": 60  // Optional: how long to extend the session (default: 60 minutes or until class end time)
    }
    """
    user = request.user
    
    # Only professors can resume sessions
    if not user.is_professor:
        return Response(
            {'error': 'Only professors can resume sessions.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    try:
        session = Session.objects.select_related(
            'timetable', 'timetable__course', 'timetable__course__professor'
        ).get(id=session_id)
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check if user is the professor of this course
    if session.timetable.course.professor != user:
        return Response(
            {'error': 'You can only resume sessions for your own courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check if session is already active
    if session.is_active:
        return Response(
            {'error': 'This session is already active.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if there's already another active session for this timetable
    existing_active = Session.objects.filter(
        timetable=session.timetable,
        is_active=True
    ).exclude(id=session_id).first()
    
    if existing_active:
        return Response(
            {'error': 'There is already an active session for this timetable. End it first before resuming this one.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    now = timezone.now()
    today = now.date()
    
    # Calculate new expiration time
    duration_minutes = request.data.get('duration_minutes', None)
    
    if duration_minutes:
        # Use custom duration
        new_expires_at = now + timedelta(minutes=int(duration_minutes))
    else:
        # Use default: 60 minutes or until class end time, whichever is later
        from datetime import datetime
        scheduled_end_datetime = datetime.combine(today, session.timetable.end_time)
        scheduled_end_datetime = timezone.make_aware(scheduled_end_datetime) if timezone.is_naive(scheduled_end_datetime) else scheduled_end_datetime
        
        # Handle classes that span midnight (e.g., 22:00-00:00)
        if session.timetable.end_time <= session.timetable.start_time:
            scheduled_end_datetime += timedelta(days=1)
        
        one_hour_from_now = now + timedelta(hours=1)
        new_expires_at = max(scheduled_end_datetime, one_hour_from_now)
    
    # Generate new QR secret and nonce
    new_qr_secret = secrets.token_urlsafe(32)
    new_nonce = secrets.token_urlsafe(32)
    
    # Compute new HMAC signature
    new_signature = compute_sig(
        session_id=session.id,
        nonce=new_nonce,
        expires_at=new_expires_at,
        qr_secret=new_qr_secret
    )
    
    # Generate new QR code
    expires_timestamp = str(int(new_expires_at.timestamp()))
    new_qr_code = f"{session.id}:{new_nonce}:{expires_timestamp}:{new_signature}"
    
    # Update and reactivate the session
    session.is_active = True
    session.qr_secret = new_qr_secret
    session.nonce = new_nonce
    session.qr_code = new_qr_code
    session.expires_at = new_expires_at
    session.save(update_fields=['is_active', 'qr_secret', 'nonce', 'qr_code', 'expires_at'])
    
    return Response({
        'success': True,
        'message': 'Session resumed successfully.',
        'session': SessionSerializer(session).data,
        'new_expires_at': new_expires_at
    }, status=status.HTTP_200_OK)


class EnrollmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing enrollments (admin functionality).
    """
    queryset = Enrollment.objects.all().select_related('student', 'course')
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """
        Filter enrollments based on query parameters.
        - course_id: Filter by course
        - student_id: Filter by student
        """
        queryset = Enrollment.objects.all().select_related('student', 'course', 'course__professor')
        
        course_id = self.request.query_params.get('course_id', None)
        if course_id:
            queryset = queryset.filter(course_id=course_id)
        
        student_id = self.request.query_params.get('student_id', None)
        if student_id:
            queryset = queryset.filter(student_id=student_id)
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Create a new enrollment (admin can enroll any student)"""
        student_id = request.data.get('student')
        course_id = request.data.get('course')
        
        # Check if enrollment already exists
        if Enrollment.objects.filter(student_id=student_id, course_id=course_id).exists():
            return Response(
                {'error': 'This student is already enrolled in this course.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return super().create(request, *args, **kwargs)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def session_attendance(request, session_id):
    """
    Get all attendance records for a specific session.
    Only the professor who owns the course can view this.
    
    Query Parameters:
    - include_absent: If 'true', includes list of enrolled students who didn't attend
    """
    user = request.user
    
    try:
        session = Session.objects.select_related(
            'timetable', 'timetable__course', 'timetable__course__professor', 'timetable__room'
        ).get(id=session_id)
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check permission - professor of the course or admin
    if not user.is_staff and session.timetable.course.professor != user:
        return Response(
            {'error': 'You can only view attendance for your own courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get all attendance for this session
    attendances = Attendance.objects.filter(session=session).select_related('student')
    
    # Check if we should include absent students
    include_absent = request.query_params.get('include_absent', '').lower() == 'true'
    
    # Build response data
    response_data = {
        'session_id': session.id,
        'course': {
            'id': session.timetable.course.id,
            'code': session.timetable.course.code,
            'name': session.timetable.course.name,
        },
        'timetable': {
            'id': session.timetable.id,
            'day': session.timetable.get_day_of_week_display(),
            'day_of_week': session.timetable.day_of_week,
            'start_time': session.timetable.start_time,
            'end_time': session.timetable.end_time,
            'room': session.timetable.room.room_number if session.timetable.room else None,
        },
        'scheduled_date': session.scheduled_date,
        'started_at': session.started_at,
        'is_active': session.is_active,
    }
    
    if include_absent:
        # Get all students enrolled in this course
        enrolled_students = User.objects.filter(
            enrollments__course=session.timetable.course,
            is_student=True
        ).select_related().order_by('last_name', 'first_name')
        
        # Get students who attended
        attended_student_ids = set(attendances.values_list('student_id', flat=True))
        
        # Build present list with full details
        present_list = []
        for attendance in attendances:
            present_list.append({
                'student_id': attendance.student.id,
                'student_name': attendance.student.get_full_name(),
                'student_email': attendance.student.email,
                'scanned_at': attendance.scanned_at,
                'is_beacon_verified': attendance.is_beacon_verified,
                'presence_percent': attendance.presence_percent,
                'status': 'present'
            })
        
        # Build absent list
        absent_list = []
        for student in enrolled_students:
            if student.id not in attended_student_ids:
                # Get student's last attendance in this course (for context)
                last_attendance = Attendance.objects.filter(
                    student=student,
                    session__timetable__course=session.timetable.course
                ).order_by('-scanned_at').first()
                
                absent_list.append({
                    'student_id': student.id,
                    'student_name': student.get_full_name(),
                    'student_email': student.email,
                    'last_attendance_date': last_attendance.scanned_at.date() if last_attendance else None,
                    'status': 'absent'
                })
        
        # Calculate statistics
        total_enrolled = enrolled_students.count()
        total_present = len(present_list)
        total_absent = len(absent_list)
        attendance_rate = round((total_present / total_enrolled * 100), 1) if total_enrolled > 0 else 0
        
        response_data.update({
            'total_enrolled': total_enrolled,
            'total_present': total_present,
            'total_absent': total_absent,
            'attendance_rate': attendance_rate,
            'present': present_list,
            'absent': absent_list
        })
    else:
        # Legacy format - just attendance records
        serializer = AttendanceSerializer(attendances, many=True)
        response_data.update({
            'total_attendance': attendances.count(),
            'attendances': serializer.data
        })
    
    return Response(response_data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def available_courses(request):
    """
    Get all available courses for enrollment.
    Public endpoint to browse courses.
    """
    courses = Course.objects.all().select_related('professor')
    
    # Add enrollment count and basic stats
    result = []
    for course in courses:
        result.append({
            'id': course.id,
            'name': course.name,
            'code': course.code,
            'professor': course.professor.get_full_name(),
            'professor_email': course.professor.email,
            'enrolled_students': course.enrollments.count(),
            'created_at': course.created_at,
        })
    
    return Response({
        'count': len(result),
        'courses': result
    }, status=status.HTTP_200_OK)


@api_view(['PUT', 'PATCH'])
@permission_classes([permissions.IsAuthenticated])
def update_profile(request):
    """
    Update current user's profile (first_name, last_name, email).
    Users can only update their own profile.
    
    Request body:
    {
        "first_name": "John",
        "last_name": "Doe",
        "email": "newemail@example.com"
    }
    """
    user = request.user
    
    # Get data from request
    first_name = request.data.get('first_name')
    last_name = request.data.get('last_name')
    email = request.data.get('email')
    
    # Validate email uniqueness if changed
    if email and email != user.email:
        if User.objects.filter(email=email).exists():
            return Response(
                {'error': 'This email is already in use by another user.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user.email = email
    
    # Update names if provided
    if first_name:
        user.first_name = first_name
    if last_name:
        user.last_name = last_name
    
    user.save()
    
    return Response({
        'message': 'Profile updated successfully.',
        'user': UserSerializer(user).data
    }, status=status.HTTP_200_OK)


@api_view(['PUT', 'PATCH'])
@permission_classes([permissions.IsAuthenticated, permissions.IsAdminUser])
def admin_update_user(request, user_id):
    """
    Admin endpoint to update any user's information.
    Admins can update email, first_name, last_name, roles, and active status.
    
    Request body:
    {
        "email": "user@example.com",
        "first_name": "John",
        "last_name": "Doe",
        "is_student": true,
        "is_professor": false,
        "is_active": true
    }
    """
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Use the UpdateUserSerializer
    serializer = UpdateUserSerializer(user, data=request.data, partial=True)
    
    if serializer.is_valid():
        serializer.save()
        return Response({
            'message': 'User updated successfully.',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, permissions.IsAdminUser])
def admin_reset_password(request, user_id):
    """
    Admin endpoint to reset any user's password without knowing the old password.
    
    Request body:
    {
        "new_password": "NewSecurePassword123!"
    }
    """
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Prevent resetting superuser password by non-superusers
    if user.is_superuser and not request.user.is_superuser:
        return Response(
            {'error': 'You cannot reset a superuser\'s password.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    serializer = AdminResetPasswordSerializer(data=request.data)
    
    if serializer.is_valid():
        # Use set_password to properly hash the new password
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        return Response({
            'message': 'Password reset successfully.',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, permissions.IsAdminUser])
def list_all_users(request):
    """
    Admin endpoint to list all users with filtering options.
    
    Query params:
    - role: 'student' or 'professor'
    - search: search by email, name
    - is_active: true/false
    """
    queryset = User.objects.all().order_by('-date_joined')
    
    # Filter by role
    role = request.query_params.get('role', None)
    if role == 'student':
        queryset = queryset.filter(is_student=True)
    elif role == 'professor':
        queryset = queryset.filter(is_professor=True)
    
    # Filter by active status
    is_active = request.query_params.get('is_active', None)
    if is_active is not None:
        is_active_bool = is_active.lower() in ('true', '1', 'yes')
        queryset = queryset.filter(is_active=is_active_bool)
    
    # Search
    search = request.query_params.get('search', None)
    if search:
        from django.db.models import Q
        queryset = queryset.filter(
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )
    
    serializer = UserSerializer(queryset, many=True)
    
    return Response({
        'count': queryset.count(),
        'users': serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def regenerate_course_sessions(request, course_id):
    """
    Regenerate sessions for all timetables of a course.
    Use this after setting semester dates on a course to generate sessions for existing timetables.
    Only professors of the course or admins can do this.
    """
    user = request.user
    
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({'error': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permission
    if not user.is_staff and course.professor != user:
        return Response({'error': 'You can only regenerate sessions for your own courses.'}, status=status.HTTP_403_FORBIDDEN)
    
    # Check if course has semester dates
    if not course.semester_start_date or not course.semester_end_date:
        return Response({
            'error': 'Course must have semester_start_date and semester_end_date set.',
            'hint': f'Update course {course_id} with semester dates first.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Get all timetables for this course
    timetables = Timetable.objects.filter(course=course)
    
    if not timetables.exists():
        return Response({
            'error': 'No timetables found for this course.',
            'hint': 'Create timetables first, then sessions will be generated automatically.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Generate sessions for each timetable
    total_created = 0
    results = []
    
    for timetable in timetables:
        created_sessions = generate_recurring_sessions(timetable)
        total_created += len(created_sessions)
        results.append({
            'timetable_id': timetable.id,
            'day': timetable.get_day_of_week_display(),
            'time': f"{timetable.start_time} - {timetable.end_time}",
            'sessions_created': len(created_sessions)
        })
    
    return Response({
        'success': True,
        'course': {
            'id': course.id,
            'name': course.name,
            'code': course.code,
            'semester_start': course.semester_start_date,
            'semester_end': course.semester_end_date
        },
        'total_sessions_created': total_created,
        'timetables': results
    }, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def scheduled_sessions(request):
    """
    Get scheduled sessions for courses.
    Professors see their own course sessions.
    Students see sessions for courses they're enrolled in.
    
    Query params:
    - course_id: Filter by course (optional)
    - timetable_id: Filter by timetable (optional)
    - upcoming: true/false - show only upcoming sessions (optional)
    """
    user = request.user
    
    # Base queryset
    queryset = Session.objects.all().select_related('timetable', 'timetable__course')
    
    # Filter based on user role
    if user.is_professor:
        # Professors see sessions for their courses
        queryset = queryset.filter(timetable__course__professor=user)
    elif user.is_student:
        # Students see sessions for courses they're enrolled in
        enrolled_courses = Enrollment.objects.filter(student=user).values_list('course_id', flat=True)
        queryset = queryset.filter(timetable__course_id__in=enrolled_courses)
    elif not user.is_staff:
        # Non-admin, non-professor, non-student users see nothing
        return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
    
    # Apply filters
    course_id = request.query_params.get('course_id', None)
    if course_id:
        queryset = queryset.filter(timetable__course_id=course_id)
    
    timetable_id = request.query_params.get('timetable_id', None)
    if timetable_id:
        queryset = queryset.filter(timetable_id=timetable_id)
    
    # Filter upcoming sessions
    upcoming = request.query_params.get('upcoming', None)
    if upcoming and upcoming.lower() in ('true', '1', 'yes'):
        today = timezone.now().date()
        queryset = queryset.filter(scheduled_date__gte=today)
    
    # Order by scheduled date
    queryset = queryset.order_by('scheduled_date', 'timetable__start_time')
    
    # Serialize
    serializer = SessionSerializer(queryset, many=True)
    
    return Response({
        'count': queryset.count(),
        'sessions': serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, permissions.IsAdminUser])
def generate_user_email(request):
    """
    Generate a unique email address based on first name and last name.
    Admin only endpoint. Supports both session and JWT authentication.
    
    Request body:
    {
        "first_name": "Luka",
        "last_name": "Neparidze"
    }
    """
    # Support both JSON and form data
    if hasattr(request, 'data'):
        first_name = request.data.get('first_name', '').strip()
        last_name = request.data.get('last_name', '').strip()
    else:
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
    
    if not first_name or not last_name:
        return Response(
            {'error': 'First name and last name are required.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        email = generate_unique_email(first_name, last_name)
        return Response({
            'email': email,
            'first_name': first_name,
            'last_name': last_name
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return Response(
            {'error': f'Failed to generate email: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def beacon_status_update(request):
    """
    Update beacon detection status for an attendance record.
    Students send periodic updates about whether they're currently detecting the beacon.
    
    Request body:
    {
        "attendance_id": 123,
        "currently_detecting": true,
        "last_detection_time": "2024-01-19T10:30:00Z"
    }
    """
    attendance_id = request.data.get('attendance_id')
    currently_detecting = request.data.get('currently_detecting', False)
    
    if not attendance_id:
        return Response(
            {'error': 'attendance_id is required.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        attendance = Attendance.objects.get(id=attendance_id, student=request.user)
    except Attendance.DoesNotExist:
        return Response(
            {'error': 'Attendance record not found or you do not have permission to update it.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Update attendance with current beacon status
    attendance.currently_detecting_beacon = currently_detecting
    attendance.last_beacon_status_update = timezone.now()
    attendance.save(update_fields=['currently_detecting_beacon', 'last_beacon_status_update'])
    
    return Response({
        'success': True,
        'message': 'Beacon status updated successfully.',
        'attendance_id': attendance.id,
        'currently_detecting': attendance.currently_detecting_beacon,
        'last_update': attendance.last_beacon_status_update
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def submit_beacon_results(request):
    """
    Submit final beacon detection results after monitoring period ends.
    
    Request body:
    {
        "attendance_id": 123,
        "total_checks": 100,
        "detections": 85,
        "presence_percent": 85.0,
        "detection_log": [
            {
                "timestamp": "2024-01-19T10:30:00Z",
                "detected": true,
                "rssi": -65,
                "device_name": "MyBeacon"
            },
            ...
        ]
    }
    """
    attendance_id = request.data.get('attendance_id')
    total_checks = request.data.get('total_checks')
    detections = request.data.get('detections')
    presence_percent = request.data.get('presence_percent')
    detection_log = request.data.get('detection_log', [])
    
    if not attendance_id:
        return Response(
            {'error': 'attendance_id is required.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if total_checks is None or detections is None or presence_percent is None:
        return Response(
            {'error': 'total_checks, detections, and presence_percent are required.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        attendance = Attendance.objects.get(id=attendance_id, student=request.user)
    except Attendance.DoesNotExist:
        return Response(
            {'error': 'Attendance record not found or you do not have permission to update it.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Update attendance with final beacon results
    attendance.total_checks = total_checks
    attendance.detections = detections
    attendance.presence_percent = presence_percent
    attendance.beacon_monitoring_ended_at = timezone.now()
    attendance.currently_detecting_beacon = False
    
    # Determine if beacon verification passed (e.g., 75% threshold)
    course = attendance.session.timetable.course
    required_percent = 75.0  # Default threshold
    attendance.is_beacon_verified = presence_percent >= required_percent
    
    attendance.save(update_fields=[
        'total_checks', 'detections', 'presence_percent',
        'beacon_monitoring_ended_at', 'currently_detecting_beacon',
        'is_beacon_verified'
    ])
    
    # Create BeaconDetectionLog entries from detection_log
    from .models import BeaconDetectionLog
    from datetime import datetime
    
    log_entries = []
    for log_entry in detection_log:
        try:
            timestamp_str = log_entry.get('timestamp')
            if timestamp_str:
                # Parse ISO format timestamp
                log_timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                
                log_entries.append(BeaconDetectionLog(
                    attendance=attendance,
                    timestamp=log_timestamp,
                    detected=log_entry.get('detected', False),
                    rssi=log_entry.get('rssi'),
                    device_name=log_entry.get('device_name')
                ))
        except (ValueError, TypeError) as e:
            # Skip invalid log entries
            continue
    
    # Bulk create log entries for efficiency
    if log_entries:
        BeaconDetectionLog.objects.bulk_create(log_entries)
    
    return Response({
        'success': True,
        'message': 'Beacon results submitted successfully.',
        'attendance_id': attendance.id,
        'is_beacon_verified': attendance.is_beacon_verified,
        'presence_percent': attendance.presence_percent,
        'logs_created': len(log_entries)
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def live_beacon_status(request, session_id):
    """
    Get live beacon detection status for all students in a session.
    Professors use this to monitor which students are currently detecting beacons.
    
    Response:
    {
        "session_id": 123,
        "total_students": 25,
        "students": [
            {
                "student_id": 1,
                "student_name": "John Doe",
                "student_email": "john@example.com",
                "currently_detecting": true,
                "last_update": "2024-01-19T10:35:00Z",
                "presence_percent": 85.0
            },
            ...
        ]
    }
    """
    try:
        session = Session.objects.select_related(
            'timetable', 'timetable__course', 'timetable__course__professor'
        ).get(id=session_id)
    except Session.DoesNotExist:
        return Response(
            {'error': 'Session not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Check permission - professor of the course or admin
    if not request.user.is_staff and session.timetable.course.professor != request.user:
        return Response(
            {'error': 'You can only view beacon status for your own courses.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get all attendances for this session with beacon monitoring
    attendances = Attendance.objects.filter(
        session=session
    ).select_related('student').order_by('student__last_name', 'student__first_name')
    
    students_data = []
    for attendance in attendances:
        students_data.append({
            'student_id': attendance.student.id,
            'student_name': attendance.student.get_full_name(),
            'student_email': attendance.student.email,
            'currently_detecting': attendance.currently_detecting_beacon,
            'last_update': attendance.last_beacon_status_update,
            'presence_percent': attendance.presence_percent,
            'is_beacon_verified': attendance.is_beacon_verified
        })
    
    return Response({
        'session_id': session.id,
        'course_code': session.timetable.course.code,
        'course_name': session.timetable.course.name,
        'total_students': len(students_data),
        'students': students_data
    }, status=status.HTTP_200_OK)
