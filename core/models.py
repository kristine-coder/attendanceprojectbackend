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


class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    professor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='courses')
    semester_start_date = models.DateField(null=True, blank=True, help_text='Start date of the semester')
    semester_end_date = models.DateField(null=True, blank=True, help_text='End date of the semester')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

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
    room = models.CharField(max_length=50, blank=True, null=True)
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
    qr_code = models.CharField(max_length=255, unique=True, null=True, blank=True)  # HMAC-signed QR code
    qr_secret = models.CharField(max_length=255, blank=True, null=True)  # Secret used for HMAC signing
    nonce = models.CharField(max_length=255, blank=True, null=True)  # Random nonce for security
    started_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False)  # Default to False for scheduled sessions
    expires_at = models.DateTimeField(null=True, blank=True)  # When the QR code expires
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
        
        now = timezone.now()
        
        # If current time has passed the expiration time, expire the session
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
    ip_address = models.GenericIPAddressField(blank=True, null=True)  # Optional: track IP for security
    
    class Meta:
        unique_together = ['student', 'session']  # Prevent duplicate scans
        verbose_name_plural = 'Attendances'
        ordering = ['-scanned_at']
    
    def __str__(self):
        return f"{self.student.email} - {self.session.timetable.course.code} - {self.scanned_at.strftime('%Y-%m-%d %H:%M')}"
