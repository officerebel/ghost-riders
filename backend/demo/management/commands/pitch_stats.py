from datetime import date

from django.core.management.base import BaseCommand

from demo.stats import pitch_stats


class Command(BaseCommand):
    help = "Real-rider numbers for the pitch: sign-ups, check-ins, crews, sessions, landings."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--since", type=date.fromisoformat, help="Only count from YYYY-MM-DD")

    def handle(self, *args, since: date | None = None, **options) -> None:
        stats = pitch_stats(since)
        venues = stats.pop("top_venues")
        for key, value in stats.items():
            self.stdout.write(f"{key.replace('_', ' '):<32}{value}")
        self.stdout.write(
            "top venues".ljust(32) + (", ".join(f"{n} ({c})" for n, c in venues) or "-")
        )
