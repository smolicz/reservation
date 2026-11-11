from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from signups.models import Signup


class Command(BaseCommand):
    help = "Delete sign-ups of sessions that ended longer ago than SIGNUP_RETENTION_DAYS."

    def handle(self, *args, **options):
        limit = timezone.now() - timedelta(days=settings.SIGNUP_RETENTION_DAYS)
        deleted, _ = Signup.objects.filter(session__ends_at__lt=limit).delete()
        self.stdout.write(f"Deleted {deleted} sign-ups.")
