from django.contrib.auth import get_user_model
from datetime import timedelta
import uuid

User = get_user_model()


def generate_email_from_name(first_name, last_name):
    """
    Generate an email address from first name and last name.
    Format: first_letter_of_first_name + last_name (lowercase, no spaces)
    If email exists, append number starting from 1.
    
    Example:
    - "Luka Neparidze" -> "lneparidze"
    - If "lneparidze" exists -> "lneparidze1"
    - If "lneparidze1" exists -> "lneparidze2"
    """
    if not first_name or not last_name:
        return None
    
    # Get first letter of first name and combine with last name
    first_letter = first_name[0].lower() if first_name else ''
    last_name_clean = last_name.lower().strip().replace(' ', '')
    
    # Generate base email (no domain yet, just the username part)
    base_email = f"{first_letter}{last_name_clean}"
    
    # Check if base email exists
    email_username = base_email
    counter = 0
    
    # Keep checking until we find an available email
    while True:
        # Construct full email (we'll need to add domain, but for now check username part)
        # We need to check against existing emails in the database
        # Extract username part from existing emails to compare
        existing_emails = User.objects.filter(email__istartswith=email_username + '@')
        
        # Check if exact email exists
        test_email = f"{email_username}@example.com"  # We'll use a default domain
        if not User.objects.filter(email__iexact=test_email).exists():
            # Check if any email starts with this username pattern
            # Actually, we need to check the username part before @
            existing_users = User.objects.all()
            email_exists = False
            
            for user in existing_users:
                if user.email and '@' in user.email:
                    existing_username = user.email.split('@')[0].lower()
                    if existing_username == email_username.lower():
                        email_exists = True
                        break
            
            if not email_exists:
                return email_username
        
        # If email exists, increment counter
        counter += 1
        email_username = f"{base_email}{counter}"
    
    return email_username


def generate_unique_email(first_name, last_name, domain=None):
    """
    Generate a unique email address from first name and last name.
    Returns the full email address with domain.
    
    Args:
        first_name: First name of the user
        last_name: Last name of the user
        domain: Email domain (default: None, will use '@example.com')
    
    Returns:
        Unique email address string
    """
    if not first_name or not last_name:
        return None
    
    # Default domain if not provided
    if domain is None:
        from django.conf import settings
        domain = getattr(settings, 'DEFAULT_EMAIL_DOMAIN', '@example.com')
    
    # Get first letter of first name and combine with last name
    first_letter = first_name[0].lower() if first_name else ''
    last_name_clean = last_name.lower().strip().replace(' ', '').replace('-', '')
    
    # Remove any special characters from last name
    import re
    last_name_clean = re.sub(r'[^a-z0-9]', '', last_name_clean)
    
    # Generate base email username
    base_username = f"{first_letter}{last_name_clean}"
    
    # Check if base email exists
    username = base_username
    counter = 0
    
    # Keep checking until we find an available email
    while True:
        # Construct full email
        full_email = f"{username}{domain}"
        
        # Check if this email exists (case-insensitive)
        if not User.objects.filter(email__iexact=full_email).exists():
            return full_email
        
        # If email exists, increment counter and try again
        counter += 1
        username = f"{base_username}{counter}"
        
        # Safety check to prevent infinite loop
        if counter > 1000:
            # Fallback: add random suffix
            import secrets
            random_suffix = secrets.token_hex(4)
            return f"{base_username}{random_suffix}{domain}"


def generate_recurring_sessions(timetable):
    """
    Generate recurring sessions for a timetable until the end of the semester.
    Creates sessions for each week based on the timetable's day_of_week.
    
    Args:
        timetable: Timetable object to generate sessions for
    
    Returns:
        List of created Session objects
    """
    from .models import Session
    
    course = timetable.course
    
    # Check if course has semester dates set
    if not course.semester_start_date or not course.semester_end_date:
        return []
    
    # Map day_of_week choices to Python weekday integers (0=Monday, 6=Sunday)
    day_map = {
        'MON': 0,
        'TUE': 1,
        'WED': 2,
        'THU': 3,
        'FRI': 4,
        'SAT': 5,
        'SUN': 6,
    }
    
    target_weekday = day_map.get(timetable.day_of_week)
    if target_weekday is None:
        return []
    
    # Find the first occurrence of the target day on or after semester start
    current_date = course.semester_start_date
    
    # Calculate days until the target weekday
    days_ahead = target_weekday - current_date.weekday()
    if days_ahead < 0:  # Target day already happened this week
        days_ahead += 7
    
    # Get the first session date
    first_session_date = current_date + timedelta(days=days_ahead)
    
    # Generate sessions for each week until semester end
    created_sessions = []
    session_date = first_session_date
    
    while session_date <= course.semester_end_date:
        # Check if session already exists for this date and timetable
        existing_session = Session.objects.filter(
            timetable=timetable,
            scheduled_date=session_date
        ).first()
        
        if not existing_session:
            # Create a placeholder session with unique qr_code using UUID
            session = Session.objects.create(
                timetable=timetable,
                scheduled_date=session_date,
                qr_code=f"scheduled_{uuid.uuid4().hex}",  # Temporary unique placeholder
                is_active=False,  # Not active until professor starts it
                is_started=False,
            )
            created_sessions.append(session)
        
        # Move to next week
        session_date += timedelta(days=7)
    
    return created_sessions


def regenerate_sessions_for_timetable(timetable, delete_old=False, old_day_of_week=None):
    """
    Regenerate sessions for a timetable if semester dates have changed.
    
    Args:
        timetable: Timetable object to regenerate sessions for
        delete_old: If True, delete existing sessions before regenerating
        old_day_of_week: Previous day_of_week value (used when day changed to delete orphaned sessions)
    
    Returns:
        Dictionary with counts of deleted and new sessions created
    """
    from .models import Session
    
    deleted_count = 0
    
    # If delete_old is True, delete all existing sessions for this timetable
    if delete_old:
        existing_sessions = Session.objects.filter(timetable=timetable)
        deleted_count = existing_sessions.count()
        existing_sessions.delete()
    
    # Generate new sessions
    created_sessions = generate_recurring_sessions(timetable)
    
    return {
        'deleted_count': deleted_count,
        'new_sessions_count': len(created_sessions),
        'sessions': created_sessions
    }


def cleanup_orphaned_sessions_for_timetable(timetable):
    """
    Delete sessions that don't match the timetable's current day_of_week.
    This is useful when a timetable's day has been changed.
    
    Args:
        timetable: Timetable object to check
    
    Returns:
        Number of deleted sessions
    """
    from .models import Session
    
    # Map day_of_week choices to Python weekday integers (0=Monday, 6=Sunday)
    day_map = {
        'MON': 0,
        'TUE': 1,
        'WED': 2,
        'THU': 3,
        'FRI': 4,
        'SAT': 5,
        'SUN': 6,
    }
    
    target_weekday = day_map.get(timetable.day_of_week)
    if target_weekday is None:
        return 0
    
    # Get all sessions for this timetable
    all_sessions = Session.objects.filter(timetable=timetable)
    
    # Find sessions that are on the wrong day
    orphaned_sessions = []
    for session in all_sessions:
        if session.scheduled_date and session.scheduled_date.weekday() != target_weekday:
            orphaned_sessions.append(session.id)
    
    # Delete orphaned sessions
    if orphaned_sessions:
        deleted_count = Session.objects.filter(id__in=orphaned_sessions).delete()[0]
        return deleted_count
    
    return 0
