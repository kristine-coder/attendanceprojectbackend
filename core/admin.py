from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.urls import path, reverse
from .models import User, Course, Enrollment, Timetable, Session, Attendance, Room
from .forms import CustomUserCreationForm, SessionAdminForm, TimetableAdminForm


# Custom User Admin
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = CustomUserCreationForm
    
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
            'fields': ('first_name', 'last_name', 'email', 'password1', 'password2'),
        }),
        ('Role Information', {
            'fields': ('is_student', 'is_professor'),
        }),
    )
    
    class Media:
        js = ('admin/js/user_email_generator.js',)
        css = {
            'all': ('admin/css/user_email_generator.css',)
        }
    
    def get_form(self, request, obj=None, **kwargs):
        """Override to ensure our custom form is used"""
        if obj is None:  # Adding a new user
            kwargs['form'] = self.add_form
        return super().get_form(request, obj, **kwargs)
    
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
    list_display = ['code', 'name', 'professor', 'semester_start_date', 'semester_end_date', 'session_count', 'created_at']
    list_filter = ['professor', 'created_at']
    search_fields = ['code', 'name']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        (None, {
            'fields': ('code', 'name', 'professor')
        }),
        ('Semester Dates', {
            'fields': ('semester_start_date', 'semester_end_date'),
            'description': 'Set semester dates to automatically generate recurring sessions for timetables'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    actions = ['regenerate_all_sessions']
    
    def session_count(self, obj):
        """Count total sessions for this course"""
        return Session.objects.filter(timetable__course=obj).count()
    session_count.short_description = 'Sessions'
    
    def regenerate_all_sessions(self, request, queryset):
        """Regenerate sessions for selected courses"""
        from .utils import generate_recurring_sessions
        total_created = 0
        for course in queryset:
            if course.semester_start_date and course.semester_end_date:
                for timetable in course.timetables.all():
                    sessions = generate_recurring_sessions(timetable)
                    total_created += len(sessions)
        self.message_user(request, f'Generated {total_created} new sessions for selected courses.')
    regenerate_all_sessions.short_description = 'Regenerate sessions for selected courses'


# Enrollment Admin
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'get_class_schedule', 'enrolled_at']
    list_filter = ['course', 'enrolled_at']
    search_fields = ['student__email', 'student__first_name', 'student__last_name', 'course__code', 'course__name']
    readonly_fields = ['enrolled_at']
    
    def get_class_schedule(self, obj):
        """Display class schedule as 'Day, HH:MM'"""
        timetables = obj.course.timetables.all().order_by('day_of_week', 'start_time')
        if not timetables:
            return "No schedule"
        
        schedule_items = []
        for tt in timetables:
            schedule_items.append(f"{tt.get_day_of_week_display()}, {tt.start_time.strftime('%H:%M')}")
        
        if not schedule_items:
            return "No schedule"
        
        joined_schedule = '<br>'.join(schedule_items)
        if not joined_schedule or joined_schedule.strip() == '':
            return "No schedule"
        
        # Use format_html with explicit format string
        return format_html('{}', joined_schedule)
    
    get_class_schedule.short_description = 'Class Schedule'


# Timetable Admin
class TimetableAdmin(admin.ModelAdmin):
    form = TimetableAdminForm
    list_display = ['course', 'day_of_week', 'start_time', 'end_time', 'room', 'session_count']
    list_filter = ['day_of_week', 'course']
    search_fields = ['course__code', 'course__name', 'room']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['regenerate_sessions']
    
    class Media:
        js = ('admin/js/timetable_duration.js',)
        css = {
            'all': ('admin/css/timetable_duration.css',)
        }
    
    def session_count(self, obj):
        """Count sessions for this timetable"""
        return obj.sessions.count()
    session_count.short_description = 'Sessions'
    
    def regenerate_sessions(self, request, queryset):
        """Regenerate sessions for selected timetables"""
        from .utils import generate_recurring_sessions
        total_created = 0
        for timetable in queryset:
            sessions = generate_recurring_sessions(timetable)
            total_created += len(sessions)
        self.message_user(request, f'Generated {total_created} new sessions for selected timetables.')
    regenerate_sessions.short_description = 'Regenerate sessions for selected timetables'
    
    def save_model(self, request, obj, form, change):
        """Auto-generate sessions when saving a timetable, and clean up old sessions if day changed"""
        from .utils import generate_recurring_sessions, cleanup_orphaned_sessions_for_timetable
        
        # Track if this is an update where the day changed
        deleted_count = 0
        if change and 'day_of_week' in form.changed_data:
            # Day was changed - we'll clean up orphaned sessions after saving
            pass
        
        super().save_model(request, obj, form, change)
        
        # If this was an update, clean up sessions that are on the wrong day
        if change:
            deleted_count = cleanup_orphaned_sessions_for_timetable(obj)
        
        # Generate sessions for this timetable
        created_sessions = generate_recurring_sessions(obj)
        
        # Build message
        messages = []
        if deleted_count > 0:
            messages.append(f'Deleted {deleted_count} old sessions')
        if created_sessions:
            messages.append(f'Generated {len(created_sessions)} new sessions')
        
        if messages:
            self.message_user(request, f'{" and ".join(messages)} for this timetable.')


# Session Admin
class SessionAdmin(admin.ModelAdmin):
    form = SessionAdminForm
    list_display = ['id', 'get_course', 'get_day', 'scheduled_date', 'is_started', 'is_active', 'started_at']
    list_filter = ['is_active', 'is_started', 'scheduled_date', 'timetable__course']
    search_fields = ['timetable__course__code', 'timetable__course__name', 'qr_code']
    readonly_fields = ['started_at', 'qr_code', 'qr_secret', 'nonce']
    ordering = ['scheduled_date', 'timetable__start_time']
    date_hierarchy = 'scheduled_date'
    
    # Define fields for add form (exclude auto-generated fields)
    fields = ['timetable', 'scheduled_date', 'is_active', 'expires_at']
    
    def get_course(self, obj):
        return obj.timetable.course.code
    get_course.short_description = 'Course'
    get_course.admin_order_field = 'timetable__course__code'
    
    def get_day(self, obj):
        return obj.timetable.get_day_of_week_display()
    get_day.short_description = 'Day'
    
    def get_fields(self, request, obj=None):
        """Show different fields when editing vs adding"""
        if obj:  # Editing existing session
            return ['timetable', 'scheduled_date', 'qr_code', 'qr_secret', 'nonce', 'started_at', 'is_started', 'is_active', 'expires_at']
        else:  # Adding new session
            return ['timetable', 'scheduled_date', 'is_active', 'expires_at']
    
    def get_form(self, request, obj=None, **kwargs):
        """Use custom form only when adding new sessions"""
        if obj is None:  # Adding a new session
            kwargs['form'] = SessionAdminForm
        return super().get_form(request, obj, **kwargs)
    
    def save_model(self, request, obj, form, change):
        """Auto-generate QR code, secret, and nonce when saving through admin"""
        import secrets
        import hmac
        import hashlib
        import uuid
        from django.utils import timezone
        from datetime import timedelta
        
        # If this is a new object (not an edit), generate the required fields
        if not change:
            # Generate QR secret (random secure string)
            obj.qr_secret = secrets.token_urlsafe(32)
            
            # Generate random nonce for security
            obj.nonce = secrets.token_urlsafe(32)
            
            # Use temporary unique QR code, will be updated after we have the ID
            obj.qr_code = f"temp_{uuid.uuid4().hex}"
            
            # If expires_at is not set, set it to 2 hours from now
            if not obj.expires_at:
                obj.expires_at = timezone.now() + timedelta(hours=2)
            
            # Save first to get the ID
            super().save_model(request, obj, form, change)
            
            # Now compute HMAC signature using session_id + nonce + expires_at
            expires_timestamp = str(int(obj.expires_at.timestamp()))
            data = f"{obj.id}:{obj.nonce}:{expires_timestamp}"
            
            # Compute HMAC-SHA256 signature
            signature = hmac.new(
                obj.qr_secret.encode('utf-8'),
                data.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            # Generate final QR code: session_id:nonce:expires_timestamp:signature
            obj.qr_code = f"{obj.id}:{obj.nonce}:{expires_timestamp}:{signature}"
            
            # Update the QR code
            obj.save(update_fields=['qr_code'])
        else:
            # If editing an existing session, just save normally
            super().save_model(request, obj, form, change)


# Attendance Admin
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'session', 'scanned_at', 'ip_address', 'is_beacon_verified', 'presence_percent']
    list_filter = ['scanned_at', 'session__timetable__course', 'is_beacon_verified']
    search_fields = ['student__email', 'student__first_name', 'student__last_name', 'session__timetable__course__code']
    readonly_fields = ['scanned_at', 'beacon_monitoring_started_at', 'beacon_monitoring_ended_at']


# Room Admin
@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'beacon_status', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['room_number', 'beacon_uuid']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['room_number']
    
    fieldsets = (
        ('Room Information', {
            'fields': ('room_number', 'is_active')
        }),
        ('Beacon Configuration', {
            'fields': ('beacon_uuid', 'beacon_major', 'beacon_minor'),
            'description': 'Configure the iBeacon for this room. All three fields must be filled for beacon verification to work.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def beacon_status(self, obj):
        """Display beacon configuration status"""
        if obj.has_beacon():
            return format_html(
                '<span style="color: green;">✓ Configured</span><br/>'
                '<small>UUID: ...{}<br/>Major: {} | Minor: {}</small>',
                obj.beacon_uuid[-8:] if obj.beacon_uuid else '',
                obj.beacon_major,
                obj.beacon_minor
            )
        return format_html('<span style="color: gray;">Not configured</span>')
    beacon_status.short_description = 'Beacon Status'


# Register models
admin.site.register(User, UserAdmin)
admin.site.register(Course, CourseAdmin)
admin.site.register(Enrollment, EnrollmentAdmin)
admin.site.register(Timetable, TimetableAdmin)
admin.site.register(Session, SessionAdmin)
admin.site.register(Attendance, AttendanceAdmin)