from django.contrib.auth import get_user_model
from datetime import timedelta
import uuid

User = get_user_model()


def generate_email_from_name(first_name, last_name):
    if not first_name or not last_name:
        return None
    first_letter = first_name[0].lower() if first_name else ''
    last_name_clean = last_name.lower().strip().replace(' ', '')
    base_email = f"{first_letter}{last_name_clean}"
    email_username = base_email
    counter = 0
    while True:
        existing_emails = User.objects.filter(email__istartswith=email_username + '@')
        test_email = f"{email_username}@example.com"
        if not User.objects.filter(email__iexact=test_email).exists():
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
        counter += 1
        email_username = f"{base_email}{counter}"
    return email_username


def generate_unique_email(first_name, last_name, domain=None):
    if not first_name or not last_name:
        return None
    if domain is None:
        from django.conf import settings
        domain = getattr(settings, 'DEFAULT_EMAIL_DOMAIN', '@example.com')
    first_letter = first_name[0].lower() if first_name else ''
    last_name_clean = last_name.lower().strip().replace(' ', '').replace('-', '')
    import re
    last_name_clean = re.sub(r'[^a-z0-9]', '', last_name_clean)
    base_username = f"{first_letter}{last_name_clean}"
    username = base_username
    counter = 0
    while True:
        full_email = f"{username}{domain}"
        if not User.objects.filter(email__iexact=full_email).exists():
            return full_email
        counter += 1
        username = f"{base_username}{counter}"
        if counter > 1000:
            import secrets
            random_suffix = secrets.token_hex(4)
            return f"{base_username}{random_suffix}{domain}"


def generate_recurring_sessions(timetable):
    from .models import Session
    course = timetable.course
    if not course.semester_start_date or not course.semester_end_date:
        return []
    day_map = {'MON': 0, 'TUE': 1, 'WED': 2, 'THU': 3, 'FRI': 4, 'SAT': 5, 'SUN': 6}
    target_weekday = day_map.get(timetable.day_of_week)
    if target_weekday is None:
        return []
    current_date = course.semester_start_date
    days_ahead = target_weekday - current_date.weekday()
    if days_ahead < 0:
        days_ahead += 7
    first_session_date = current_date + timedelta(days=days_ahead)
    created_sessions = []
    session_date = first_session_date
    while session_date <= course.semester_end_date:
        existing_session = Session.objects.filter(timetable=timetable, scheduled_date=session_date).first()
        if not existing_session:
            session = Session.objects.create(
                timetable=timetable,
                scheduled_date=session_date,
                qr_code=f"scheduled_{uuid.uuid4().hex}",
                is_active=False,
                is_started=False,
            )
            created_sessions.append(session)
        session_date += timedelta(days=7)
    return created_sessions


def regenerate_sessions_for_timetable(timetable):
    created_sessions = generate_recurring_sessions(timetable)
    return {'new_sessions_count': len(created_sessions), 'sessions': created_sessions}
