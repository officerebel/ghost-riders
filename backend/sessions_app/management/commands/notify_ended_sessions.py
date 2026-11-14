from django.core.management.base import BaseCommand

from sessions_app.services import notify_ended_sessions


class Command(BaseCommand):
    help = "Ask crews whose session has ended whether it happened (run every 15 minutes)."

    def handle(self, *args, **options) -> None:
        count = notify_ended_sessions()
        self.stdout.write(f"Asked for feedback on {count} session(s).")
