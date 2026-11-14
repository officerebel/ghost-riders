from django.core.management.base import BaseCommand

from demo.services import clear_demo


class Command(BaseCommand):
    help = "Remove all demo riders and their data."

    def handle(self, *args, **options) -> None:
        self.stdout.write(f"Removed {clear_demo()} demo rider(s).")
