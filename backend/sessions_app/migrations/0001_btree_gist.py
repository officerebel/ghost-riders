from django.contrib.postgres.operations import BtreeGistExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Enable btree_gist for the CheckIn overlap exclusion constraint (Requirement 4.4)."""

    initial = True
    dependencies: list = []
    operations = [BtreeGistExtension()]
