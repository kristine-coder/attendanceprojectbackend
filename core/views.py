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
from .models import Course, Timetable, Session, Attendance, Enrollment
from .serializers import (
    UserSerializer, CourseSerializer, TimetableSerializer, 
    SessionSerializer, StartSessionSerializer, ScanAttendanceSerializer,
    AttendanceSerializer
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
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]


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
    
    def get_queryset(self):
        """
        Optionally filter by course if course_id is provided in query params.
        """
        queryset = Timetable.objects.all().select_related('course')
        course_id = self.request.query_params.get('course_id', None)
        if course_id is not None:
            queryset = queryset.filter(course_id=course_id)
        return queryset


class SessionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing Session objects (for QR and attendance data).
    Read-only to view session information, QR codes, and attendance records.
    """
    queryset = Session.objects.all().select_related('timetable', 'timetable__course')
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
        queryset = Session.objects.all().select_related('timetable', 'timetable__course')
        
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
    Automatically generates QR code and secret using HMAC.
    """
    serializer = StartSessionSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    timetable_id = serializer.validated_data['timetable_id']
    
    try:
        timetable = Timetable.objects.select_related('course').get(id=timetable_id)
    except Timetable.DoesNotExist:
        return Response(
            {'error': 'Timetable not found.'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Generate QR secret (random secure string)
    qr_secret = secrets.token_urlsafe(32)
    
    # Generate random nonce for security
    nonce = secrets.token_urlsafe(32)
    
    # Calculate expiration time (default: 2 hours from now)
    expires_at = timezone.now() + timedelta(hours=2)
    
    # Create session first (to get session_id)
    # Use temporary unique QR code, will be updated after signature computation
    temp_qr_code = f"temp_{uuid.uuid4().hex}"
    session = Session.objects.create(
        timetable=timetable,
        qr_code=temp_qr_code,  # Temporary unique value, will be updated
        qr_secret=qr_secret,
        nonce=nonce,
        is_active=True,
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
    
    # Check if QR code has expired
    from datetime import datetime
    try:
        expires_dt = datetime.fromtimestamp(int(expires_timestamp), tz=timezone.get_current_timezone())
    except (ValueError, OSError):
        return Response(
            {'error': 'Invalid expiration timestamp.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if timezone.now() > expires_dt:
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
        ip_address=ip_address
    )
    
    return Response(
        {
            'success': True,
            'message': 'Attendance recorded successfully.',
            'attendance': AttendanceSerializer(attendance).data
        },
        status=status.HTTP_201_CREATED
    )


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def attendance_history(request):
    """
    Get attendance history for the authenticated user.
    Supports filtering by course_id and date range.
    
    Query Parameters:
    - course_id: Filter by specific course (optional)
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
    
    # Serialize and return
    serializer = AttendanceSerializer(queryset, many=True)
    
    return Response({
        'count': queryset.count(),
        'results': serializer.data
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
