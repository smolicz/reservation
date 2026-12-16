from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from signups.models import ANSWERS_KEPT, Signup


class Command(BaseCommand):
    help = (
        "Clear the answers of sessions that ended a day ago, then delete sign-ups of sessions "
        "that ended longer ago than SIGNUP_RETENTION_DAYS."
    )

    def handle(self, *args, **options):
        now = timezone.now()
        # The answers first, in one UPDATE of the rows that hold one (Rulings 1606, 1628): the
        # same moment as Session.answers_expired, so no page showed one that is kept.
        cleared = (
            Signup.objects.filter(session__ends_at__lte=now - ANSWERS_KEPT)
            .exclude(answer="")
            .update(answer="")
        )
        self.stdout.write(f"Cleared {cleared} answers.")
        limit = now - timedelta(days=settings.SIGNUP_RETENTION_DAYS)
        deleted, _ = Signup.objects.filter(session__ends_at__lt=limit).delete()
        self.stdout.write(f"Deleted {deleted} sign-ups.")
