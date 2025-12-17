from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, CourseViewSet, TimetableViewSet, SessionViewSet,
    start_session, scan_attendance, attendance_history, my_timetables
)
from .auth_views import (
    CustomTokenObtainPairView, register, current_user,
    change_password, logout
)
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

# Create router and register viewsets
router = DefaultRouter()
router.register('users', UserViewSet, basename='user')
router.register('courses', CourseViewSet, basename='course')
router.register('timetables', TimetableViewSet, basename='timetable')
router.register('sessions', SessionViewSet, basename='session')

# Export urlpatterns
urlpatterns = router.urls + [
    # QR Attendance endpoints
    path('start-session/', start_session, name='start-session'),
    path('scan-attendance/', scan_attendance, name='scan-attendance'),
    path('attendance-history/', attendance_history, name='attendance-history'),
    path('my-timetables/', my_timetables, name='my-timetables'),
    
    # Authentication endpoints
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='auth-login'),
    path('auth/register/', register, name='auth-register'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='auth-verify'),
    path('auth/me/', current_user, name='auth-me'),
    path('auth/change-password/', change_password, name='auth-change-password'),
    path('auth/logout/', logout, name='auth-logout'),
]

