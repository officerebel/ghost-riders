from django.core.management.base import BaseCommand

from accounts.privacy import purge_deleted_accounts


class Command(BaseCommand):
    help = "Remove deleted accounts after 30 days unless open reports need them (run daily)."

    def handle(self, *args, **options) -> None:
        self.stdout.write(f"Purged {purge_deleted_accounts()} account(s).")
