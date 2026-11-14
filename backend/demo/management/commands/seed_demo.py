from django.core.management.base import BaseCommand

from demo.services import seed_demo


class Command(BaseCommand):
    help = "Load about 15 demo riders (marked is_demo) with check-ins for the next 7 days."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--count", type=int, default=15)

    def handle(self, *args, count: int, **options) -> None:
        self.stdout.write(f"Created {seed_demo(count)} demo rider(s).")
