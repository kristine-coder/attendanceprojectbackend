from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication"""
    
    def create_user(self, email, password=None, **extra_fields):
        """Create and return a regular user with an email and password"""
        if not email:
            raise ValueError('The Email field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """Create and return a superuser with an email and password"""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    # Make username optional and email required/unique
    username = None
    email = models.EmailField('email address', unique=True)
    first_name = models.CharField('first name', max_length=150)
    last_name = models.CharField('last name', max_length=150)
    
    is_student = models.BooleanField(default=False)
    is_professor = models.BooleanField(default=False)

    # Set email as the unique identifier
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    objects = UserManager()

    # Add these two lines to fix the clash:
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='core_user_set',  # Changed from default 'user_set'
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='core_user_set',  # Changed from default 'user_set'
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions',
    )

    def __str__(self):
        return self.email
    
    def get_full_name(self):
        """Return the first_name plus the last_name, with a space in between"""
        return f"{self.first_name} {self.last_name}".strip()
    
    def get_short_name(self):
        """Return the short name for the user"""
        return self.first_name


class Room(models.Model):
    """Physical classroom with beacon configuration"""
    room_number = models.CharField(max_length=50, unique=True, 
                                   help_text='Room identifier (e.g., "101", "Main Hall")')
    
    # Beacon configuration (embedded directly in room)
    beacon_uuid = models.CharField(max_length=36, blank=True, null=True,
                                  help_text='iBeacon UUID for this room')
    beacon_major = models.IntegerField(blank=True, null=True,
                                      help_text='iBeacon major value (0-65535)')
    beacon_minor = models.IntegerField(blank=True, null=True,
                                      help_text='iBeacon minor value (0-65535)')
    
    is_active = models.BooleanField(default=True, 
                                   help_text='Whether room is available for use')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['room_number']
        unique_together = [['beacon_uuid', 'beacon_major', 'beacon_minor']]
    
    def __str__(self):
        return self.room_number
    
    def has_beacon(self):
        """Check if room has complete beacon configuration"""
        return bool(self.beacon_uuid and self.beacon_major is not None and self.beacon_minor is not None)


class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    professor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses')
    semester_start_date = models.DateField(null=True, blank=True, help_text='Start date of the semester')
    semester_end_date = models.DateField(null=True, blank=True, help_text='End date of the semester')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Bluetooth Beacon Configuration (DEPRECATED - keeping for backward compatibility)
    beacon_uuid = models.CharField(max_length=36, blank=True, null=True, help_text='Bluetooth beacon UUID')
    beacon_major = models.IntegerField(blank=True, null=True, help_text='Beacon major value')
    beacon_minor = models.IntegerField(blank=True, null=True, help_text='Beacon minor value')
    beacon_required = models.BooleanField(default=False, help_text='Whether beacon verification is required for attendance')
    
    # NEW: Beacon verification enabled (replaces beacon_required)
    beacon_verification_enabled = models.BooleanField(default=False,
                                                      help_text='Require beacon verification for attendance')

    def __str__(self):
        return f"{self.code} - {self.name}"


class Enrollment(models.Model):
    """Student enrollment in courses"""
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='enrollments', limit_choices_to={'is_student': True})
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['student', 'course']
        verbose_name_plural = 'Enrollments'
    
    def __str__(self):
        return f"{self.student.email} - {self.course.code}"


class Timetable(models.Model):
    """Course schedule/timetable"""
    DAYS_OF_WEEK = [
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
        ('SAT', 'Saturday'),
        ('SUN', 'Sunday'),
    ]
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='timetables')
    day_of_week = models.CharField(max_length=3, choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, 
                            null=True, blank=True,
                            related_name='timetables',
                            help_text='Classroom for this lecture')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = 'Timetables'
        ordering = ['day_of_week', 'start_time']
    
    def __str__(self):
        return f"{self.course.code} - {self.get_day_of_week_display()} {self.start_time}"


class Session(models.Model):
    """QR session for attendance"""
    timetable = models.ForeignKey(Timetable, on_delete=models.CASCADE, related_name='sessions')
    scheduled_date = models.DateField(null=True, blank=True, help_text='The date this session is scheduled for')
    qr_code = models.CharField(max_length=255, unique=True, null=True, blank=True)
    qr_secret = models.CharField(max_length=255, blank=True, null=True)
    nonce = models.CharField(max_length=255, blank=True, null=True)
    started_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_started = models.BooleanField(default=False, help_text='Whether this session has been manually started by professor')
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"Session {self.id} - {self.timetable.course.code} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"
    
    def check_and_expire_if_needed(self):
        """
        Check if session should be automatically expired based on expires_at timestamp.
        Returns True if session is still active, False if it was expired.
        """
        from django.utils import timezone
        
        if not self.is_active:
            return False
        
        # If expires_at is not set, the session remains active
        if self.expires_at is None:
            return True
        
        now = timezone.now()
        
        if now > self.expires_at:
            self.is_active = False
            self.save(update_fields=['is_active'])
            return False
        
        return True


class Attendance(models.Model):
    """Student attendance records"""
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances', limit_choices_to={'is_student': True})
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='attendances')
    scanned_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    
    # Bluetooth Beacon Verification Fields
    is_beacon_verified = models.BooleanField(default=False, help_text='Whether beacon verification was successful')
    presence_percent = models.FloatField(blank=True, null=True, help_text='Percentage of time beacon was detected during session')
    total_checks = models.IntegerField(blank=True, null=True, help_text='Total number of beacon checks performed')
    detections = models.IntegerField(blank=True, null=True, help_text='Number of successful beacon detections')
    beacon_monitoring_started_at = models.DateTimeField(blank=True, null=True, help_text='When beacon monitoring started')
    beacon_monitoring_ended_at = models.DateTimeField(blank=True, null=True, help_text='When beacon monitoring ended')
    last_beacon_status_update = models.DateTimeField(blank=True, null=True, help_text='Last time beacon status was updated')
    currently_detecting_beacon = models.BooleanField(default=False, help_text='Whether beacon is currently being detected')
    
    class Meta:
        unique_together = ['student', 'session']
        verbose_name_plural = 'Attendances'
        ordering = ['-scanned_at']
    
    def __str__(self):
        return f"{self.student.email} - {self.session.timetable.course.code} - {self.scanned_at.strftime('%Y-%m-%d %H:%M')}"


class BeaconDetectionLog(models.Model):
    """Log of beacon detection events during attendance"""
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name='beacon_logs')
    timestamp = models.DateTimeField(help_text='When this detection check occurred')
    detected = models.BooleanField(help_text='Whether beacon was detected in this check')
    rssi = models.IntegerField(blank=True, null=True, help_text='Received Signal Strength Indicator')
    device_name = models.CharField(max_length=100, blank=True, null=True, help_text='Bluetooth device name')
    
    class Meta:
        ordering = ['timestamp']
        indexes = [
            models.Index(fields=['attendance', 'timestamp']),
        ]
    
    def __str__(self):
        status = "Detected" if self.detected else "Not detected"
        return f"{self.attendance.student.email} - {status} at {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
