from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Session


class Command(BaseCommand):
    help = 'Expire all sessions that have passed their expiration time'

    def handle(self, *args, **options):
        now = timezone.now()
        
        # Find all active sessions that should be expired
        sessions_to_expire = Session.objects.filter(
            is_active=True,
            expires_at__lt=now  # expires_at is less than now (in the past)
        )
        
        count = sessions_to_expire.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('No sessions need to be expired.'))
            return
        
        # Display sessions that will be expired
        self.stdout.write(self.style.WARNING(f'Found {count} session(s) that should be expired:'))
        for session in sessions_to_expire:
            self.stdout.write(
                f'  - Session {session.id}: {session.timetable.course.code} - '
                f'{session.started_at.strftime("%Y-%m-%d %H:%M")} '
                f'(expires: {session.expires_at.strftime("%Y-%m-%d %H:%M")})'
            )
        
        # Expire them
        updated = sessions_to_expire.update(is_active=False)
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully expired {updated} session(s).')
        )

