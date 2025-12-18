from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, CourseViewSet, TimetableViewSet, SessionViewSet,
    EnrollmentViewSet,
    start_session, scan_attendance, attendance_history, my_timetables,
    my_courses, enroll_in_course, unenroll_from_course,
    end_session, session_attendance, available_courses,
    update_profile, admin_update_user, list_all_users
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

# Export urlpatterns
urlpatterns = router.urls + [
    # QR Attendance endpoints
    path('start-session/', start_session, name='start-session'),
    path('end-session/<int:session_id>/', end_session, name='end-session'),
    path('scan-attendance/', scan_attendance, name='scan-attendance'),
    path('attendance-history/', attendance_history, name='attendance-history'),
    path('session-attendance/<int:session_id>/', session_attendance, name='session-attendance'),
    
    # Professor endpoints
    path('my-timetables/', my_timetables, name='my-timetables'),
    
    # Student endpoints
    path('my-courses/', my_courses, name='my-courses'),
    path('enroll/', enroll_in_course, name='enroll'),
    path('unenroll/<int:course_id>/', unenroll_from_course, name='unenroll'),
    
    # Public endpoints
    path('available-courses/', available_courses, name='available-courses'),
    
    # User profile management
    path('profile/update/', update_profile, name='update-profile'),
    
    # Admin user management endpoints
    path('admin/users/', list_all_users, name='admin-list-users'),
    path('admin/users/<int:user_id>/update/', admin_update_user, name='admin-update-user'),
    
    # Authentication endpoints
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='auth-login'),
    path('auth/verify/', TokenVerifyView.as_view(), name='auth-verify'),
    path('auth/me/', current_user, name='auth-me'),
    path('auth/change-password/', change_password, name='auth-change-password'),
    path('auth/logout/', logout, name='auth-logout'),
]

