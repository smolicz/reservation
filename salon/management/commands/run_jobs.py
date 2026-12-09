"""Run regularly (every 10 minutes): reminders, review requests, waiting list, clean-up of unconfirmed bookings."""
from django.core.management.base import BaseCommand

from salon import booking, waitlist
from signups import ratelimit


class Command(BaseCommand):
    help = "Send reminders and review requests, and drop unconfirmed bookings that ran out."

    def handle(self, *args, **options):
        reminded = booking.send_reminders()
        finished = booking.finish_past_bookings()
        waiting = waitlist.notify_all()
        waitlist.forget_past()
        ratelimit.forget_expired()
        self.stdout.write(f"reminders sent: {reminded}, visits completed: {finished}, waiting list told: {waiting}")
