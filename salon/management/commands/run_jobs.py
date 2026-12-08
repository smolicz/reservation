"""Run regularly (every 10 minutes): reminders, review requests, clean-up of unconfirmed bookings."""
from django.core.management.base import BaseCommand

from salon import booking
from signups import ratelimit


class Command(BaseCommand):
    help = "Send reminders and review requests, and drop unconfirmed bookings that ran out."

    def handle(self, *args, **options):
        reminded = booking.send_reminders()
        finished = booking.finish_past_bookings()
        ratelimit.forget_expired()
        self.stdout.write(f"reminders sent: {reminded}, visits completed: {finished}")
