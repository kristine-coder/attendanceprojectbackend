from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, CourseViewSet, TimetableViewSet, SessionViewSet,
    EnrollmentViewSet, RoomViewSet,
    start_session, scan_attendance, attendance_history, attendance_grouped,
    professor_student_attendance, my_timetables,
    my_courses, enroll_in_course, unenroll_from_course,
    end_session, session_attendance, available_courses,
    update_profile, admin_update_user, admin_reset_password, list_all_users, generate_user_email,
    start_session_for_timetable, refresh_qr_code, scheduled_sessions,
    regenerate_course_sessions, resume_session,
    beacon_status_update, submit_beacon_results, live_beacon_status
)
from .auth_views import (
    CustomTokenObtainPairView, current_user,
    change_password, logout
)
from rest_framework_simplejwt.views import TokenVerifyView

# Create router and register viewsets
router = DefaultRouter()
router.register('users', UserViewSet, basename='user')
router.register('courses', CourseViewSet, basename='course')
router.register('timetables', TimetableViewSet, basename='timetable')
router.register('sessions', SessionViewSet, basename='session')
router.register('enrollments', EnrollmentViewSet, basename='enrollment')
router.register('rooms', RoomViewSet, basename='room')

# Export urlpatterns
urlpatterns = router.urls + [
    # QR Attendance endpoints - OLD FORMAT (backward compatibility)
    path('start-session/', start_session, name='start-session'),
    path('end-session/<int:session_id>/', end_session, name='end-session-old'),
    path('scan-attendance/', scan_attendance, name='scan-attendance'),
    path('attendance-history/', attendance_history, name='attendance-history'),
    path('session-attendance/<int:session_id>/', session_attendance, name='session-attendance-old'),
    
    # QR Attendance endpoints - NEW RESTful FORMAT (frontend-compatible)
    path('timetables/<int:timetable_id>/start-session/', start_session_for_timetable, name='start-session-timetable'),
    path('sessions/<int:session_id>/attendance/', session_attendance, name='session-attendance'),
    path('sessions/<int:session_id>/end/', end_session, name='end-session'),
    path('sessions/<int:session_id>/refresh-qr/', refresh_qr_code, name='refresh-qr'),
    path('sessions/<int:session_id>/resume/', resume_session, name='resume-session'),
    
    # Professor endpoints
    path('my-timetables/', my_timetables, name='my-timetables'),
    path('scheduled-sessions/', scheduled_sessions, name='scheduled-sessions'),
    path('courses/<int:course_id>/regenerate-sessions/', regenerate_course_sessions, name='regenerate-course-sessions'),
    path('professor/student-attendance/<int:student_id>/', professor_student_attendance, name='professor-student-attendance'),
    
    # Student endpoints
    path('my-courses/', my_courses, name='my-courses'),
    path('enroll/', enroll_in_course, name='enroll'),
    path('unenroll/<int:course_id>/', unenroll_from_course, name='unenroll'),
    path('student/attendance-grouped/', attendance_grouped, name='attendance-grouped'),
    
    # Public endpoints
    path('available-courses/', available_courses, name='available-courses'),
    
    # User profile management
    path('profile/update/', update_profile, name='update-profile'),
    
    # Admin user management endpoints
    path('admin/users/', list_all_users, name='admin-list-users'),
    path('admin/users/<int:user_id>/update/', admin_update_user, name='admin-update-user'),
    path('admin/users/<int:user_id>/reset-password/', admin_reset_password, name='admin-reset-password'),
    path('admin/generate-email/', generate_user_email, name='admin-generate-email'),
    
    # Authentication endpoints
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='auth-login'),
    path('auth/verify/', TokenVerifyView.as_view(), name='auth-verify'),
    path('auth/me/', current_user, name='auth-me'),
    path('auth/change-password/', change_password, name='auth-change-password'),
    path('auth/logout/', logout, name='auth-logout'),
    
    # Bluetooth Beacon endpoints
    path('api/beacon/status/', beacon_status_update, name='beacon-status-update'),
    path('api/beacon/submit/', submit_beacon_results, name='beacon-submit-results'),
    path('api/beacon/live/<int:session_id>/', live_beacon_status, name='beacon-live-status'),
]

