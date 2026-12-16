from django.core.management.base import BaseCommand, CommandError

from signups import reminders


def _count(n, one, many):
    return f"{n} {one if n == 1 else many}"


class Command(BaseCommand):
    help = "Send the reminder to every family with a place, the day before the deregistration deadline."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only count; claim and send nothing.")

    def handle(self, *args, **options):
        sent, failed = reminders.send_reminders(dry_run=options["dry_run"])
        if options["dry_run"]:
            self.stdout.write(f"{_count(sent, 'reminder', 'reminders')} would be sent.")
            return
        if sent:
            self.stdout.write(f"Sent {_count(sent, 'reminder', 'reminders')}.")
        if failed:
            self.stderr.write(f"{failed} could not be sent.")
            raise CommandError("Some reminders could not be sent.")
