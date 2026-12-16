from django.core.management.base import BaseCommand, CommandError

from signups import demo
from signups.links import session_url


class Command(BaseCommand):
    help = "Fill an empty installation with a sample club week, or remove it again."

    def add_arguments(self, parser):
        parser.add_argument(
            "--remove", action="store_true", help="Delete the example sessions and their sign-ups."
        )

    def handle(self, *args, **options):
        if options["remove"]:
            removed, cover = demo.remove_all_examples()
            noun = "session" if removed == 1 else "sessions"
            self.stdout.write(f"Removed {removed} example {noun}.")
            if cover:
                self.stdout.write("Removed the sample cover picture.")
            return
        try:
            sessions = demo.create_examples()
        except demo.ExamplesExist:
            raise CommandError(
                "There are already sessions in this installation; "
                "demo only fills an empty installation."
            ) from None
        for session in sessions:
            self.stdout.write(f"{session.title} – {session_url(session)}")
        self.stdout.write("Remove the examples again with: python manage.py demo --remove")
