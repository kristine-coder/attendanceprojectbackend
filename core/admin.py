from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from .models import User, Course, Enrollment, Timetable, Session, Attendance


# Custom User Admin
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    
    # Fields to display in the user list
    list_display = ['email', 'first_name', 'last_name', 'get_full_name', 'is_student', 'is_professor', 'is_staff', 'is_active']
    list_filter = ['is_student', 'is_professor', 'is_staff', 'is_active', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['email']
    
    # Enable editing of these fields directly in the list view
    list_editable = []  # Can't edit in list view with clickable links, but we'll add actions
    
    # Add actions for bulk operations
    actions = ['activate_users', 'deactivate_users', 'mark_as_student', 'mark_as_professor']

    # Override fieldsets completely to avoid usable_password issue
    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        ('Personal info', {
            'fields': ('first_name', 'last_name'),
            'description': 'Edit the user\'s personal information'
        }),
        ('Role Information', {
            'fields': ('is_student', 'is_professor'),
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined')
        }),
    )

    # Override add_fieldsets for creating new users
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'password1', 'password2'),
        }),
        ('Role Information', {
            'fields': ('is_student', 'is_professor'),
        }),
    )
    
    def get_full_name(self, obj):
        """Display full name in admin list"""
        return obj.get_full_name()
    get_full_name.short_description = 'Full Name'
    
    # Admin actions
    def activate_users(self, request, queryset):
        """Activate selected users"""
        count = queryset.update(is_active=True)
        self.message_user(request, f'{count} user(s) activated successfully.')
    activate_users.short_description = 'Activate selected users'
    
    def deactivate_users(self, request, queryset):
        """Deactivate selected users"""
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} user(s) deactivated successfully.')
    deactivate_users.short_description = 'Deactivate selected users'
    
    def mark_as_student(self, request, queryset):
        """Mark selected users as students"""
        count = queryset.update(is_student=True, is_professor=False)
        self.message_user(request, f'{count} user(s) marked as student(s).')
    mark_as_student.short_description = 'Mark as Student'
    
    def mark_as_professor(self, request, queryset):
        """Mark selected users as professors"""
        count = queryset.update(is_professor=True, is_student=False)
        self.message_user(request, f'{count} user(s) marked as professor(s).')
    mark_as_professor.short_description = 'Mark as Professor'


# Course Admin
class CourseAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'professor', 'created_at']
    list_filter = ['professor', 'created_at']
    search_fields = ['code', 'name']
    readonly_fields = ['created_at', 'updated_at']


# Enrollment Admin
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'enrolled_at']
    list_filter = ['course', 'enrolled_at']
    search_fields = ['student__email', 'student__first_name', 'student__last_name', 'course__code', 'course__name']
    readonly_fields = ['enrolled_at']


# Timetable Admin
class TimetableAdmin(admin.ModelAdmin):
    list_display = ['course', 'day_of_week', 'start_time', 'end_time', 'room']
    list_filter = ['day_of_week', 'course']
    search_fields = ['course__code', 'course__name', 'room']
    readonly_fields = ['created_at', 'updated_at']


# Session Admin
class SessionAdmin(admin.ModelAdmin):
    list_display = ['timetable', 'started_at', 'is_active', 'expires_at']
    list_filter = ['is_active', 'started_at', 'expires_at']
    search_fields = ['timetable__course__code', 'timetable__course__name', 'qr_code']
    readonly_fields = ['started_at', 'qr_code', 'qr_secret', 'nonce']


# Attendance Admin
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'session', 'scanned_at', 'ip_address']
    list_filter = ['scanned_at', 'session__timetable__course']
    search_fields = ['student__email', 'student__first_name', 'student__last_name', 'session__timetable__course__code']
    readonly_fields = ['scanned_at']


# Register models
admin.site.register(User, UserAdmin)
admin.site.register(Course, CourseAdmin)
admin.site.register(Enrollment, EnrollmentAdmin)
admin.site.register(Timetable, TimetableAdmin)
admin.site.register(Session, SessionAdmin)
admin.site.register(Attendance, AttendanceAdmin)